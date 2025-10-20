# Pairrot - Multimodal Context & Memory System

Audio transcription system with vision analysis and semantic memory storage.

## Project Structure

```
pairrot/
├── src/
│   ├── config.py                    # Configuration and environment variables
│   ├── server/
│   │   └── simple_endpoint.py       # FastAPI server with transcription + vision
│   └── client/
│       └── simple_client.py         # Audio capture and API client
├── data/
│   ├── recordings/                  # Audio files + transcription JSON
│   └── image_samples/               # Sample images for testing
├── proposals/                       # Architecture proposals
│   └── continuous-visual-context-system.md
├── requirements.txt
├── .env
└── README.md
```

## Setup

1. Create virtual environment:
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure API keys in `.env`:
```env
DEEPGRAM_API_KEY=your_deepgram_key
OPENROUTER_API_KEY=your_openrouter_key
```

API keys needed:
- **Deepgram**: Sign up at https://deepgram.com
- **OpenRouter**: Sign up at https://openrouter.ai

## Usage

### Start the Server

```bash
./run_simple_server.sh
# OR
source .venv/bin/activate
python src/server/simple_endpoint.py
```

Server runs on `http://localhost:8000`

### Run the Client

```bash
./run_simple_client.sh
# OR
source .venv/bin/activate
python src/client/simple_client.py
```

The client will:
1. Capture audio from your microphone
2. Upload to `/transcribe` endpoint with optional image
3. Receive transcription + sentiment + image analysis
4. Save results to `data/recordings/`

## API Endpoints

### `POST /transcribe`
Upload audio for transcription and optional image analysis.

**Parameters:**
- `audio`: WAV file (multipart/form-data)
- `image_path`: Optional path to image file (form field)

**Response:**
```json
{
  "timestamp": "2025-10-18T15:03:06.728983",
  "audio_file": "/path/to/recording.wav",
  "transcription": {
    "text": "Hello? Hello?",
    "confidence": 0.798,
    "words": [...]
  },
  "sentiment": {
    "label": "neutral",
    "score": -0.057
  },
  "image": {
    "path": "/path/to/image.jpg",
    "analysis": {
      "description": "A group of nine people posing...",
      "model": "google/gemini-2.0-flash-exp:free"
    }
  }
}
```

## Features

- **Audio Transcription**: Deepgram Nova-2 with sentiment analysis
- **Vision Analysis**: Gemini Flash 2.0 via OpenRouter for image understanding
- **Metadata Storage**: JSON files with full transcription, sentiment, and visual context
- **Simple REST API**: FastAPI with multipart file uploads

## Data Storage

Each recording creates two files:
- `data/recordings/recording_YYYYMMDD_HHMMSS.wav` - Audio file
- `data/recordings/recording_YYYYMMDD_HHMMSS.json` - Metadata with transcription + vision analysis

## Roadmap

See `proposals/continuous-visual-context-system.md` for planned features:
- Continuous visual context capture (every 5 seconds)
- Action-based memory using vector embeddings
- Semantic search for similar past events
- Pattern recognition across interactions

## Configuration

Edit `src/config.py` to modify:
- Server host/port (default: localhost:8000)
- Sample rate (default: 16000 Hz)
- Audio channels (default: mono)
- Storage directories
