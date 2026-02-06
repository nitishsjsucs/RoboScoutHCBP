# Convex Voice Assistant

A real-time voice AI agent for tech events that greets attendees, recognizes them by name using fuzzy matching, and has personalized conversations about their work.

## Features

- **Real-time voice conversation** - Talk naturally with the AI assistant
- **Name recognition** - Fuzzy matching against participant database via MCP server
- **Multiple STT options** - Choose between Moonshine (fast) or NVIDIA Parakeet (accurate)
- **Personalized interactions** - Remembers context and discusses attendees' work
- **Reset functionality** - "New Person" button to start fresh conversations
- **Web UI & Phone interface** - Multiple ways to interact

## Requirements

### System Requirements
- **Windows** (tested) or Linux/macOS
- **Python 3.12** (required for NVIDIA Parakeet STT with CUDA)
- **NVIDIA GPU** with CUDA support (optional, for Parakeet STT)
- **8GB+ RAM** recommended

### Software Dependencies
- [Ollama](https://ollama.ai/) - Local LLM inference
- [uv](https://github.com/astral-sh/uv) - Python package manager (recommended)

### External Services
- **MCP Server** - Local name recognition server (runs on `localhost:8000`)

## Installation

### Option A: Basic Setup (Moonshine STT - Python 3.12+)

```bash
# Create virtual environment
py -3.12 -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/macOS

# Install dependencies
pip install fastrtc[stt] kokoro-onnx loguru ollama requests gradio

# Download Ollama model
ollama pull gemma3:4b
```

### Option B: Full Setup with NVIDIA Parakeet STT (Python 3.12 + CUDA)

```bash
# Create Python 3.12 virtual environment
py -3.12 -m venv .venv312
.venv312\Scripts\activate  # Windows

# Install PyTorch with CUDA
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121

# Install NeMo toolkit for Parakeet
pip install "nemo_toolkit[asr] @ git+https://github.com/NVIDIA/NeMo.git"
pip install sacrebleu

# Install other dependencies
pip install fastrtc loguru ollama requests gradio kokoro-onnx

# Download Ollama model
ollama pull gemma3:4b
```

## Usage

### Start the MCP Server (required)
In a separate terminal, start the name recognition MCP server:
```bash
cd path/to/recognitionMCP
python http_server_local.py
```

### Run the Voice Assistant

**With Moonshine STT (default, fast):**
```bash
python local_voice_chat_advanced.py
```

**With NVIDIA Parakeet STT (more accurate):**
```bash
python local_voice_chat_advanced.py --stt parakeet
```

**With phone interface:**
```bash
python local_voice_chat_advanced.py --phone
```

### Command Line Options

| Option | Description |
|--------|-------------|
| `--stt moonshine` | Use Moonshine STT (default, fast, ~100ms) |
| `--stt parakeet` | Use NVIDIA Parakeet-TDT-0.6B (accurate, requires CUDA) |
| `--phone` | Launch with phone number interface |
| `--reset` | Reset conversation history on startup |

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Microphone    │────▶│   STT Model     │────▶│   Ollama LLM    │
│   (WebRTC)      │     │ (Moonshine/     │     │   (gemma3:4b)   │
└─────────────────┘     │  Parakeet)      │     └────────┬────────┘
                        └─────────────────┘              │
                                                         │
┌─────────────────┐     ┌─────────────────┐              │
│   Speaker       │◀────│   TTS Model     │◀─────────────┘
│   (WebRTC)      │     │   (Kokoro)      │
└─────────────────┘     └─────────────────┘
                                │
                        ┌───────▼───────┐
                        │  MCP Server   │
                        │ (Name Lookup) │
                        └───────────────┘
```

## STT Model Comparison

| Model | Speed | Accuracy | GPU Required | Model Size |
|-------|-------|----------|--------------|------------|
| Moonshine | ~100ms | Good | No | ~100MB |
| Parakeet-TDT-0.6B | ~200ms | Excellent | Yes (CUDA) | ~600MB |

## Troubleshooting

### "Torch not compiled with CUDA enabled"
- Use Python 3.12 (not 3.13) - CUDA PyTorch wheels don't support 3.13 yet
- Install PyTorch with CUDA: `pip install torch --index-url https://download.pytorch.org/whl/cu121`

### "No module named 'kokoro_onnx'"
```bash
pip install kokoro-onnx
```

### "Connection refused" to MCP server
- Ensure the MCP server is running on `localhost:8000`
- Check that `http_server_local.py` is started

### Audio format errors
- The app uses Python's built-in `wave` module for reliable audio handling
- Ensure your microphone is working in browser

## License

MIT License
