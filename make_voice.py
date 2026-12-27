import os, re, subprocess, sys

WORK = os.path.abspath(os.path.dirname(__file__))
script_name = os.environ.get("SCRIPT_FILE", "script.txt").strip()
script_path = os.path.join(WORK, script_name)
raw_script = open(script_path, encoding="utf-8").read().strip()
if not raw_script:
    raise RuntimeError(f"{script_name} is empty")

clean_text = re.sub(r"\[[^\]]+\]", "", raw_script)
clean_text = " ".join(clean_text.split())
print("VOICE TEXT:", clean_text, flush=True)

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "elevenlabs"], check=True)
from elevenlabs.client import ElevenLabs

api_key = os.environ.get("ELEVENLABS_API_KEY", "sk_37688e8aad83c9f41c74c86e6cfb31c149f75aaa6e302058").strip()
if not api_key:
    raise RuntimeError("Missing ELEVENLABS_API_KEY secret")

client = ElevenLabs(api_key=api_key)
voice_id = os.environ.get("VOICE_ID", "pNInz6obpgDQGcFmaJgB")  # Adam

raw_mp3 = os.path.join(WORK, "voice_raw.mp3")
audio = client.text_to_speech.convert(
    voice_id=voice_id,
    model_id="eleven_multilingual_v2",
    text=clean_text,
    voice_settings={
        "stability": 0.35,
        "similarity_boost": 0.80,
        "style": 0.55,
        "use_speaker_boost": True,
    },
)
with open(raw_mp3, "wb") as f:
    for chunk in audio:
        if chunk:
            f.write(chunk)

out_mp3 = os.path.join(WORK, "voice.mp3")
audio_filter = (
    "silenceremove=start_periods=1:start_threshold=-40dB:start_duration=0.02,"
    "areverse,"
    "silenceremove=start_periods=1:start_threshold=-40dB:start_duration=0.02,"
    "areverse,"
    "silenceremove=stop_periods=-1:stop_duration=0.08:stop_threshold=-40dB,"
    "asetrate=48000*1.06,aresample=44100,"
    "atempo=1.21,"
    "acompressor=threshold=0.08:ratio=4:attack=5:release=50,"
    "alimiter=limit=0.95"
)
subprocess.run([
    "ffmpeg", "-y", "-i", raw_mp3,
    "-af", audio_filter,
    "-c:a", "libmp3lame", "-b:a", "192k",
    out_mp3,
], check=True)
print("=== DONE: voice.mp3 ===", flush=True)
