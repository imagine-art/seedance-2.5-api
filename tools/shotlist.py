#!/usr/bin/env python3
"""Turn a shot list into a ready-to-send Seedance 2.5 request, with its price.

    python tools/shotlist.py examples/shotlists/train.json > body.json

The request body goes to stdout and the summary to stderr. Nothing is submitted and no key is needed.
"""
from __future__ import annotations

import argparse
import json
import sys

import seedance_api as api

_TOP = {"rule", "sound", "shots", "image_url", "end_image_url", "resolution", "aspect_ratio"}
_SHOT = {"seconds", "framing", "action"}


def read_json(path: str) -> dict:
    try:
        with open(path, encoding="utf-8-sig") as handle:
            data = json.load(handle)
    except (OSError, ValueError) as error:
        raise api.SpecError(f"cannot read {path}: {error}") from error
    if not isinstance(data, dict):
        raise api.SpecError(f"{path} must contain a JSON object")
    return data


def check_keys(data: dict, allowed: set, where: str) -> None:
    unknown = sorted(set(data) - allowed)
    if unknown:  # A silently ignored typo ("resolutoin") would still be billed.
        raise api.SpecError(f"{where}: unknown key(s) {', '.join(unknown)}; allowed: {', '.join(sorted(allowed))}")


def _sentence(text, where: str) -> str:
    if not isinstance(text, str) or not text.strip():
        raise api.SpecError(f"{where} must be non-empty text")
    text = text.strip()
    return text if text.endswith((".", "!", "?", '."', '!"', '?"')) else text + "."


def build_prompt(spec: dict) -> tuple:
    """Return (prompt, duration) using the README's timed-shot formula."""
    shots = spec.get("shots")
    if not isinstance(shots, list) or not shots:
        raise api.SpecError("'shots' must be a non-empty list")
    parts, clock = [], 0
    if "rule" in spec:
        parts.append("Visual rule: " + _sentence(spec["rule"], "'rule'"))
    for number, shot in enumerate(shots, 1):
        where = f"shot {number}"
        if not isinstance(shot, dict):
            raise api.SpecError(f"{where} must be an object")
        check_keys(shot, _SHOT, where)
        seconds = shot.get("seconds")
        if not isinstance(seconds, int) or isinstance(seconds, bool) or seconds < 1:
            raise api.SpecError(f"{where}: 'seconds' must be a whole number of 1 or more")
        framing = shot.get("framing", "")
        if framing is None:
            framing = ""
        if not isinstance(framing, str):
            raise api.SpecError(f"{where}: 'framing' must be text")
        framing = framing.strip()
        label = f"Shot {number} ({clock}-{clock + seconds}s)" + (f" {framing}" if framing else "")
        parts.append(f"{label}: " + _sentence(shot.get("action"), f"{where}: 'action'"))
        clock += seconds
    if "sound" in spec:
        parts.append("Sound: " + _sentence(spec["sound"], "'sound'"))
    return " ".join(parts), clock


def compile_shotlist(spec: dict, catalog: dict) -> dict:
    """Return the validated request body for POST /v1/video/generate."""
    check_keys(spec, _TOP, "shot list")
    prompt, duration = build_prompt(spec)
    model = api.FRAMES_MODEL if "image_url" in spec else api.TEXT_MODEL
    if "end_image_url" in spec and model != api.FRAMES_MODEL:
        raise api.SpecError("'end_image_url' needs an 'image_url' to start from")
    values = {"prompt": prompt, "duration": duration, "resolution": spec.get("resolution", "720P")}
    for name in ("image_url", "end_image_url", "aspect_ratio"):
        if name in spec:
            values[name] = spec[name]
    api.validate(catalog, model, values)
    return {"model": model, "input": values}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("file", help="shot list JSON file")
    parser.add_argument("--live", action="store_true", help="use today's limits and prices instead of the snapshot")
    args = parser.parse_args(argv)
    try:
        catalog = api.fetch_live() if args.live else api.load_snapshot()
        spec = read_json(args.file)
        body = compile_shotlist(spec, catalog)
        cost = api.credits(catalog, body["model"], body["input"])
    except api.SpecError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    for key, advice in (("rule", "keeps the look consistent across shots"), ("sound", "ties audio to the shots")):
        if key not in spec:
            print(f"note: no '{key}'; adding one {advice}", file=sys.stderr)
    values = body["input"]
    print(
        f"{body['model']} · {values['duration']}s · {values['resolution']} · "
        f"{len(values['prompt'])} characters · {cost} credits ({api.usd(cost)})",
        file=sys.stderr,
    )
    # ASCII escapes, so a redirected body.json is valid JSON whatever the console's code page.
    print(json.dumps(body, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
