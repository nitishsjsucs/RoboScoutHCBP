
import os
import json
import csv
import logging
from typing import Any, Dict, List, Optional
import asyncio

from dotenv import load_dotenv
import google.generativeai as genai
from starlette.applications import Starlette
from starlette.routing import Route
from starlette.responses import JSONResponse
from starlette.requests import Request
import uvicorn

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("recognition-mcp-http")

# Load environment variables
load_dotenv()

# Configure Gemini
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
if not GOOGLE_API_KEY:
    logger.warning("GOOGLE_API_KEY not set in environment. Gemini calls will fail.")
else:
    genai.configure(api_key=GOOGLE_API_KEY)

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# Load participants from CSV
def load_participants_from_csv(csv_path: str) -> List[Dict[str, str]]:
    users = []
    script_dir = os.path.dirname(os.path.abspath(__file__))
    full_path = os.path.join(script_dir, csv_path)
    try:
        with open(full_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                users.append({"name": row["name"], "headline": row["headline"]})
        logger.info(f"Loaded {len(users)} participants from {csv_path}")
    except Exception as e:
        logger.error(f"Failed to load participants CSV: {e}")
    return users

USERS_DB = load_participants_from_csv("participants.csv")

async def identify_users_tool(name_query: str) -> List[Dict[str, Any]]:
    if not name_query:
        return []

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
        return []

    # 3. Retrieve full objects
    results = []
    for match in matched_names:
        # Case-insensitive lookup
        found = next((u for u in USERS_DB if u["name"].lower() == match.lower()), None)
        if found:
            results.append(found)
            
    return results

async def handle_mcp_request(request: Request):
    try:
        data = await request.json()
    except json.JSONDecodeError:
        return JSONResponse({"jsonrpc": "2.0", "error": {"code": -32700, "message": "Parse error"}, "id": None}, status_code=400)

    method = data.get("method")
    msg_id = data.get("id")
    params = data.get("params", {})

    logger.info(f"Received method: {method}")

    # JSON-RPC Response template
    response = {
        "jsonrpc": "2.0", 
        "id": msg_id
    }

    if method == "initialize":
        response["result"] = {
            "protocolVersion": "2024-11-05",
            "capabilities": {
                "tools": {}
            },
            "serverInfo": {
                "name": "recognition-mcp-http",
                "version": "1.0.0"
            }
        }
        return JSONResponse(response)

    elif method == "notifications/initialized":
        # Notification, no response needed usually, but we are in HTTP req/resp
        return JSONResponse(status_code=200, content={})

    elif method == "tools/list":
        response["result"] = {
            "tools": [
                {
                    "name": "identify_users",
                    "description": "Finds relevant participants from the event directory based on a name search. Uses AI to find fuzzy matches and returns their name and headline.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "name_query": {
                                "type": "string",
                                "description": "The name or partial name to search for."
                            }
                        },
                        "required": ["name_query"]
                    }
                }
            ]
        }
        return JSONResponse(response)

    elif method == "tools/call":
        tool_name = params.get("name")
        args = params.get("arguments", {})
        
        if tool_name == "identify_users":
            name_query = args.get("name_query")
            results = await identify_users_tool(name_query)
            response["result"] = {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(results, indent=2)
                    }
                ],
                "isError": False
            }
        else:
            response["error"] = {
                "code": -32601,
                "message": f"Method {tool_name} not found"
            }
        
        return JSONResponse(response)
    
    else:
        # For other methods (ping, etc), just return generic success or error
        # If it's a notification (no id), return 200
        if msg_id is None:
            return JSONResponse(status_code=200, content={})
            
        response["error"] = {
            "code": -32601,
            "message": "Method not found"
        }
        return JSONResponse(response)

# Starlette App
routes = [
    Route("/mcp", endpoint=handle_mcp_request, methods=["POST"]),
]

app = Starlette(debug=True, routes=routes)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
