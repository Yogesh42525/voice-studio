import os, re, subprocess, sys

WORK = os.path.abspath(os.path.dirname(__file__))
script_path = os.path.join(WORK, "script.txt")
raw_script = open(script_path, encoding="utf-8").read().strip()
if not raw_script:
    raise RuntimeError("script.txt is empty")

# Strip [tags] so they are never spoken
clean_text = re.sub(r"\[[^\]]+\]", "", raw_script)
clean_text = " ".join(clean_text.split())
print("VOICE TEXT:", clean_text, flush=True)

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "elevenlabs"], check=True)
from elevenlabs.client import ElevenLabs

api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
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

out_mp3 = os.path.join(WORK, "sneeze_voice.mp3")

# 1) Remove gaps/silence (start, middle, end)
# 2) Pitch +6% (asetrate + resample)
# 3) Total speed ~1.28x (atempo 1.21 on top of 1.06 pitch)
# 4) Compressor + limiter for punchy rant audio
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

print("=== DONE: sneeze_voice.mp3 ===", flush=True)
