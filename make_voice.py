import os, re, subprocess, sys

WORK = os.path.abspath(os.path.dirname(__file__))
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "elevenlabs"], check=True)
from elevenlabs.client import ElevenLabs

api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
if not api_key:
    raise RuntimeError("Missing ELEVENLABS_API_KEY secret")

client = ElevenLabs(api_key=api_key)
voice_id = os.environ.get("VOICE_ID", "pNInz6obpgDQGcFmaJgB")  # Adam

def auto_tag(text):
    """Inject ElevenLabs v3 audio tags based on script mood."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    out = []
    for i, line in enumerate(lines):
        low = line.lower()
        tag = ""
        if any(w in low for w in ("whisper", "quiet", "hid", "crying", "scared", "shaking", "alone")):
            tag = "[whispers] "
        elif any(w in low for w in ("turned around", "door opened", "floated", "burned", "stopped", "woke up")):
            tag = "[nervous] "
        elif any(w in low for w in ("mom said", "tried to pull", "chains fell", "note said", "she wasn't")):
            tag = "[sighs] "
        elif any(w in low for w in ("that's when i realized", "so i", "now i'm the one", "and i never let")):
            tag = "[shouting] "
        out.append(f"{tag}{line}")
    return " ".join(out)

def strip_tags(text):
    return " ".join(re.sub(r"\[[^\]]+\]", "", text).split())

def synth(script_file, out_name):
    raw_script = open(os.path.join(WORK, script_file), encoding="utf-8").read().strip()
    if not raw_script:
        raise RuntimeError(f"{script_file} is empty")

    tagged_text = auto_tag(raw_script)
    clean_text = strip_tags(raw_script)
    print(f"=== {script_file} -> {out_name} ===", flush=True)

    raw_mp3 = os.path.join(WORK, f"raw_{out_name}")
    out_mp3 = os.path.join(WORK, out_name)

    # Try ElevenLabs v3 with audio tags first
    used_v3 = False
    try:
        audio = client.text_to_speech.convert(
            voice_id=voice_id,
            model_id="eleven_v3",
            text=tagged_text,
            voice_settings={
                "stability": 0.3,
                "similarity_boost": 0.8,
                "style": 0.55,
                "use_speaker_boost": True,
            },
        )
        with open(raw_mp3, "wb") as f:
            for chunk in audio:
                if chunk:
                    f.write(chunk)
        used_v3 = True
        print("Generated with eleven_v3 (audio tags active).", flush=True)
    except Exception as e:
        print(f"eleven_v3 failed ({e}); falling back to eleven_multilingual_v2 (Adam).", flush=True)

    if not used_v3:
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

    # Remove gaps/silence + Roblox rant speed/pitch + punchy compressor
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
    print(f"=== DONE: {out_name} ===", flush=True)

synth("script1.txt", "voice_1_rain.mp3")
synth("script2.txt", "voice_2_bell.mp3")
synth("script3.txt", "voice_3_tree.mp3")
