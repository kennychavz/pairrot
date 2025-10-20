from fastapi import FastAPI, File, UploadFile, Form
from fastapi.responses import JSONResponse
import os
import sys
import wave
import requests
from datetime import datetime
import json
import base64
from dotenv import load_dotenv

load_dotenv(override=True)

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import DEEPGRAM_API_KEY, SAMPLE_RATE, CHANNELS

app = FastAPI()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
print(f"🔑 Loaded OPENAI_API_KEY: {OPENAI_API_KEY[:20] if OPENAI_API_KEY else 'NOT SET'}...")
print(f"🔑 Loaded OPENROUTER_API_KEY: {OPENROUTER_API_KEY[:20] if OPENROUTER_API_KEY else 'NOT SET'}...")


@app.get("/")
async def root():
    return {"status": "Pairrot Audio API", "version": "1.0"}


def analyze_image_with_gemini(image_path: str) -> dict:
    print(f"🖼️  Analyzing image with Gemini Flash (via OpenRouter)...")

    if not OPENROUTER_API_KEY:
        print("❌ OPENROUTER_API_KEY not configured")
        return {"error": "OPENROUTER_API_KEY not configured"}

    with open(image_path, "rb") as image_file:
        image_data = base64.b64encode(image_file.read()).decode('utf-8')

    file_ext = os.path.splitext(image_path)[1].lower()
    mime_type_map = {
        '.png': 'image/png',
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.gif': 'image/gif',
        '.webp': 'image/webp'
    }
    mime_type = mime_type_map.get(file_ext, 'image/jpeg')

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "google/gemini-2.0-flash-exp:free",
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "Describe what you see in this image in detail. Include objects, people, activities, setting, and any notable features."
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{image_data}"
                        }
                    }
                ]
            }
        ],
        "max_tokens": 300
    }

    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers=headers,
        json=payload
    )

    if response.status_code == 200:
        result = response.json()
        description = result['choices'][0]['message']['content']
        print(f"✅ Image description: {description[:100]}...")
        return {
            "description": description,
            "model": "google/gemini-2.0-flash-exp:free"
        }
    else:
        print(f"❌ OpenRouter error: {response.status_code}")
        print(response.text)
        return {"error": f"OpenRouter API error: {response.status_code}"}


@app.post("/transcribe")
async def transcribe_audio(audio: UploadFile = File(...), image_path: str = Form(None)):
    print("\n" + "="*60)
    print(f"📥 Received audio file: {audio.filename}")
    print("="*60)

    os.makedirs("data/recordings", exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    audio_filename = f"recording_{timestamp}.wav"
    audio_path = os.path.join("data/recordings", audio_filename)

    audio_bytes = await audio.read()
    print(f"📊 Audio size: {len(audio_bytes)} bytes")

    with open(audio_path, 'wb') as f:
        f.write(audio_bytes)

    print(f"💾 Saved to: {audio_path}")

    if not DEEPGRAM_API_KEY:
        return JSONResponse(
            status_code=500,
            content={"error": "DEEPGRAM_API_KEY not configured"}
        )

    print("📤 Sending to Deepgram...")

    headers = {
        'Authorization': f'Token {DEEPGRAM_API_KEY}',
        'Content-Type': 'audio/wav'
    }

    params = {
        'model': 'nova-2',
        'smart_format': 'true',
        'sentiment': 'true',
        'punctuate': 'true'
    }

    response = requests.post(
        'https://api.deepgram.com/v1/listen',
        headers=headers,
        params=params,
        data=audio_bytes
    )

    if response.status_code != 200:
        print(f"❌ Deepgram error: {response.status_code}")
        print(response.text)
        return JSONResponse(
            status_code=500,
            content={"error": f"Deepgram API error: {response.status_code}"}
        )

    result = response.json()

    transcript = result['results']['channels'][0]['alternatives'][0]['transcript']
    confidence = result['results']['channels'][0]['alternatives'][0]['confidence']
    words = result['results']['channels'][0]['alternatives'][0].get('words', [])

    sentiment_data = result['results'].get('sentiments', {})
    sentiment = sentiment_data.get('average', {})

    print("\n" + "="*60)
    print("📝 TRANSCRIPTION RESULT")
    print("="*60)
    print(f"Text: \"{transcript}\"")
    print(f"Confidence: {confidence:.2%}")
    print(f"Sentiment: {sentiment.get('sentiment', 'N/A')} ({sentiment.get('sentiment_score', 0):.2f})")
    print("="*60 + "\n")

    utterance_data = {
        'timestamp': datetime.now().isoformat(),
        'audio_file': os.path.abspath(audio_path),
        'transcription': {
            'text': transcript,
            'confidence': confidence,
            'words': words
        },
        'sentiment': {
            'label': sentiment.get('sentiment', 'neutral'),
            'score': sentiment.get('sentiment_score', 0.0)
        }
    }

    if image_path and os.path.exists(image_path):
        print(f"\n🖼️  Processing image: {image_path}")
        image_analysis = analyze_image_with_gemini(image_path)
        utterance_data['image'] = {
            'path': os.path.abspath(image_path),
            'analysis': image_analysis
        }
    elif image_path:
        print(f"⚠️  Image path provided but file not found: {image_path}")
        utterance_data['image'] = {
            'path': image_path,
            'error': 'File not found'
        }

    json_path = audio_path.replace('.wav', '.json')
    with open(json_path, 'w') as f:
        json.dump(utterance_data, f, indent=2)

    print(f"💾 Metadata saved: {json_path}\n")

    return JSONResponse(content=utterance_data)


if __name__ == "__main__":
    import uvicorn
    from config import SERVER_HOST, SERVER_PORT

    print(f"Starting Pairrot Audio API on {SERVER_HOST}:{SERVER_PORT}")
    uvicorn.run(app, host=SERVER_HOST, port=SERVER_PORT)
