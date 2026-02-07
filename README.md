# RoboScout - Autonomous Robot Dog with AI Voice & Face Recognition

An autonomous Unitree Go2 robot dog that can recognize individuals, pull up their LinkedIn profiles, and engage in personalized conversations using a realistic AI voice.

## Demo

[![Demo Video](https://img.youtube.com/vi/_fmo7HqPiLk/0.jpg)](https://youtube.com/shorts/_fmo7HqPiLk)

## Background

I won this Unitree Go2 robot dog at a hackathon and honestly couldn't think of much practical use for it. So I decided to turn it into something more interesting - an autonomous social robot that can recognize people and have informed conversations with them.

## Features

- **Autonomous Navigation** - The robot can move and navigate independently
- **Face Recognition** - Identifies individuals using computer vision
- **LinkedIn Integration** - Retrieves professional information about recognized individuals
- **Realistic Voice Conversations** - Uses OpenAI's realtime API for natural voice interactions with context about who it's talking to
- **Custom Hardware** - 3D-printed camera mounts and faceplates for additional sensors

## Project Structure

- `recognitionMCP/` - Face recognition and LinkedIn headline fetching
- `openaiRealtimeAPI/` - OpenAI realtime voice API integration
- `actionsMCP/` - Robot dog movement and action controls
- `kuttaCam/` - Camera streaming app
- `voiceAgentApp/` - iOS voice agent application
- `localAgent/` - Local voice chat capabilities

## Next Steps

- Integrate a depth camera to enable more sophisticated autonomous navigation and obstacle avoidance
