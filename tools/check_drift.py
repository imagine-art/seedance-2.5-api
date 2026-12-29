#!/usr/bin/env python3
"""Catch the README, the examples and the committed snapshot falling behind the API.

    python tools/check_drift.py            # offline: README and examples against the snapshot
    python tools/check_drift.py --live     # also the snapshot against today's catalog (no key, free)
    python tools/check_drift.py --update   # rewrite the snapshot from today's catalog

Exit status: 0 in step, 1 drift found, 2 the check could not run.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import seedance_api as api

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ("examples/curl.sh", "examples/python.py", "examples/node.mjs")


def _rate(catalog: dict, resolution: str) -> float:
    return api.credits(catalog, api.FRAMES_MODEL, {"duration": 1, "resolution": resolution})


def check_prices(readme: str, catalog: dict) -> list:
    r480, r720, r1080 = (_rate(catalog, r) for r in ("480P", "720P", "1080P"))
    money = api.usd
    claims = [  # (what it is, pattern, the values its groups should hold)
        ("credit rates",
         r"(\d+) credits per second at 480p \((\$[\d.]+)/s\), (\d+) at 720p \((\$[\d.]+)/s\) and (\d+) at 1080p \((\$[\d.]+)/s\)",
         (r480, money(r480), r720, money(r720), r1080, money(r1080))),
        ("TL;DR price",
         r"costs (\$[\d.]+) per second at 720p \((\$[\d.]+) for a 5 s clip\), from (\$[\d.]+) per second",
         (money(r720), money(5 * r720), money(r480))),
        ("5 s row of the price table", r"\| 5 s, 720p \| \*\*(\$[\d.]+)\*\*", (money(5 * r720),)),
        ("10 s row of the price table", r"\| 10 s, 1080p \| \*\*(\$[\d.]+)\*\*", (money(10 * r1080),)),
        ("model comparison row", r"\(this page\) \| (\$[\d.]+) \(720p\)", (money(5 * r720),)),
    ]
    for name, (model, resolution) in api.COMPARED.items():
        cost = api.credits(catalog, model, {"duration": 5, "resolution": resolution})
        claims.append((f"{name} comparison price",
                       rf"^\| {name} \|.*\| (\$[\d.]+) \({resolution.lower()}\) \|", (money(cost),)))
    problems = []
    for label, pattern, expected in claims:
        found = list(re.finditer(pattern, readme, re.MULTILINE))
        if not found:  # A reworded sentence must not quietly stop being checked.
            problems.append(f"README: could not find the {label}; update the pattern in tools/check_drift.py")
        for match in found:
            for got, want in zip(match.groups(), expected):
                if got != str(want):
                    problems.append(f"README {label}: says {got}, API says {want}")
    return problems


def check_parameters(readme: str, catalog: dict) -> list:
    section = re.search(r"^## Seedance 2\.5 parameters$(.*?)(?=^## |\Z)", readme, re.M | re.S)
    if not section:
        return ["README: no 'Seedance 2.5 parameters' section"]
    rows = {m[1]: m[2] for m in re.finditer(r"^\| `(\w+)` \|(.*)$", section[1], re.M)}
    fields = catalog["models"][api.FRAMES_MODEL]
    problems = [f"README parameters: {name} is accepted by the API but not listed" for name in fields if name not in rows]
    problems += [f"README parameters: {name} is listed but the API does not accept it" for name in rows if name not in fields]
    for name in fields.keys() & rows.keys():
        rule, cells = fields[name], [c.strip() for c in rows[name].split("|")]
        required = "yes" if rule.get("required") else "no"
        if len(cells) < 3 or cells[1] != required:
            problems.append(f"README parameters: {name} should be marked required = {required}")
            continue
        allowed = cells[2].replace(",", "")
        limits = [str(rule[k]) for k in ("min", "max", "min_length", "max_length") if k in rule]
        for value in limits + rule.get("values", []):
            if not re.search(rf"(?<!\w){re.escape(value)}(?!\w)", allowed):
                problems.append(f"README parameters: {name} range does not mention {value}")
    return problems


def check_examples(root: Path, readme: str, catalog: dict) -> list:
    problems, prompts = [], {}
    for name in EXAMPLES:
        source = (root / name).read_text(encoding="utf-8")
        for model in re.findall(r"seedance-[\d.]+(?:-[a-z]+)*", source):
            if model not in catalog["models"]:
                problems.append(f"{name}: uses model {model}, which is not in the snapshot")
        sent = {}
        duration = re.search(r'\bduration"?: (\d+)', source)
        resolution = re.search(r'\bresolution"?: "(\w+)"', source)
        prompt = re.search(r'VIDEO_PROMPT ?= ?"(.*?)";?\n', source)
        if not (duration and resolution and prompt):
            problems.append(f"{name}: could not find the duration, resolution or VIDEO_PROMPT")
            continue
        sent = {"image_url": "https://example.com/a.jpg", "prompt": prompt[1],
                "duration": int(duration[1]), "resolution": resolution[1]}
        prompts[name] = prompt[1]
        try:
            api.validate(catalog, api.FRAMES_MODEL, sent)
        except api.SpecError as error:
            problems.append(f"{name}: {error}")
    if len(set(prompts.values())) > 1:
        problems.append("the examples no longer send the same VIDEO_PROMPT")
    elif prompts and next(iter(prompts.values())) not in readme:
        problems.append("the README's prompt differs from the one the examples send")
    return problems


def compare(snapshot: dict, live: dict, path: str = "") -> list:
    if isinstance(snapshot, dict) and isinstance(live, dict):
        return [line for key in sorted(snapshot.keys() | live.keys())
                for line in compare(snapshot.get(key), live.get(key), f"{path}.{key}" if path else key)]
    return [] if snapshot == live else [f"API changed at {path}: was {json.dumps(snapshot)}, now {json.dumps(live)}"]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true", help="also compare against today's catalog")
    mode.add_argument("--update", action="store_true", help="refresh the snapshot, then check the README against it")
    args = parser.parse_args(argv)
    try:
        if args.update:
            api.SNAPSHOT_PATH.write_text(json.dumps(api.fetch_live(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
        snapshot = api.load_snapshot()
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        problems = compare(snapshot, api.fetch_live()) if args.live else []
        problems += check_prices(readme, snapshot) + check_parameters(readme, snapshot)
        problems += check_examples(ROOT, readme, snapshot)
    except (api.SpecError, OSError, ValueError, KeyError) as error:
        print(f"could not check: {error}", file=sys.stderr)
        return 2
    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s) found" if problems else "in step")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
