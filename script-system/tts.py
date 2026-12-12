"""ElevenLabs TTS: script folder (or a .txt file) -> voice.mp3 (a single file x.txt -> x.mp3).

Usage: python -X utf8 script-system/tts.py <script folder | file.txt> [--test]
  --test = only the first 120 characters (cheap key/voice check), saved as <name>_test.mp3
Key: script-system/credentials/elevenlabs.key (gitignored). Stdlib only.
"""
import json, re, sys, urllib.request, urllib.error
from pathlib import Path

HERE = Path(__file__).parent
VOICE_ID = "hgjShaCCXwAqu1im8VO6"
MODEL = "eleven_v4_turbo"  # multilingual_v2 has NO Telugu; v3 / v4 / v4_turbo do (v4 = "eleven_v4")
SETTINGS = {"stability": 0.5, "similarity_boost": 0.9}  # v3 stability = 0 creative / 0.5 natural / 1 robust
MAX_CHARS = 4500  # ponytail: per-request cap, API allows ~10k; smaller keeps pauses/retries cheap


def chunks(text, limit=MAX_CHARS):
    """Split at sentence ends (. ? ! … newline) so no chunk exceeds limit."""
    parts, cur = [], ""
    for s in re.split(r"(?<=[.?!…\n])\s*", text):
        if cur and len(cur) + len(s) + 1 > limit:
            parts.append(cur.strip())
            cur = ""
        cur += s + " "
    if cur.strip():
        parts.append(cur.strip())
    return parts


def speak(text, key):
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}?output_format=mp3_44100_128",
        data=json.dumps({"text": text, "model_id": MODEL, "voice_settings": SETTINGS}).encode("utf-8"),
        headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"},
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"ElevenLabs {e.code}: {e.read().decode('utf-8', 'replace')[:300]}")


def main():
    args = [a for a in sys.argv[1:] if a != "--test"]
    test = "--test" in sys.argv
    if not args:
        sys.exit(__doc__)
    src = Path(args[0])
    one = src.is_file()  # a single file (e.g. 9x16/short_1.txt) -> short_1.mp3 beside it
    if src.is_dir():
        src = next((src / n for n in ("script.txt", "short.txt") if (src / n).exists()), None)
        if src is None:
            sys.exit("no script.txt / short.txt in that folder")
    text = src.read_text(encoding="utf-8").strip()
    key = (HERE / "credentials" / "elevenlabs.key").read_text().strip()
    out = src.with_suffix(".mp3") if one else src.with_name("voice.mp3")
    if test:
        out = out.with_name(out.stem + "_test.mp3")
    if test:
        text = text[:120]
    audio = b"".join(speak(c, key) for c in chunks(text))
    out.write_bytes(audio)
    print(f"{out}  ({len(text)} chars, {len(audio)//1024} KB)")


if __name__ == "__main__":
    assert all(len(c) <= MAX_CHARS for c in chunks("అ. " * 5000)) and len(chunks("అ. " * 5000)) > 1
    main()
