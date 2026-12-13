#!/usr/bin/env python3
"""Record the names: each thing's name in a language Ruya has a voice for,
in each form the language has, said by one of Edge's neural voices, as the
MP3 the app plays when the thing is tapped with the speaker on.

    python3 tools/voice.py en          # what is missing or out of date
    python3 tools/voice.py en --all    # every recording again
    python3 tools/voice.py en --dry    # say what would be recorded
    python3 tools/voice.py en kitchen  # one scene's, or a few

For every scene file and each thing in it, its name for one and for many
(and for two, in a language with a dual) is said with a full stop after it:
a statement's falling tone, and some voices give no sound for a bare word.
Edge's silence is trimmed from both ends, so a tap is answered at once and
the plural follows its singular closely, and ffmpeg writes
`public/scenes/<scene>/voice/<lang>/<thing>.<number>.mp3`, mono, 24 kHz,
48 kbps. A word said the same in two scenes is recorded once and copied.

A scene added before its recordings lists in its file the languages it
has them in, `"voiced": []` at first, and is skipped in any other unless
named. Name it to record it in one, listen, then add the language's code;
once every language with a voice is there, the list goes. `cargo test`
fails on recordings in a language the list leaves out.

What each recording says is logged in `art/<scene>/voice.<lang>.json`, by
the name it was made for, so `cargo test` catches a name changed since its
recording; running this again redoes just that one. It is logged as it is
made, so a run Edge cuts short, by giving no sound, goes on from there
when run again. A new voice redoes them all, and goes in `Lang::voice`
(src/lang.rs) too.

A browser keeps each recording it has said, by its address, its voice and
its name (src/cache.rs), and never asks for it again. A recording made
again under the name and voice it had is one the browser does not know
has changed, so this says when that happened: then raise `VERSION` in
src/cache.rs, and every browser fetches the recordings afresh.

Edge gives a different recording of the same text every time, so a
recording is checked by listening, not by its bytes or its length. Needs
edge-tts (pip install edge-tts) and ffmpeg (brew install ffmpeg).
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# the voice per language, picked by ear
VOICES = {
    "en": "en-US-AvaNeural",
    "de": "de-DE-KatjaNeural",
    "ar": "ar-SA-HamedNeural",
    "sv": "sv-SE-SofieNeural",
    "es": "es-ES-ElviraNeural",
    "uk": "uk-UA-PolinaNeural",
    "he": "he-IL-HilaNeural",
    "ja": "ja-JP-KeitaNeural",
    "pt": "pt-PT-DuarteNeural",
}

# what to say instead, where a voice reads the written name wrong: by the
# name, or by the thing and its number where one written word is two, as
# حملان is the lamb's dual and its plural, said apart with their vowels
SAY = {
    "en": {},
    "de": {},
    "ar": {
        # without vowels, a dowry, haste and "my grandfather"
        "مهر": "مُهْر",
        "مهران": "مُهْران",
        "عجل": "عِجْل",
        "عجلان": "عِجْلان",
        "جدي": "جَدْي",
        "جديان": "جَدْيان",
        # without vowels, a load, carried
        "حمل": "حَمَل",
        "lamb.two": "حَمَلان",
        "lamb.many": "حُمْلان",
        # misread without vowels, so said as the scene's readings have them:
        # the bathroom's and the bedroom's, heard on 2026-12-11
        "حوضا استحمام": "حَوْضَا اسْتِحْمَام",
        "شطافتان": "شَطَّافَتَان",
        "مشطان": "مُشْطَان",
        "صنبوران": "صُنْبُورَان",
        "مجفف شعر": "مُجَفِّفُ شَعْر",
        "مجففا شعر": "مُجَفِّفَا شَعْر",
        "فرشاتا شعر": "فُرْشَاتَا شَعْر",
        "فرش شعر": "فُرَشُ شَعْر",
        "سلتا غسيل": "سَلَّتَا غَسِيل",
        "رداءا حمام": "رِدَاءَا حَمَّام",
        "أسرة": "أَسِرَّة",
        "ظهر سرير": "ظَهْرُ سَرِير",
        "ظهرا سرير": "ظَهْرَا سَرِير",
        "ظهور أسرة": "ظُهُورُ أَسِرَّة",
        "صندوقا مجوهرات": "صُنْدُوقَا مُجَوْهَرَات",
        "كرسي بلا ظهر": "كُرْسِيٌّ بِلَا ظَهْر",
        "كرسيان بلا ظهر": "كُرْسِيَّانِ بِلَا ظَهْر",
        "كراسي بلا ظهر": "كَرَاسِيُّ بِلَا ظَهْر",
        "ربطتا عنق": "رَبْطَتَا عُنُق",
        "محافظ": "مَحَافِظ",
    },
    "sv": {},
    "es": {},
    "uk": {},
    "he": {},
    "ja": {},
    "pt": {},
}

# the numbers a language has, as `Lang::numbers` in src/lang.rs, by the code
# that names its recording and the scene file's field for it
NUMBERS = {
    "en": ["one", "many"],
    "de": ["one", "many"],
    "ar": ["one", "two", "many"],
    "sv": ["one", "many"],
    "es": ["one", "many"],
    "uk": ["one", "many"],
    "he": ["one", "many"],
    "ja": ["one"],
    "pt": ["one", "many"],
}
FIELDS = {"one": "name", "two": "dual", "many": "plural"}

# Edge's silence off both ends, a breath of it kept: 40 ms before the word,
# 120 ms after it
TRIM = (
    "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.04,"
    "areverse,"
    "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.12,"
    "areverse"
)


def record(text, voice, out):
    """`text` said by `voice`, trimmed, as an MP3 at `out`."""
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "raw.mp3"
        # Edge now and then sends no sound at all, sometimes several times
        # running; it comes on a later try, the waits doubling to half a
        # minute, a minute and a half in all
        for attempt in range(8):
            said = subprocess.run(
                [sys.executable, "-m", "edge_tts", "-v", voice, "-t", f"{text}.",
                 "--write-media", str(raw)],
                capture_output=True,
            )
            if said.returncode == 0 and raw.exists() and raw.stat().st_size > 2000:
                break
            time.sleep(min(2**attempt, 30))
        else:
            sys.exit(f"{voice} gave no sound for '{text}'")
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", TRIM,
             "-ac", "1", "-ar", "24000", "-c:a", "libmp3lame", "-b:a", "48k",
             "-map_metadata", "-1", "-id3v2_version", "0", str(out)],
            check=True,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("lang", choices=sorted(VOICES))
    parser.add_argument("scenes", nargs="*", help="scene ids; every scene if none")
    parser.add_argument("--all", action="store_true", help="record every name again")
    parser.add_argument("--dry", action="store_true", help="say what would be recorded")
    args = parser.parse_args()
    lang, voice = args.lang, VOICES[args.lang]

    made = {}  # what was said this run, by its recording
    count = 0
    redone = 0  # recordings made again under the name and voice they had
    paths = sorted((ROOT / "scenes").glob("*.json"))
    if args.scenes:
        unknown = set(args.scenes) - {p.stem for p in paths}
        if unknown:
            sys.exit(f"no scene {', '.join(sorted(unknown))}")
        paths = [p for p in paths if p.stem in args.scenes]
    for path in paths:
        scene = json.loads(path.read_text())
        sid = scene["id"]
        listed = lang in scene.get("voiced", [lang])
        if not listed and not args.scenes:
            # a scene not recorded in this language yet: recorded only when
            # named, so a run for another scene's sake does not half record it
            print(f"  {sid}: not voiced in {lang}, skipped; name it to record it")
            continue
        out = ROOT / "public" / "scenes" / sid / "voice" / lang
        log_path = ROOT / "art" / sid / f"voice.{lang}.json"
        log = json.loads(log_path.read_text()) if log_path.exists() else {"voice": voice, "said": {}}
        again = args.all or log["voice"] != voice
        # logged as each is made, so a run Edge cuts short keeps what it
        # made and the next goes on from there; at the end the log is the
        # scene's names, and a name it no longer has goes
        kept = {} if again else dict(log["said"])

        def keep(key, name):
            kept[key] = name
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_path.write_text(json.dumps({"voice": voice, "said": kept},
                                           ensure_ascii=False, indent="\t") + "\n")

        said = {}
        for tid, thing in sorted(scene["things"].items()):
            for number in NUMBERS[lang]:
                name = thing[FIELDS[number]][lang]
                key = f"{tid}.{number}"
                said[key] = name
                clip = out / f"{key}.mp3"
                if not again and clip.exists() and log["said"].get(key) == name:
                    continue
                text = SAY[lang].get(key, SAY[lang].get(name, name))
                print(f"  {sid}/{key}: {text}")
                count += 1
                redone += log["voice"] == voice and log["said"].get(key) == name
                if args.dry:
                    continue
                out.mkdir(parents=True, exist_ok=True)
                if text in made:
                    shutil.copyfile(made[text], clip)
                else:
                    record(text, voice, clip)
                    made[text] = clip
                keep(key, name)

        # a thing taken out, or renamed, leaves no recording behind
        for stale in sorted(out.glob("*.mp3")) if out.exists() else []:
            if stale.stem not in said:
                print(f"  {sid}/{stale.name}: no name's, removed")
                if not args.dry:
                    stale.unlink()
        if not args.dry:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log = {"voice": voice, "said": said}
            log_path.write_text(json.dumps(log, ensure_ascii=False, indent="\t") + "\n")
            if not listed:
                print(f"  {sid}: once they are heard, add \"{lang}\" to its \"voiced\"")

    print(f"{lang}, {voice}: {count} recording{'s' * (count != 1)} "
          f"{'to make' if args.dry else 'made'}")
    if redone:
        print(f"{redone} of them {'would be' if args.dry else 'were'} made again under the "
              f"name and voice they had: raise VERSION in src/cache.rs, or a "
              f"browser that kept the old one goes on saying it")


if __name__ == "__main__":
    main()
