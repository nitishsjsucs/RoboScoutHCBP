# RoboScoutHCBP

A hackathon project that turns a **Unitree Go2 robot dog** into an event greeter. It holds
a live voice conversation, looks up the person it is talking to in an attendee list to get
their LinkedIn headline, and triggers robot gestures (sit, stand, greet, shake hands) mid-
conversation. Built for a Convex holiday party, which is where the "HCBP" and the party
CSVs in `recognitionMCP/` come from.

Demo: https://youtube.com/shorts/_fmo7HqPiLk

The robot control works by **driving the Unitree companion Android app over ADB** — each
"gesture" is a scripted sequence of screen taps at hardcoded coordinates, not a call into
a robot SDK. That is a hack, and it means the tap coordinates are specific to the app
version and screen the project was built against.

## How it fits together

A voice agent connects to OpenAI's Realtime API and is given tools from two local MCP
servers — one that identifies people, one that moves the dog:

- **`openaiRealtimeAPI/main.py`** — full-duplex voice agent. `gpt-4o-realtime-preview`,
  24 kHz 16-bit mono PCM over PyAudio, server-side VAD, MCP tools discovered over JSON-RPC
  from `http://localhost:8000/mcp` (with a hardcoded fallback tool list if discovery fails).
- **`recognitionMCP/main.py`** — MCP server over SSE exposing `identify_users(name_query)`.
  Fuzzy-matches a spoken name against `participants.csv` by prompting Gemini
  (`gemini-1.5-flash` by default), so misheard names and nicknames still resolve, and
  appends matches to a recognized-people log.
- **`actionsMCP/dogoMCP.py`** — FastMCP server: `sit_down`, `lie_down`, `greet`, `love`,
  `stand`. Each shells out to `adb shell input tap X Y`, switching between the app's Mode
  and Action tabs first.
- **`adbP2/`** — a second, wider ADB control surface (`shake_hand`, `crouch_down`,
  `show_heart`, `pounce`, `hand_stand`) as a FastAPI JSON-RPC server.
- **`localAgent/`** — an offline voice agent alternative. **Third-party code** (see
  Attribution).
- **`linekdinHeadlineFetch.py`**, `recognitionMCP/extract_names_headlines.py` — scripts
  that built the attendee CSVs.

Also in the repo, less finished: `kuttaCam/` (Expo camera-streaming app, still carrying
the default create-expo-app README), `kuttaCamRN/` (React Native rewrite), `kuttaServer/`
(Django server), `voiceAgentApp/` (Swift package), `mediaController/`, `website/` (a
one-page site for the demo), and `STL Files/` — 3D-printable camera mount and faceplate
for the dog.

## Running it

Needs: Python 3.9+, a Unitree Go2 with the companion Android app, ADB connected to the
phone, an OpenAI API key and a Google Gemini API key.

```bash
pip install openai pyaudio httpx python-dotenv
pip install google-generativeai mcp starlette uvicorn fastmcp fastapi

cd recognitionMCP && python main.py     # port 8000
cd actionsMCP    && python dogoMCP.py   # port 8001
cd openaiRealtimeAPI && python main.py  # the voice agent
```

Environment variables (see `recognitionMCP/.env.example`): `OPENAI_API_KEY`,
`GOOGLE_API_KEY`, optionally `GEMINI_MODEL`.

Expect to re-measure the tap coordinates in `actionsMCP/dogoMCP.py` and
`adbP2/adbFunctions.py` for your own phone and app version.

## Status

Hackathon-grade, and it worked on the night. It is not packaged, there are no tests beyond
`actionsMCP/test_dogo.py`, and several subdirectories are abandoned experiments toward the
same goal rather than parts of one running system.

## Attribution

- **`localAgent/`** is *Convex Voice Assistant* by **Jesús Copado**, MIT License,
  Copyright (c) 2025 — see `localAgent/LICENSE`. It is included here, not written by me.
- `kuttaCam/` is scaffolded from `create-expo-app`.
- Robot hardware is the Unitree Go2; control goes through Unitree's own Android app.

## A note on the attendee data

`recognitionMCP/participants.csv` and `ConvexHolidayPartyNamesHeadlines.csv` contain
several hundred real people's names paired with their LinkedIn headlines, collected for
the event demo. They are personal data belonging to identifiable third parties and should
not be in a public repository — they should be replaced with synthetic rows.
