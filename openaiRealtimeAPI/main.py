"""
OpenAI Realtime Voice Agent with MCP Tool Support

This agent connects to OpenAI's Realtime API for voice conversations
and can call tools from an MCP server.
"""

import asyncio
import base64
import json
import os
import struct
import sys
from typing import Any, Optional

import httpx
import pyaudio
from dotenv import load_dotenv
from openai import AsyncOpenAI

# Load environment variables from .env file
load_dotenv()

# Configuration
MCP_SERVER_URL = "http://localhost:8000/mcp"
OPENAI_MODEL = "gpt-4o-realtime-preview"  

# Audio settings (24kHz, 16-bit mono PCM as required by Realtime API)
SAMPLE_RATE = 24000
CHANNELS = 1
CHUNK_SIZE = 1024
FORMAT = pyaudio.paInt16

# Audio device selection (run `python list_devices.py` to see available devices)
# Set to None to use system default, or set to device index number
INPUT_DEVICE_INDEX = 4  # Microphone device index
OUTPUT_DEVICE_INDEX = None  # Speaker device index


class MCPClient:
    """Client to interact with an MCP server via SSE."""
    
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")
        self.tools: list[dict] = []
    
    async def initialize(self) -> list[dict]:
        """Connect to MCP server and fetch available tools."""
        print(f"Connecting to MCP server at {self.base_url}...")
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                headers = {
                    "Content-Type": "application/json",
                    "ngrok-skip-browser-warning": "true"  # Skip ngrok warning page
                }
                
                # Initialize
                init_request = {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {},
                        "clientInfo": {"name": "realtime-agent", "version": "1.0.0"}
                    }
                }
                
                response = await client.post(self.base_url, json=init_request, headers=headers)
                if response.status_code != 200:
                    print(f"MCP init response: {response.status_code} - {response.text}")
                else:
                    print("✅ MCP initialized")
                
                # List tools
                list_tools_request = {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/list",
                    "params": {}
                }
                
                response = await client.post(self.base_url, json=list_tools_request, headers=headers)
                if response.status_code == 200:
                    result = response.json()
                    if "result" in result and "tools" in result["result"]:
                        self.tools = result["result"]["tools"]
                        print(f"✅ Discovered {len(self.tools)} MCP tools")
                        for tool in self.tools:
                            print(f"  - {tool['name']}: {tool.get('description', 'No description')}")
                        return self.tools
                
                print("Could not fetch tools via JSON-RPC, using fallback...")
                
            except Exception as e:
                print(f"Error connecting to MCP: {e}")
        
        # Fallback: define the tool manually based on what we know
        self.tools = [{
            "name": "identify_users",
            "description": "Finds relevant users from the directory based on a name search. Uses AI to find fuzzy matches.",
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
        }]
        print("Using fallback tool definition")
        return self.tools
    
    async def call_tool(self, name: str, arguments: dict) -> str:
        """Call a tool on the MCP server."""
        print(f"Calling MCP tool: {name} with args: {arguments}")
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            headers = {
                "Content-Type": "application/json",
                "ngrok-skip-browser-warning": "true"
            }
            
            call_request = {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": name,
                    "arguments": arguments
                }
            }
            
            try:
                response = await client.post(self.base_url, json=call_request, headers=headers)
                if response.status_code == 200:
                    result = response.json()
                    if "result" in result:
                        content = result["result"].get("content", [])
                        if content and len(content) > 0:
                            return content[0].get("text", str(result["result"]))
                        return str(result["result"])
                    elif "error" in result:
                        return f"Error: {result['error']}"
                return f"MCP call failed: {response.status_code}"
            except Exception as e:
                return f"Error calling MCP tool: {e}"


def convert_mcp_tool_to_realtime(mcp_tool: dict) -> dict:
    """Convert MCP tool schema to OpenAI Realtime API tool format."""
    return {
        "type": "function",
        "name": mcp_tool["name"],
        "description": mcp_tool.get("description", ""),
        "parameters": mcp_tool.get("inputSchema", {"type": "object", "properties": {}})
    }


class RealtimeVoiceAgent:
    """Voice agent using OpenAI Realtime API with MCP tools."""
    
    def __init__(self, mcp_client: MCPClient, system_prompt: Optional[str] = None):
        self.client = AsyncOpenAI()
        self.mcp = mcp_client
        self.system_prompt = system_prompt
        self.audio = pyaudio.PyAudio()
        self.is_running = False
        self.connection = None
        
        # Audio streams
        self.input_stream = None
        self.output_stream = None
        self.audio_buffer = bytearray()
    
    async def start(self):
        """Start the voice agent."""
        print("\n🎙️  Starting Realtime Voice Agent...")
        print("=" * 50)
        
        # Initialize MCP tools
        mcp_tools = await self.mcp.initialize()
        realtime_tools = [convert_mcp_tool_to_realtime(t) for t in mcp_tools]
        
        # Setup audio
        self._setup_audio()
        
        self.is_running = True
        
        try:
            async with self.client.beta.realtime.connect(model=OPENAI_MODEL) as conn:
                self.connection = conn
                
                # Configure session
                session_config = {
                    "modalities": ["text", "audio"],
                    "voice": "alloy",  # Male voice. Options: alloy, echo, fable, onyx, nova, shimmer
                    "input_audio_format": "pcm16",
                    "output_audio_format": "pcm16",
                    "input_audio_transcription": {"model": "whisper-1"},
                    "turn_detection": {
                        "type": "server_vad",
                        "threshold": 0.8,
                        "prefix_padding_ms": 300,
                        "silence_duration_ms": 500  # Faster turn-taking
                    },
                    "tools": realtime_tools,
                    "temperature": 0.7,
                    "max_response_output_tokens": 150  # Keep responses short
                }
                
                if self.system_prompt:
                    session_config["instructions"] = self.system_prompt
                
                await conn.session.update(session=session_config)
                print("✅ Session configured")
                print("\n🎤 Speak now! Press Ctrl+C to exit.\n")
                
                # Run audio input and event processing concurrently
                await asyncio.gather(
                    self._stream_audio_input(),
                    self._process_events()
                )
                
        except KeyboardInterrupt:
            print("\n\n👋 Shutting down...")
        finally:
            self._cleanup_audio()
    
    def _setup_audio(self):
        """Initialize audio streams."""
        # Input stream (microphone)
        input_kwargs = {
            "format": FORMAT,
            "channels": CHANNELS,
            "rate": SAMPLE_RATE,
            "input": True,
            "frames_per_buffer": CHUNK_SIZE
        }
        if INPUT_DEVICE_INDEX is not None:
            input_kwargs["input_device_index"] = INPUT_DEVICE_INDEX
            input_name = self.audio.get_device_info_by_index(INPUT_DEVICE_INDEX)["name"]
            print(f"🎤 Input device: [{INPUT_DEVICE_INDEX}] {input_name}")
        
        self.input_stream = self.audio.open(**input_kwargs)
        
        # Output stream (speakers)
        output_kwargs = {
            "format": FORMAT,
            "channels": CHANNELS,
            "rate": SAMPLE_RATE,
            "output": True,
            "frames_per_buffer": CHUNK_SIZE
        }
        if OUTPUT_DEVICE_INDEX is not None:
            output_kwargs["output_device_index"] = OUTPUT_DEVICE_INDEX
            output_name = self.audio.get_device_info_by_index(OUTPUT_DEVICE_INDEX)["name"]
            print(f"🔊 Output device: [{OUTPUT_DEVICE_INDEX}] {output_name}")
        
        self.output_stream = self.audio.open(**output_kwargs)
        
        print("✅ Audio streams initialized")
    
    def _cleanup_audio(self):
        """Clean up audio resources."""
        self.is_running = False
        
        if self.input_stream:
            self.input_stream.stop_stream()
            self.input_stream.close()
        
        if self.output_stream:
            self.output_stream.stop_stream()
            self.output_stream.close()
        
        self.audio.terminate()
    
    async def _stream_audio_input(self):
        """Stream audio from microphone to the Realtime API."""
        while self.is_running:
            try:
                # Read audio chunk
                data = self.input_stream.read(CHUNK_SIZE, exception_on_overflow=False)
                
                # Encode to base64 and send
                audio_b64 = base64.b64encode(data).decode("utf-8")
                await self.connection.input_audio_buffer.append(audio=audio_b64)
                
                # Small delay to prevent overwhelming
                await asyncio.sleep(0.01)
                
            except Exception as e:
                if self.is_running:
                    print(f"Audio input error: {e}")
                break
    
    async def _process_events(self):
        """Process events from the Realtime API."""
        current_function_call = {}
        
        async for event in self.connection:
            if not self.is_running:
                break
            
            event_type = event.type
            
            # Handle audio output
            if event_type == "response.audio.delta":
                audio_data = base64.b64decode(event.delta)
                self.output_stream.write(audio_data)
            
            # Handle text transcription (user speech)
            elif event_type == "conversation.item.input_audio_transcription.completed":
                print(f"🎤 You: {event.transcript}")
            
            # Handle assistant text response
            elif event_type == "response.audio_transcript.delta":
                print(event.delta, end="", flush=True)
            
            elif event_type == "response.audio_transcript.done":
                print()  # New line after complete transcript
            
            # Handle function calls
            elif event_type == "response.function_call_arguments.delta":
                call_id = event.call_id
                if call_id not in current_function_call:
                    current_function_call[call_id] = {"name": "", "arguments": ""}
                current_function_call[call_id]["arguments"] += event.delta
            
            elif event_type == "response.output_item.added":
                if hasattr(event, "item") and event.item.type == "function_call":
                    call_id = event.item.call_id
                    current_function_call[call_id] = {
                        "name": event.item.name,
                        "arguments": ""
                    }
            
            elif event_type == "response.function_call_arguments.done":
                call_id = event.call_id
                if call_id in current_function_call:
                    func_name = current_function_call[call_id]["name"]
                    func_args_str = current_function_call[call_id]["arguments"]
                    
                    try:
                        func_args = json.loads(func_args_str) if func_args_str else {}
                    except json.JSONDecodeError:
                        func_args = {}
                    
                    print(f"\n🔧 Calling tool: {func_name}({func_args})")
                    
                    # Call MCP tool
                    result = await self.mcp.call_tool(func_name, func_args)
                    print(f"📋 Tool result: {result[:200]}..." if len(result) > 200 else f"📋 Tool result: {result}")
                    
                    # Send result back to the conversation
                    await self.connection.conversation.item.create(
                        item={
                            "type": "function_call_output",
                            "call_id": call_id,
                            "output": result
                        }
                    )
                    
                    # Trigger response generation
                    await self.connection.response.create()
                    
                    # Clean up
                    del current_function_call[call_id]
            
            # Handle errors
            elif event_type == "error":
                print(f"\n❌ Error: {event.error.message}")
            
            # Handle rate limits
            elif event_type == "rate_limits.updated":
                pass  # Silently handle rate limit updates
            
            # Handle session events
            elif event_type == "session.created":
                print("✅ Session created")
            
            elif event_type == "session.updated":
                print("✅ Session updated with tools")


async def main():
    # Check for API key
    if not os.getenv("OPENAI_API_KEY"):
        print("❌ Error: OPENAI_API_KEY environment variable not set")
        print("   Export it with: export OPENAI_API_KEY='your-key'")
        sys.exit(1)
    
    # Initialize MCP client
    mcp = MCPClient(MCP_SERVER_URL)
    
    # Define your system prompt (customize as needed)
    system_prompt = """You are a very friendly, natural-sounding conversational partner.
Always respond in English only.
Keep responses to one or two short sentences. Use casual, human language.
Ask a simple follow-up question every couple of turns."""
    
    # Create and start the agent
    agent = RealtimeVoiceAgent(mcp, system_prompt=system_prompt)
    await agent.start()


if __name__ == "__main__":
    asyncio.run(main())
