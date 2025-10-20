import os
from dotenv import load_dotenv

load_dotenv()

DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY")

SERVER_HOST = "localhost"
SERVER_PORT = 8000

SAMPLE_RATE = 16000
CHANNELS = 1
CHUNK_DURATION_MS = 30

STORAGE_DIR = "data/utterances"
AUDIO_FORMAT = "wav"
