#!/usr/bin/env python3
"""Paint a scene's pictures with OpenAI's image API, rather than by hand in
ChatGPT: the realistic one from its prompt, the Ghibli one by painting the
realistic one again.

    python3 tools/paint.py kids-room realistic         # one draft
    python3 tools/paint.py kids-room realistic -n 2    # two to choose from
    python3 tools/paint.py kids-room ghibli            # the realistic, repainted
    python3 tools/paint.py kids-room ghibli --dry      # say what would be sent

**realistic** sends `art/<scene>/realistic.prompt.md`: the whole file, or,
where it is written as notes with the prompt quoted (`> ` lines), the first
quoted part. **ghibli** sends `art/<scene>/realistic.png` to be painted
again in the look of `art/kitchen/ghibli.png`, with
`art/<scene>/ghibli.prompt.md` if there is one, else a prompt made from the
scene file, naming every thing in it so none is lost; that prompt is then
kept as `art/<scene>/ghibli.prompt.md`, as the one that made the picture.
`--from` repaints another picture instead.

Each picture comes back as a draft, `art/<scene>/<style>.draft-<k>.png`,
never over one already there, and is looked at before it is kept: the one
chosen is renamed `art/<scene>/<style>.png`, and the rest deleted. Drafts
are never committed (.gitignore). Every picture is 1536 × 1024, the size
of every scene; one that comes back otherwise is said so.

The key is `OPENAI_API_KEY`, else the macOS keychain's `openai-api-key`,
put there with `security add-generic-password -a "$USER" -s openai-api-key -w`
(it asks for the key, and shows nothing). It is sent only to OpenAI, and
never printed. The API is billed per picture, apart from any ChatGPT plan.
Python's standard library only.
"""
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.openai.com/v1/images"
# the image API's own default for an edit, and its pick where editing
# precision matters: a repaint must keep every thing where it was
MODEL = "gpt-image-2.6-sunburst"
SIZE = "1536x1024"
# the Ghibli picture every repaint takes its look from
LOOK = ROOT / "art" / "kitchen" / "ghibli.png"


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("scene", help="the scene's id, as in scenes/<id>.json")
    p.add_argument("style", choices=["realistic", "ghibli"])
    p.add_argument("-n", type=int, default=1, choices=range(1, 5),
                   help="drafts to make, 1 to 4 (each is billed)")
    p.add_argument("--quality", default="high", choices=["low", "medium", "high"])
    p.add_argument("--model", default=MODEL)
    p.add_argument("--from", dest="source", type=Path,
                   help="for ghibli: the picture to repaint, not realistic.png")
    p.add_argument("--dry", action="store_true", help="say what would be sent")
    args = p.parse_args()

    scene_file = ROOT / "scenes" / f"{args.scene}.json"
    if not scene_file.exists():
        sys.exit(f"no scene {args.scene!r}: {scene_file.relative_to(ROOT)} is missing")
    scene = json.loads(scene_file.read_text())
    art = ROOT / "art" / args.scene

    fields = {"model": args.model, "size": SIZE, "quality": args.quality, "n": args.n}
    images = []
    keep_prompt = None
    if args.style == "realistic":
        prompt = read_prompt(art / "realistic.prompt.md")
    else:
        source = args.source or art / "realistic.png"
        if not source.exists():
            sys.exit(f"nothing to repaint: {source} is missing (paint realistic first, or --from)")
        images = [source, LOOK] if source.resolve() != LOOK.resolve() else [source]
        given = art / "ghibli.prompt.md"
        if given.exists():
            prompt = read_prompt(given)
        else:
            prompt = ghibli_prompt(scene)
            keep_prompt = given
    fields["prompt"] = prompt

    print(f"{args.scene} {args.style}: {args.n} × {SIZE}, {args.quality}, {args.model}")
    for image in images:
        print(f"  with {image.relative_to(ROOT) if image.is_relative_to(ROOT) else image}")
    print()
    print(prompt)
    print()
    if args.dry:
        print("dry: nothing sent")
        return

    key = api_key()
    if images:
        answer = post_multipart(f"{API}/edits", key, fields, images)
    else:
        answer = post_json(f"{API}/generations", key, fields)

    made = []
    for item in answer.get("data", []):
        png = base64.b64decode(item["b64_json"])
        out = next_draft(art, args.style)
        out.write_bytes(png)
        made.append(out)
        size = png_size(png)
        note = "" if size == (1536, 1024) else f"  — {size[0]} × {size[1]}, not 1536 × 1024"
        print(f"wrote {out.relative_to(ROOT)}{note}")
    if not made:
        sys.exit("the API answered with no picture")
    if keep_prompt is not None:
        keep_prompt.write_text(f"{prompt}\n")
        print(f"wrote {keep_prompt.relative_to(ROOT)}, the prompt that made it")
    usage = answer.get("usage")
    if usage:
        print(f"usage: {json.dumps(usage)}")


def read_prompt(path: Path) -> str:
    """The prompt in a prompt file: all of it, or its first quoted part."""
    if not path.exists():
        sys.exit(f"no prompt: {path.relative_to(ROOT)} is missing")
    lines = path.read_text().splitlines()
    quoted, started = [], False
    for line in lines:
        if line.startswith(">"):
            quoted.append(line[1:].removeprefix(" "))
            started = True
        elif started:
            break
    text = "\n".join(quoted if quoted else lines)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def ghibli_prompt(scene: dict) -> str:
    """A repaint's prompt, from the scene file: its name and every thing's."""
    names = sorted({t["name"]["en"] for t in scene["things"].values()})
    things = ", ".join(names[:-1]) + f" and {names[-1]}" if len(names) > 1 else names[0]
    place = scene["name"]["en"]
    return (
        f"Paint the first picture, a {place}, again in the Studio Ghibli–inspired "
        "style of the second: hand-painted, warm light, soft colours and gentle "
        f"detail. Keep the {place} exactly as it is in the first picture — the "
        "same view, landscape, 1536 × 1024, and every thing in it in the same "
        "place and at the same size, so the two pictures line up. Take nothing "
        "from the second picture but its look. No people, no text and no logos.\n\n"
        f"Keep each of these clearly visible and easy to tell apart: {things}."
    )


def api_key() -> str:
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if key:
        return key
    try:
        key = subprocess.run(
            ["security", "find-generic-password", "-s", "openai-api-key", "-w"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        key = ""
    if not key:
        sys.exit("no key: set OPENAI_API_KEY, or put it in the keychain with\n"
                 '  security add-generic-password -a "$USER" -s openai-api-key -w')
    return key


def post_json(url: str, key: str, fields: dict) -> dict:
    body = json.dumps(fields).encode()
    return send(url, key, body, "application/json")


def post_multipart(url: str, key: str, fields: dict, images: list[Path]) -> dict:
    boundary = uuid.uuid4().hex
    parts = []
    for name, value in fields.items():
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n'
            f"{value}\r\n".encode()
        )
    for image in images:
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="image[]"; '
            f'filename="{image.name}"\r\nContent-Type: image/png\r\n\r\n'.encode()
            + image.read_bytes()
            + b"\r\n"
        )
    parts.append(f"--{boundary}--\r\n".encode())
    return send(url, key, b"".join(parts), f"multipart/form-data; boundary={boundary}")


def send(url: str, key: str, body: bytes, kind: str) -> dict:
    request = urllib.request.Request(
        url, data=body, method="POST",
        headers={"Authorization": f"Bearer {key}", "Content-Type": kind},
    )
    print("painting… (a minute or two)", flush=True)
    try:
        with urllib.request.urlopen(request, timeout=600) as response:
            return json.load(response)
    except urllib.error.HTTPError as e:
        text = e.read().decode(errors="replace")
        try:
            text = json.loads(text)["error"]["message"]
        except (ValueError, KeyError, TypeError):
            pass
        sys.exit(f"OpenAI said {e.code}: {text}")
    except urllib.error.URLError as e:
        sys.exit(f"could not reach OpenAI: {e.reason}")


def next_draft(art: Path, style: str) -> Path:
    art.mkdir(parents=True, exist_ok=True)
    k = 1
    while (art / f"{style}.draft-{k}.png").exists():
        k += 1
    return art / f"{style}.draft-{k}.png"


def png_size(png: bytes) -> tuple[int, int]:
    if png[:8] != b"\x89PNG\r\n\x1a\n":
        return (0, 0)
    return (int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big"))


if __name__ == "__main__":
    main()
