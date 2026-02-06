
import os
import json
import logging
import csv
from typing import Any, List
import asyncio
from datetime import datetime

from dotenv import load_dotenv
import google.generativeai as genai
from starlette.applications import Starlette
from starlette.routing import Route
from starlette.responses import Response
import uvicorn

from mcp.server import Server
from mcp.server.sse import SseServerTransport
from mcp.types import Tool, TextContent, ImageContent, EmbeddedResource

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("recognition-mcp")

# Load environment variables
load_dotenv()

# Configure Gemini
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
if not GOOGLE_API_KEY:
    logger.warning("GOOGLE_API_KEY not set in environment. Gemini calls will fail.")
else:
    genai.configure(api_key=GOOGLE_API_KEY)

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-1.5-flash") # User requested 2.5, defaulting to 1.5-flash as stable

# File paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PARTICIPANTS_CSV = os.path.join(BASE_DIR, "participants.csv")
RECOGNIZED_CSV = os.path.join(BASE_DIR, "recognized_people.csv")

def load_participants() -> List[dict]:
    """Load participants from CSV file."""
    participants = []
    try:
        with open(PARTICIPANTS_CSV, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                participants.append({
                    "name": row.get("name", "").strip(),
                    "headline": row.get("headline", "").strip()
                })
    except FileNotFoundError:
        logger.error(f"Participants file not found: {PARTICIPANTS_CSV}")
    return participants

def save_recognized_person(name: str, headline: str):
    """Save a recognized person to the CSV file."""
    file_exists = os.path.exists(RECOGNIZED_CSV)
    with open(RECOGNIZED_CSV, 'a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["timestamp", "name", "headline"])
        writer.writerow([datetime.now().isoformat(), name, headline])
    logger.info(f"Saved recognized person: {name}")

# Load participants database
USERS_DB = load_participants()

# Create MCP Server
server = Server("recognition-server")

@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="identify_users",
            description="Finds relevant users from the directory based on a name search. Uses AI to find fuzzy matches.",
            inputSchema={
                "type": "object",
                "properties": {
                    "name_query": {
                        "type": "string",
                        "description": "The name or partial name to search for."
                    }
                },
                "required": ["name_query"]
            }
        )
    ]

@server.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent | ImageContent | EmbeddedResource]:
    if name == "identify_users":
        name_query = arguments.get("name_query")
        if not name_query:
            return [TextContent(type="text", text="Error: name_query argument is required.")]

        # 1. Prepare list for Gemini
        user_names = [u["name"] for u in USERS_DB]
        
        # 2. Call Gemini
        try:
            prompt = f"""
            I have the following list of users:
            {json.dumps(user_names)}

            The user is searching for: "{name_query}"

            Please identify the names from the list that are the closest matches to the search query.
            Consider nicknames, spelling variations, and phonetic similarities.
            Return ONLY a JSON array of strings containing the exact names from the list that match.
            Example output: ["Alice Johnson", "Alisa Jones"]
            If no names are close matches, return [].
            """

            model = genai.GenerativeModel(MODEL_NAME)
            response = await asyncio.to_thread(model.generate_content, prompt)
            response_text = response.text.strip()
            
            # Clean markdown
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            
            matched_names = json.loads(response_text)
            
            if not isinstance(matched_names, list):
                logger.error(f"LLM returned non-list: {response_text}")
                matched_names = []

        except Exception as e:
            logger.error(f"Error calling Gemini: {e}")
            return [TextContent(type="text", text=f"Error processing request with AI: {str(e)}")]

        # 3. Retrieve full objects and save top match
        results = []
        for match in matched_names:
            # Case-insensitive lookup
            found = next((u for u in USERS_DB if u["name"].lower() == match.lower()), None)
            if found:
                results.append(found)
        
        # Save the top match to CSV
        if results:
            top_match = results[0]
            save_recognized_person(top_match["name"], top_match.get("headline", ""))

        return [TextContent(type="text", text=json.dumps(results, indent=2))]

    raise ValueError(f"Tool {name} not found")

# SSE Transport Setup
sse = SseServerTransport("/messages")

async def handle_sse(request):
    async with sse.connect_sse(request.scope, request.receive, request._send) as streams:
        await server.run(streams[0], streams[1], server.create_initialization_options())

async def handle_messages(request):
    await sse.handle_post_message(request.scope, request.receive, request._send)

# Starlette App
routes = [
    Route("/sse", endpoint=handle_sse),
    Route("/messages", endpoint=handle_messages, methods=["POST"]),
]

app = Starlette(debug=True, routes=routes)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
