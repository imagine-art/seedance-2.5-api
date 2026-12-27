"""Seedance 2.5 through the ImagineArt API: start frame (imagineart-2.0), then image-to-video (seedance-2.5-frames).

pip install requests, set IMAGINE_API_KEY, then: python examples/python.py
"""
import argparse
import math
import os
import re
import sys
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import requests

API = "https://api.imagine.art/v1"
DEFAULT_TIMEOUT = 900  # Each image or video generation gets its own 15-minute budget.
POLL_INTERVAL = 5
MAX_RETRIES = 3
MAX_TIMEOUT = 86400

FRAME_PROMPT = "Real 35mm film still, medium-wide shot across a table in a quiet train carriage. A young man in his mid 20s with short dark wavy hair and light stubble, wearing an oversized cream knit cardigan over a plain white t-shirt, sits in a window seat with a laptop open in front of him, typing, a plain clear glass of iced coffee with ice cubes and a plain straw beside the laptop, no label, no text on anything. Through the large window behind him grey-green countryside slides past, softly motion blurred. Soft overcast daylight from the window, gentle natural shadows. Kodak Portra 400 grain, muted true-to-life colour, real skin texture with pores, real knit texture, worn seat fabric. Correct hands with five fingers each. No logos on the laptop, no readable screen text, no signs, no watermarks, no CGI sheen, no HDR."
VIDEO_PROMPT = "Visual rule: real 35mm film look, soft overcast daylight in a quiet train carriage, the same young man in the cream cardigan in every shot, plain glass of iced coffee with a straw, no text anywhere. Shot 1 (0-4s) medium wide: he types on the laptop, glances out the window at the countryside sliding past, picks up the glass and takes a slow sip through the straw. Shot 2 (4-7s) close-up: still sipping, he reads the screen and his eyebrows lift slightly. Shot 3 (7-10s) medium: he lowers the glass, smiles to himself, sets it down and keeps typing. Real hands, five fingers, the straw stays in the glass. Sound: steady train rumble, keyboard clicks, ice clinking in the glass, no music, no dialogue."


def positive_seconds(value):
    try:
        seconds = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("timeout must be a positive finite number") from exc
    if not math.isfinite(seconds) or not (0 < seconds <= MAX_TIMEOUT):
        raise argparse.ArgumentTypeError("timeout must be between 0 and 86400 seconds")
    return seconds


def retry_after(value):
    if not value:
        return None
    try:
        seconds = int(value)
        return seconds if seconds >= 0 else None
    except ValueError:
        try:
            when = parsedate_to_datetime(value)
            if when.tzinfo is None:
                return None
            return max(0, (when - datetime.now(timezone.utc)).total_seconds())
        except (TypeError, ValueError, OverflowError):
            return None


def retry_after_header(headers):
    # Requests uses case-insensitive headers; this also handles simple test doubles.
    return next((value for name, value in headers.items() if name.lower() == "retry-after"), None)


def poll(gen_id, stage, timeout, headers):
    deadline = time.monotonic() + timeout
    last_status = "none"
    failures = 0
    resume = f"Resume: python examples/python.py --resume {stage} {gen_id}"

    def remaining():
        budget = deadline - time.monotonic()
        if budget <= 0:
            raise RuntimeError(f"{stage} generation {gen_id} timed out after {timeout:g}s; last status: {last_status}. {resume}")
        return budget

    while True:
        try:
            response = requests.get(
                f"{API}/generations/{gen_id}/status", headers=headers,
                timeout=min(60, remaining()),
            )
            remaining()  # Requests timeouts are not a total wall-clock deadline.
            response.raise_for_status()
        except (requests.ConnectionError, requests.Timeout, requests.HTTPError) as exc:
            http_response = exc.response if isinstance(exc, requests.HTTPError) else None
            status_code = http_response.status_code if http_response is not None else None
            if isinstance(exc, requests.HTTPError) and status_code not in (429, 500, 502, 503, 504):
                raise RuntimeError(f"{stage} generation {gen_id}: polling HTTP {status_code}. {resume}") from exc
            failures += 1
            if failures > MAX_RETRIES:
                raise RuntimeError(f"{stage} generation {gen_id}: polling failed after {MAX_RETRIES} retries; last status: {last_status}. {resume}") from exc
            header = retry_after_header(http_response.headers) if http_response is not None else None
            delay = retry_after(header)
            if delay is None:
                delay = min(2 ** (failures - 1), 10)
            print(f"{stage} generation {gen_id}: transient polling error; retry {failures}/{MAX_RETRIES}", file=sys.stderr, flush=True)
            time.sleep(min(delay, remaining()))
            continue
        failures = 0
        try:
            data = response.json()["data"]
            last_status = data["status"]
            if not isinstance(last_status, str) or not last_status:
                raise ValueError("status must be a nonempty string")
        except (ValueError, KeyError, TypeError) as exc:
            raise RuntimeError(f"{stage} generation {gen_id}: malformed status response. {resume}") from exc
        if last_status == "completed":
            return data
        if last_status == "failed":
            raise RuntimeError(f"{stage} generation {gen_id} failed. {resume}")
        time.sleep(min(POLL_INTERVAL, remaining()))


def generate(kind, body, timeout, headers):
    # Never retry a POST: a lost response does not prove the job was not created.
    r = requests.post(f"{API}/{kind}/generate", json=body, headers=headers, timeout=60)
    r.raise_for_status()
    gen_id = r.json()["data"]["id"]
    print(f"{kind} generation ID: {gen_id}", file=sys.stderr, flush=True)
    return poll(gen_id, kind, timeout, headers)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Generate a start frame and Seedance video, or resume an existing generation"
    )
    parser.add_argument(
        "--timeout", type=positive_seconds, default=DEFAULT_TIMEOUT,
        help="polling deadline in seconds per generation (default: 900)",
    )
    parser.add_argument(
        "--resume", nargs=2, metavar=("IMAGE|VIDEO", "ID"),
        help="poll an existing image or video; never submit another job",
    )
    args = parser.parse_args(argv)
    if args.resume and (
        args.resume[0] not in ("image", "video")
        or not re.fullmatch(r"[A-Za-z0-9_-]+", args.resume[1])
    ):
        parser.error("--resume requires image or video and an ID containing only letters, digits, '_' or '-'")
    key = os.environ.get("IMAGINE_API_KEY") or parser.error("Set IMAGINE_API_KEY (see .env.example)")
    headers = {"Authorization": f"Bearer {key}"}
    try:
        if args.resume:
            stage, gen_id = args.resume
            result = poll(gen_id, stage, args.timeout, headers)
            asset = "images" if stage == "image" else "videos"
            label = "start frame" if stage == "image" else "video"
            print(f"{label}:", result[asset][0]["url"])
            return 0
        frame = generate(
            "image",
            {"model": "imagineart-2.0", "input": {"prompt": FRAME_PROMPT, "aspect_ratio": "16:9"}},
            args.timeout, headers,
        )
        frame_url = frame["images"][0]["url"]
        print("start frame:", frame_url)
        clip = generate(
            "video",
            {"model": "seedance-2.5-frames", "input": {
                "image_url": frame_url, "prompt": VIDEO_PROMPT, "duration": 10, "resolution": "720P",
            }},
            args.timeout, headers,
        )
        print("video:", clip["videos"][0]["url"])
        return 0
    except KeyboardInterrupt:
        print("Polling interrupted; use the generation ID printed above with --resume to check the existing job.", file=sys.stderr)
        return 130
    except (requests.RequestException, RuntimeError, KeyError, IndexError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
