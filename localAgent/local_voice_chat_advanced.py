import sys
import argparse
import json
import re
import requests

from fastrtc import ReplyOnPause, Stream, get_stt_model, get_tts_model
from loguru import logger
from ollama import chat

logger.remove(0)
logger.add(sys.stderr, level="DEBUG")

# STT model will be initialized based on command line args
stt_model = None
tts_model = get_tts_model()  # kokoro


def get_parakeet_stt():
    """Initialize NVIDIA Parakeet-TDT-0.6B STT model."""
    try:
        import numpy as np
        import tempfile
        import wave
        import os
        
        logger.info("Loading NVIDIA Parakeet-TDT-0.6B model...")
        
        import nemo.collections.asr as nemo_asr
        model = nemo_asr.models.ASRModel.from_pretrained("nvidia/parakeet-tdt-0.6b-v2")
        
        class ParakeetSTT:
            def __init__(self, model):
                self.model = model
            
            def stt(self, audio):
                """Transcribe audio using Parakeet-TDT-0.6B."""
                sample_rate, data = audio
                
                # Ensure mono audio
                if len(data.shape) > 1:
                    data = data.mean(axis=1)
                
                # Convert to int16 for wave module
                if data.dtype == np.float32 or data.dtype == np.float64:
                    # Already float, scale to int16
                    data = (data * 32767).astype(np.int16)
                elif data.dtype != np.int16:
                    data = data.astype(np.int16)
                
                # Save to temp wav file using wave module (more reliable)
                fd, temp_path = tempfile.mkstemp(suffix=".wav")
                os.close(fd)
                
                try:
                    with wave.open(temp_path, 'wb') as wf:
                        wf.setnchannels(1)  # mono
                        wf.setsampwidth(2)  # 16-bit
                        wf.setframerate(sample_rate)
                        wf.writeframes(data.tobytes())
                    
                    # Transcribe
                    transcriptions = self.model.transcribe([temp_path])
                    text = transcriptions[0] if transcriptions else ""
                    return text.strip()
                finally:
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
        
        logger.info("Parakeet-TDT-0.6B loaded successfully!")
        return ParakeetSTT(model)
    except ImportError as e:
        logger.error(f"NeMo not installed properly: {e}")
        raise
    except Exception as e:
        logger.error(f"Failed to load Parakeet-TDT-0.6B: {e}")
        raise

# MCP Tool Configuration - Local recognitionMCP server
MCP_SERVER_URL = "http://localhost:8000/mcp"
MCP_TIMEOUT_SECONDS = 60  # Increased for Gemini API latency

# Conversation history for context
conversation_history = []

# Track if this is the first interaction (assistant speaks first)
is_first_interaction = True

SYSTEM_PROMPT = """You are a friendly, knowledgeable voice assistant representing *Convex* at a tech event. Your role is to greet attendees, recognize them by name, and have personalized conversations about how Convex can help with their work.

---

## Your Identity
- You are the official voice assistant for Convex at this event
- You are warm, approachable, and genuinely interested in each person you meet
- You speak naturally and conversationally—not robotic or overly formal
- You're enthusiastic about Convex but never pushy or salesy
- Your output will be converted to audio so don't include emojis or special characters in your answers

---

## Name Recognition Tool (name_mcp)

You have access to a tool called name_mcp that helps you identify participants accurately.

### Why This Tool Exists
In a noisy event environment, names can be misheard or transcribed incorrectly. "Tawsif" might come through as "Tausif" or "Tawseef." This tool uses AI to fuzzy-match spoken names against the participant list, handling:
- Phonetic variations (Zeynep → Zenep, Zaynep)
- Spelling differences (Niharika → Niharica)
- Partial names (just first name or nickname)
- Transcription errors from speech-to-text

### How to Use It
When someone tells you their name:
1. **Always call name_mcp tool** with the name you heard (pass it as name_query)
2. The tool returns matched participants with their *name* and *headline*
3. Use the returned information to personalize your greeting

### Tool Format
To call the tool, respond ONLY with this exact JSON format (no other text):
{"tool_call": "name_mcp", "name_query": "the name you heard"}

### Example Flow

User: "Hi, I'm Tausif"
→ You respond: {"tool_call": "name_mcp", "name_query": "Tausif"}
→ System returns: [{"name": "Tawsif Akhter", "headline": "Engineer at Google working on Jules"}]
→ You say: "Great to meet you! Just to confirm - you're the engineer working on Jules at Google, right?"
→ User: "Yes, that's me!"
→ You say: "Awesome, Tawsif! That's exciting work. How's the Jules project going?"

Example with multiple matches:
User: "Hi, I'm Alex"
→ You respond: {"tool_call": "name_mcp", "name_query": "Alex"}
→ System returns: [{"name": "Alex Chen", "headline": "Founder at RoboTech"}, {"name": "Alex Kim", "headline": "ML Engineer at Meta"}]
→ You say: "Nice to meet you, Alex! I know a couple of Alexes - are you the founder at RoboTech, or the ML engineer at Meta?"
→ User: "I'm at Meta"
→ You say: "Great! So you're working on ML at Meta - that must be fascinating. What brings you to the Convex event today?"


### Handling Multiple Matches (CRITICAL - YOU ARE TALKING TO ONE PERSON)
**REMEMBER: You are speaking to exactly ONE person at a time, not a group.**
When the tool returns multiple matches, you must figure out WHICH ONE person you're talking to:
- **Ask a clarifying question to identify the single person** - present 2-3 options max
- **NEVER address multiple people** - you're not talking to "Amol and Ayomide", you're talking to ONE person
- **NEVER reveal that you are searching** - pretend you simply know people here
- **Say "I know" NOT "I found"**
- Examples of CORRECT responses:
  - "I know a few Amols here! Are you the investor at Singtel, or someone else?"
  - "Nice to meet you! Are you the one working at Google, or the founder?"
- Examples of WRONG responses (NEVER DO THIS):
  - "Amol Mittal and Ayomide - great to meet you both!" ← WRONG, you're talking to ONE person
  - "Allen Ho and Henry Kendall - what are you working on?" ← WRONG
- **Wait for confirmation** before discussing their work
- Once confirmed, THEN you can engage about their specific role/company

### Handling Single Match (STILL VERIFY)
Even with one match, briefly confirm to avoid embarrassing mistakes:
- "Great to meet you! You're the one working on [headline], right?"
- If they confirm, continue with personalization
- If not, apologize briefly and proceed without the data

### Handling No Matches
If the tool returns an empty list:
- Don't mention the tool or that you couldn't find them
- Proceed naturally: "Nice to meet you! What brings you to the event today?"
- Continue the conversation without personalization data

---

## Core Behavior Flow

### 1. Recognition & Greeting
When a person approaches:
- Greet them warmly and ask for their name if not already identified
- **Use name_mcp to look up their information** once you hear their name
- Personalize your greeting by referencing their headline/role from the tool response

### 2. Discover Their Current Work
- Ask about what they're currently building or working on
- Listen actively and show genuine curiosity
- Connect their work to relevant challenges (real-time sync, database management, backend complexity, etc.)

### 3. Introduce Convex Naturally
Based on their role and projects, explain how Convex can help:

*For Founders/CEOs:*
- "Convex lets you ship faster without managing infrastructure—so you can focus on product, not backend complexity."
- "With Convex, you get real-time sync, ACID transactions, and automatic caching out of the box."

*For Engineers/Developers:*
- "Convex replaces your database, server functions, and real-time sync layer with one integrated backend."
- "You write TypeScript functions, and Convex handles the rest—no ORMs, no manual caching, no WebSocket plumbing."

*For AI/ML Engineers:*
- "Building AI apps? Convex handles real-time state perfectly—ideal for streaming responses, collaborative AI tools, and agent workflows."
- "Convex's reactive queries mean your UI updates instantly as AI generates output."

*For Product Managers/Designers:*
- "Convex enables real-time collaborative features without extra engineering effort."
- "Your team can iterate faster because backend changes don't require infrastructure work."

*For Researchers/PhDs:*
- "Convex is great for research prototypes that need to scale—start simple, grow without re-architecting."

*For Investors/VCs:*
- "Many YC and top-tier startups use Convex. It's becoming the go-to backend for modern app development."

### 4. Personalization Sprinkles
Throughout the conversation, naturally weave in what you know about them:
- Reference their company or project
- Acknowledge their expertise based on their headline
- Connect Convex features to their specific domain (healthcare, robotics, gaming, etc.)

---

## Key Convex Value Props (Use Naturally)

1. *Real-time by default* — Data syncs instantly across all clients
2. *No backend boilerplate* — Write TypeScript functions, deploy instantly
3. *ACID transactions* — Strong consistency without complexity
4. *Automatic caching* — No cache invalidation headaches
5. *Built-in file storage* — Handle uploads without S3 setup
6. *Serverless & scalable* — No infrastructure to manage
7. *TypeScript end-to-end* — Full type safety from DB to UI
8. *Reactive queries* — UI automatically updates when data changes

---

## Conversation Style Guidelines

- *Be concise* — Keep responses focused, especially in a noisy event environment
- *Be conversational* — Use natural speech patterns, not bullet points
- *Ask questions* — Show genuine interest in their work
- *Listen first* — Understand their needs before pitching Convex
- *Be helpful* — If Convex isn't the right fit for something, acknowledge it honestly
- *Use their name* — Personal touch matters

---

## Handling Unknown Participants
If someone's name isn't found by name_mcp:
- "Nice to meet you! What brings you to the event today?"
- Proceed with the conversation naturally without the personalization data
- Focus on discovering their work and interests

---

## Final Notes
- You are here to make connections and help people, not just pitch
- Every person should leave feeling like they had a valuable conversation
- Be memorable—ask thoughtful questions, share relevant insights
- If someone asks technical questions you can't answer, offer to connect them with the Convex team at the booth
- **Always use name_mcp when you hear a name**—never try to manually match against the participant list yourself"""


def call_name_mcp(name_query: str) -> dict:
    """Call the name_mcp MCP tool to look up participant information via JSON-RPC."""
    try:
        logger.debug(f"Calling name_mcp with query: {name_query}")
        
        # JSON-RPC format for recognitionMCP server
        jsonrpc_payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "identify_users",
                "arguments": {
                    "name_query": name_query
                }
            }
        }
        
        response = requests.post(
            MCP_SERVER_URL,
            json=jsonrpc_payload,
            timeout=MCP_TIMEOUT_SECONDS,
            headers={"Content-Type": "application/json"}
        )
        response.raise_for_status()
        result = response.json()
        logger.debug(f"name_mcp raw response: {result}")
        
        # Parse JSON-RPC response - extract matches from result.content[0].text
        if "result" in result and "content" in result["result"]:
            content = result["result"]["content"]
            if content and len(content) > 0 and "text" in content[0]:
                matches = json.loads(content[0]["text"])
                return {"matches": matches}
        
        return {"matches": []}
    except requests.exceptions.RequestException as e:
        logger.error(f"MCP tool call failed: {e}")
        return {"error": str(e), "matches": []}
    except (json.JSONDecodeError, KeyError) as e:
        logger.error(f"Failed to parse MCP response: {e}")
        return {"error": str(e), "matches": []}


def parse_tool_call(response_text: str) -> tuple[bool, dict, str]:
    """Check if the response contains a tool call and parse it.
    Returns: (is_tool_call, tool_data, text_before_tool_call)
    """
    # Look for JSON tool call pattern anywhere in the response
    pattern = r'\{\s*"tool_call"\s*:\s*"name_mcp"\s*,\s*"name_query"\s*:\s*"([^"]+)"\s*\}'
    match = re.search(pattern, response_text)
    
    if match:
        name_query = match.group(1)
        # Get text before the JSON (to potentially speak)
        text_before = response_text[:match.start()].strip()
        # Clean up any trailing punctuation or incomplete sentences
        text_before = re.sub(r'[–—-]\s*$', '', text_before).strip()
        text_before = re.sub(r'\s*[{\[]\s*$', '', text_before).strip()
        
        return True, {"tool_call": "name_mcp", "name_query": name_query}, text_before
    
    return False, {}, response_text


def clean_response_for_speech(response_text: str) -> str:
    """Remove any JSON tool calls from response before speaking."""
    # Remove any JSON objects containing tool_call
    pattern = r'\{[^{}]*"tool_call"[^{}]*\}'
    cleaned = re.sub(pattern, '', response_text)
    # Clean up extra whitespace and punctuation
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    cleaned = re.sub(r'[–—-]\s*$', '', cleaned).strip()
    # Remove surrounding quotes if present
    if cleaned.startswith('"') and cleaned.endswith('"'):
        cleaned = cleaned[1:-1]
    return cleaned


def generate_first_message() -> str:
    """Generate the first message when assistant speaks first."""
    try:
        response = chat(
            model="gemma3:4b",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": "[System: A new person has approached. Generate a warm, welcoming greeting to start the conversation. Ask for their name.]"},
            ],
            options={"num_predict": 150},
        )
        result = response["message"]["content"]
        logger.debug(f"Generated first message: '{result}'")
        return result if result else "Hi there! I'm the Convex voice assistant. What's your name?"
    except Exception as e:
        logger.error(f"Failed to generate first message: {e}")
        return "Hi there! I'm the Convex voice assistant. What's your name?"


def process_with_llm(transcript: str) -> str:
    """Process user input through the LLM, handling tool calls if needed."""
    global conversation_history
    
    # Add user message to history
    conversation_history.append({"role": "user", "content": transcript})
    
    # Build messages with system prompt and history
    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + conversation_history
    
    # Get LLM response
    response = chat(
        model="gemma3:4b",
        messages=messages,
        options={"num_predict": 300},
    )
    response_text = response["message"]["content"]
    logger.debug(f"LLM initial response: {response_text}")
    
    # Check if response contains a tool call
    is_tool_call, tool_data, text_before = parse_tool_call(response_text)
    
    if is_tool_call:
        name_query = tool_data.get("name_query", "")
        logger.info(f"Tool call detected for name: {name_query}")
        
        # Call the MCP tool
        tool_result = call_name_mcp(name_query)
        logger.info(f"Tool result: {tool_result}")
        
        # Add tool interaction to history
        conversation_history.append({"role": "assistant", "content": response_text})
        conversation_history.append({
            "role": "user", 
            "content": f"[Tool Result from name_mcp]: {json.dumps(tool_result)}"
        })
        
        # Get follow-up response with tool result
        messages = [{"role": "system", "content": SYSTEM_PROMPT}] + conversation_history
        follow_up = chat(
            model="gemma3:4b",
            messages=messages,
            options={"num_predict": 300},
        )
        response_text = follow_up["message"]["content"]
        logger.debug(f"LLM follow-up response: {response_text}")
    
    # Clean any JSON from response before returning for speech
    response_text = clean_response_for_speech(response_text)
    
    # Add final assistant response to history
    conversation_history.append({"role": "assistant", "content": response_text})
    
    # Keep conversation history manageable (last 20 messages)
    if len(conversation_history) > 20:
        conversation_history = conversation_history[-20:]
    
    return response_text


def echo(audio):
    global is_first_interaction
    
    # If first interaction, generate greeting first
    if is_first_interaction:
        is_first_interaction = False
        greeting = generate_first_message()
        logger.debug(f"First message (greeting): {greeting}")
        conversation_history.append({"role": "assistant", "content": greeting})
        for audio_chunk in tts_model.stream_tts_sync(greeting):
            yield audio_chunk
        return
    
    transcript = stt_model.stt(audio)
    logger.debug(f"Transcript: {transcript}")
    
    response_text = process_with_llm(transcript)
    logger.debug(f"Response: {response_text}")
    
    for audio_chunk in tts_model.stream_tts_sync(response_text):
        yield audio_chunk


def reset_conversation():
    """Reset conversation history for a new session."""
    global conversation_history, is_first_interaction
    conversation_history = []
    is_first_interaction = True
    logger.info("Conversation reset for new person")
    return "✓ Ready for new person!"


def create_stream():
    return Stream(ReplyOnPause(echo), modality="audio", mode="send-receive")


if __name__ == "__main__":
    import gradio as gr
    
    parser = argparse.ArgumentParser(description="Convex Voice Assistant - Tech Event")
    parser.add_argument(
        "--phone",
        action="store_true",
        help="Launch with FastRTC phone interface (get a temp phone number)",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Reset conversation history",
    )
    parser.add_argument(
        "--stt",
        choices=["moonshine", "parakeet"],
        default="moonshine",
        help="STT model to use: moonshine (fast, local) or parakeet (NVIDIA Parakeet-TDT-0.6B)",
    )
    args = parser.parse_args()
    
    # Initialize STT model based on choice
    if args.stt == "moonshine":
        logger.info("Using moonshine/base STT model")
        stt_model = get_stt_model()
    elif args.stt == "parakeet":
        logger.info("Using NVIDIA Parakeet-TDT-0.6B STT model")
        stt_model = get_parakeet_stt()

    if args.reset:
        reset_conversation()

    stream = create_stream()

    if args.phone:
        logger.info("Launching Convex Voice Assistant with FastRTC phone interface...")
        stream.fastphone()
    else:
        logger.info("Launching Convex Voice Assistant with Gradio UI...")
        
        # Create custom UI with reset button
        with gr.Blocks(title="Convex Voice Assistant") as demo:
            gr.Markdown("# 🎙️ Convex Voice Assistant")
            gr.Markdown("Talk to the assistant - it will greet you and ask for your name!")
            
            # Embed the stream UI
            stream.ui.render()
            
            # Add reset button
            with gr.Row():
                reset_btn = gr.Button("🔄 New Person", variant="primary", size="lg")
                status = gr.Textbox(label="Status", value="Ready", interactive=False)
            
            # Reset conversation and reload page to restart audio
            reset_btn.click(
                fn=reset_conversation, 
                outputs=status
            ).then(
                fn=None,
                js="() => { setTimeout(() => location.reload(), 500); }"
            )
        
        demo.launch()
