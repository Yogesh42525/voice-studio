import os, re, subprocess, sys
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "elevenlabs"], check=True)
from elevenlabs.client import ElevenLabs

WORK = os.path.abspath(os.path.dirname(__file__))
script_path = os.path.join(WORK, "script.txt")
raw_script = open(script_path, encoding="utf-8").read().strip()
if not raw_script:
    raise RuntimeError("script.txt is empty")

# Strip [tags] like [boom], [meme:shocked] so they are never spoken
clean_text = re.sub(r"\[[^\]]+\]", "", raw_script)
clean_text = " ".join(clean_text.split())
print("VOICE TEXT:", clean_text, flush=True)

api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip() or "sk_f0ad3e65a5c96365562c86f5ff7f1503c73629b2721685f5"
client = ElevenLabs(api_key=api_key)
voice_id = os.environ.get("VOICE_ID", "pNInz6obpgDQGcFmaJgB")  # Adam

raw_mp3 = os.path.join(WORK, "voice_raw.mp3")
audio = client.text_to_speech.convert(
    voice_id=voice_id,
    model_id="eleven_multilingual_v2",
    text=clean_text,
    voice_settings={"stability": 0.35, "similarity_boost": 0.80, "style": 0.50},
)
with open(raw_mp3, "wb") as f:
    for chunk in audio:
        if chunk:
            f.write(chunk)

out_mp3 = os.path.join(WORK, "sneeze_voice.mp3")
subprocess.run([
    "ffmpeg", "-y", "-i", raw_mp3,
    "-af", "atempo=1.28",
    "-c:a", "libmp3lame", "-b:a", "192k", out_mp3
], check=True)
print("=== DONE: voice.mp3 ===", flush=True)
