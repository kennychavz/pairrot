import pyaudio
import wave
import sys
import os
import requests
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import SERVER_HOST, SERVER_PORT, SAMPLE_RATE, CHANNELS

CHUNK = 1024
FORMAT = pyaudio.paInt16
RECORD_SECONDS = 5

def record_audio():
    print("="*60)
    print("🎤 RECORDING AUDIO")
    print("="*60)

    p = pyaudio.PyAudio()

    print(f"\n📋 Available audio devices:")
    for i in range(p.get_device_count()):
        info = p.get_device_info_by_index(i)
        if info['maxInputChannels'] > 0:
            print(f"  [{i}] {info['name']}")

    print(f"\n⚙️  Using default microphone")
    print(f"   Sample rate: {SAMPLE_RATE}")
    print(f"   Channels: {CHANNELS}")
    print(f"   Duration: {RECORD_SECONDS} seconds")

    stream = p.open(
        format=FORMAT,
        channels=CHANNELS,
        rate=SAMPLE_RATE,
        input=True,
        frames_per_buffer=CHUNK
    )

    print(f"\n🔴 RECORDING... (speak now)")

    frames = []
    for i in range(0, int(SAMPLE_RATE / CHUNK * RECORD_SECONDS)):
        data = stream.read(CHUNK)
        frames.append(data)

        if i % 10 == 0:
            print(".", end="", flush=True)

    print("\n✅ Recording complete!")

    stream.stop_stream()
    stream.close()
    p.terminate()

    os.makedirs("temp", exist_ok=True)
    temp_file = f"temp/recording_{datetime.now().strftime('%Y%m%d_%H%M%S')}.wav"

    wf = wave.open(temp_file, 'wb')
    wf.setnchannels(CHANNELS)
    wf.setsampwidth(p.get_sample_size(FORMAT))
    wf.setframerate(SAMPLE_RATE)
    wf.writeframes(b''.join(frames))
    wf.close()

    print(f"💾 Temporary file: {temp_file}")

    return temp_file


def send_to_backend(audio_file, image_path=None):
    print(f"\n📤 Sending to backend server...")

    url = f"http://{SERVER_HOST}:{SERVER_PORT}/transcribe"

    files = {}
    data = {}

    with open(audio_file, 'rb') as f:
        files['audio'] = ('recording.wav', f, 'audio/wav')

        if image_path and os.path.exists(image_path):
            print(f"🖼️  Including image: {image_path}")
            data['image_path'] = os.path.abspath(image_path)

        response = requests.post(url, files=files, data=data)

    if response.status_code == 200:
        result = response.json()

        print("\n" + "="*60)
        print("📝 TRANSCRIPTION RESULT")
        print("="*60)
        print(f"Text: \"{result['transcription']['text']}\"")
        print(f"Confidence: {result['transcription']['confidence']:.2%}")
        print(f"Sentiment: {result['sentiment']['label']} ({result['sentiment']['score']:.2f})")
        print(f"Saved on server: {result['audio_file']}")

        if 'image' in result:
            print("\n🖼️  IMAGE ANALYSIS")
            print("="*60)
            if 'analysis' in result['image'] and 'description' in result['image']['analysis']:
                print(f"Description: {result['image']['analysis']['description']}")
            else:
                print(f"Error: {result['image'].get('error', 'Unknown error')}")

        print("="*60 + "\n")

        os.remove(audio_file)
        print(f"🗑️  Deleted temporary file")

        return result
    else:
        print(f"❌ Server error: {response.status_code}")
        print(response.text)
        return None


def main():
    print("\n" + "="*60)
    print("🦜 PAIRROT AUDIO CLIENT")
    print(f"📡 Server: http://{SERVER_HOST}:{SERVER_PORT}")
    print("="*60)

    while True:
        print("\n" + "="*60)
        print("OPTIONS:")
        print("  1. Record & Transcribe")
        print("  2. Exit")
        print("="*60)

        choice = input("\nEnter choice (1 or 2): ").strip()

        if choice == '1':
            audio_file = record_audio()

            possible_images = [
                "data/image_samples/img.png",
                "data/image_samples/img.jpg",
                "data/image_samples/img.jpeg"
            ]

            image_path = None
            for img in possible_images:
                if os.path.exists(img):
                    image_path = img
                    break

            if not image_path:
                print(f"⚠️  No image found in data/image_samples/, continuing without image")

            send_to_backend(audio_file, image_path)
        elif choice == '2':
            print("👋 Goodbye!")
            break
        else:
            print("❌ Invalid choice")


if __name__ == "__main__":
    main()
