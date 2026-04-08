# RoboScout

**Autonomous Social Robot Dog with AI Voice & Real-Time Person Recognition**

[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?logo=python&logoColor=white)](https://python.org)
[![OpenAI](https://img.shields.io/badge/OpenAI-Realtime_API-412991?logo=openai&logoColor=white)](https://platform.openai.com/)
[![MCP](https://img.shields.io/badge/MCP-Protocol-000000)](https://modelcontextprotocol.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

RoboScout is an autonomous Unitree Go2 robot dog that recognizes individuals by name, retrieves their professional context (LinkedIn headline), and engages them in personalized real-time voice conversations — all orchestrated through a modular MCP (Model Context Protocol) architecture. The robot can sit, stand, greet, shake hands, and perform expressive gestures, all controlled by an AI agent via voice commands.

---

## Demo

[![Demo Video](https://img.youtube.com/vi/_fmo7HqPiLk/0.jpg)](https://youtube.com/shorts/_fmo7HqPiLk)

---

## Key Features

- **Real-Time Voice Conversations** — Natural, low-latency voice interactions using OpenAI's Realtime API (GPT-4o) with Whisper transcription, server-side VAD, and streaming audio I/O via PyAudio.
- **AI-Powered Person Recognition** — Fuzzy name matching against a participant directory using Google Gemini AI, supporting nicknames, spelling variations, and phonetic similarities.
- **Personalized Context** — When a person is recognized, the robot instantly retrieves their LinkedIn headline and tailors the conversation based on their professional background.
- **MCP-Based Robot Control** — Robot dog movements (sit, stand, lie down, greet, shake hands, show heart) exposed as MCP tools, callable by the voice agent or any MCP client.
- **Modular MCP Architecture** — Three independent MCP servers (Recognition, Actions, ADB) that can be composed and extended independently.
- **ADB-Based Control** — Robot actions are executed by sending precise touch commands to the Unitree Go2's companion app via Android Debug Bridge (ADB).
- **Custom Hardware** — 3D-printed camera mounts and faceplates for additional sensors (depth camera, external mic).
- **Local Voice Agent** — Alternative local voice chat implementation with Ollama/LiteLLM for offline operation, featuring tool-call parsing and participant lookup integration.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         RoboScout System                         │
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────────────┐    ┌──────────────────────────────┐   │
│  │  OpenAI Realtime API  │    │  Local Voice Agent           │   │
│  │  (GPT-4o + Whisper)   │    │  (Ollama / LiteLLM)          │   │
│  │  24kHz PCM streaming  │    │  Offline fallback             │   │
│  └──────────┬───────────┘    └──────────────┬───────────────┘   │
│             │                               │                    │
│             ▼                               ▼                    │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                 MCP Tool Layer (JSON-RPC 2.0)             │   │
│  ├────────────────────┬─────────────────┬───────────────────┤   │
│  │  Recognition MCP   │  Actions MCP    │  ADB MCP          │   │
│  │  (Port 8000)       │  (Port 8001)    │  (Port 8000)      │   │
│  │                    │                 │                    │   │
│  │  identify_users    │  sit_down       │  shake_hand        │   │
│  │  (Gemini AI fuzzy  │  stand          │  crouch_down       │   │
│  │   name matching)   │  lie_down       │  show_heart        │   │
│  │                    │  greet          │  pounce            │   │
│  │                    │  love           │  hand_stand        │   │
│  └────────────────────┴─────────────────┴───────────────────┘   │
│                              │                                   │
│                              ▼                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │              Unitree Go2 Robot Dog                        │   │
│  │              (ADB touch commands → companion app)         │   │
│  └──────────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────────┘
```

---

## Project Structure

```
RoboScoutHCBP/
├── openaiRealtimeAPI/              # OpenAI Realtime Voice Agent
│   ├── main.py                     # Full-duplex voice agent with MCP tool support
│   └── list_devices.py             # Audio device enumeration utility
├── recognitionMCP/                 # Person Recognition MCP Server
│   ├── main.py                     # Gemini-powered fuzzy name matching (SSE transport)
│   ├── participants.csv            # Participant directory (name, headline)
│   └── recognized_people.csv       # Recognition log with timestamps
├── actionsMCP/                     # Robot Dog Actions MCP Server
│   ├── dogoMCP.py                  # FastMCP server: sit, stand, lie_down, greet, love
│   └── test_dogo.py                # Action integration tests
├── adbP2/                          # ADB-Based Robot Control (FastAPI)
│   ├── adbMCP.py                   # JSON-RPC MCP server for ADB commands
│   └── adbFunctions.py             # Low-level ADB touch command functions
├── localAgent/                     # Local Voice Chat (Offline)
│   └── local_voice_chat_advanced.py # Ollama/LiteLLM agent with tool-call parsing
├── kuttaCam/                       # Camera Streaming App
├── voiceAgentApp/                  # iOS Voice Agent Application
└── README.md
```

---

## MCP Servers

### Recognition MCP (`recognitionMCP/`)
An MCP server that provides fuzzy person lookup using Google Gemini AI. Given a name query (potentially misheard or partial), it searches a CSV participant directory using AI-powered matching that handles nicknames, spelling variations, and phonetic similarities. Recognized individuals are logged with timestamps.

**Tool:** `identify_users(name_query)` → Returns matched names with LinkedIn headlines.

### Actions MCP (`actionsMCP/`)
A FastMCP server that exposes robot dog movements as callable tools. Each action sends precise screen-coordinate taps to the Unitree Go2 companion app via ADB, switching between Mode and Action tabs as needed.

**Tools:** `sit_down`, `stand`, `lie_down`, `greet`, `love`

### ADB MCP (`adbP2/`)
A FastAPI-based JSON-RPC MCP server providing a broader set of robot control actions via ADB.

**Tools:** `shake_hand`, `crouch_down`, `show_heart`, `sit_down`, `pounce`, `hand_stand`

---

## Technology Stack

| Layer | Technologies |
|-------|-------------|
| **Voice AI** | OpenAI Realtime API (GPT-4o), Whisper-1 transcription, server-side VAD |
| **Audio** | PyAudio (24kHz, 16-bit mono PCM), configurable I/O devices |
| **Person Recognition** | Google Gemini AI (fuzzy name matching), CSV participant database |
| **Robot Control** | Android Debug Bridge (ADB), screen-coordinate touch injection |
| **MCP Framework** | MCP SDK (SSE transport), FastMCP, FastAPI (JSON-RPC 2.0) |
| **Local Fallback** | Ollama, LiteLLM, SpeechRecognition, pyttsx3 |

---

## Getting Started

### Prerequisites
- Python 3.9+
- Unitree Go2 robot dog with companion Android app
- ADB (Android Debug Bridge) configured and connected
- OpenAI API key
- Google Gemini API key (for recognition)

### Installation

```bash
# Clone the repository
git clone https://github.com/nitishsjsucs/RoboScoutHCBP.git
cd RoboScoutHCBP

# Install dependencies for each module
pip install openai pyaudio httpx python-dotenv
pip install google-generativeai mcp starlette uvicorn
pip install fastmcp fastapi
```

### Running

```bash
# Terminal 1: Start Recognition MCP Server
cd recognitionMCP
python main.py  # Runs on port 8000

# Terminal 2: Start Actions MCP Server
cd actionsMCP
python dogoMCP.py  # Runs on port 8001

# Terminal 3: Start the Voice Agent
cd openaiRealtimeAPI
export OPENAI_API_KEY=your_key
python main.py
```

### Configuration

Create a `.env` file in each module directory:

```env
# openaiRealtimeAPI/.env
OPENAI_API_KEY=your_openai_key

# recognitionMCP/.env
GOOGLE_API_KEY=your_gemini_key
GEMINI_MODEL=gemini-1.5-flash
```

---

## My Contributions

- **OpenAI Realtime Voice Agent** — Built the full-duplex voice agent using OpenAI's Realtime API with streaming PCM audio I/O, server-side VAD, and automatic MCP tool dispatch for mid-conversation robot actions and person lookups.
- **MCP Architecture Design** — Designed the modular three-server MCP architecture allowing independent deployment and composition of recognition, robot control, and voice capabilities.
- **ADB Robot Control Layer** — Developed the ADB-based control system that translates high-level commands (sit, greet, love) into precise screen-coordinate tap sequences on the Unitree Go2 companion app.
- **Gemini-Powered Name Recognition** — Implemented the AI fuzzy name matching system using Google Gemini that handles misheard names, nicknames, and spelling variations against a participant directory.
- **Local Voice Agent Fallback** — Created the offline-capable voice agent using Ollama/LiteLLM with custom tool-call parsing for environments without internet access.

---

## License

MIT License — see [LICENSE](LICENSE) for details.
