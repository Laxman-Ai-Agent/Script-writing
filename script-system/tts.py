"""ElevenLabs TTS (only when the user asks): every part x.txt in 16x9/11labs and 9x16/11labs -> x.mp3 beside it.

Usage: python -X utf8 script-system/tts.py <script folder | 16x9 | 9x16 | 11labs folder | part.txt> [--test] [--force]
  a script folder = both 11labs folders; parts that already have an .mp3 are skipped unless --force
  --key=<file in credentials/> = use that key file instead of the channel's (e.g. --key=elevenlabs-zumba.key)
  --test = only the first 120 characters of the first part (cheap key/voice check), saved as <name>_test.mp3
  The user merges the parts and puts the merged mp3 in 16x9 / 9x16 (not in 11labs).
Voice: per channel in VOICES (Dark World set; other channels refuse until given a voice).
Key: script-system/credentials/<keyfile of the channel in VOICES> (gitignored). Stdlib only.
"""
import json, re, sys, urllib.request, urllib.error
from pathlib import Path

HERE = Path(__file__).parent
# channel folder -> (ElevenLabs voice ID, key file in credentials/). Each channel can be a different 11labs account (user 2026-12-16).
VOICES = {
    "dark-world": ("hgjShaCCXwAqu1im8VO6", "elevenlabs.key"),
    "zumba-fitness": ("5etxLqxrqKuLFDTgdiUD", "elevenlabs-zumba.key"),  # friend's account (user 2026-12-16)
}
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


def speak(text, key, voice):
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=mp3_44100_128",
        data=json.dumps({"text": text, "model_id": MODEL, "voice_settings": SETTINGS}).encode("utf-8"),
        headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"},
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"ElevenLabs {e.code}: {e.read().decode('utf-8', 'replace')[:300]}")


def targets(src):
    """Part files to convert: a part .txt, an 11labs folder, 16x9 / 9x16, or a whole script folder."""
    if src.is_file():
        return [src]
    if src.name == "11labs":
        return sorted(src.glob("*.txt"))
    return sorted(src.glob("11labs/*.txt")) + sorted(src.glob("*/11labs/*.txt"))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    test, force = "--test" in sys.argv, "--force" in sys.argv
    if not args:
        sys.exit(__doc__)
    src0 = Path(args[0]).resolve()
    voice, keyfile = next((v for ch, v in VOICES.items() if ch in src0.parts), (None, None))
    if not voice:
        sys.exit(f"no voice ID set for this channel (known: {', '.join(VOICES)}); give the voice ID")
    files = targets(src0)
    if not files:
        sys.exit("no part .txt files found (run parts.py first)")
    keyfile = next((a[6:] for a in sys.argv if a.startswith("--key=")), keyfile)  # other account's key, same voice
    key = (HERE / "credentials" / keyfile).read_text().strip()
    for src in files:
        out = src.with_suffix(".mp3")
        if test:
            out = out.with_name(out.stem + "_test.mp3")
        elif out.exists() and not force:
            print(f"skip {out.name} (exists)")
            continue
        text = src.read_text(encoding="utf-8").strip()
        text = text[:120] if test else text
        audio = b"".join(speak(c, key, voice) for c in chunks(text))
        out.write_bytes(audio)
        print(f"{out}  ({len(text)} chars, {len(audio)//1024} KB)")
        if test:
            break


if __name__ == "__main__":
    assert all(len(c) <= MAX_CHARS for c in chunks("అ. " * 5000)) and len(chunks("అ. " * 5000)) > 1
    main()
