"""Seedance 2.5 through the ImagineArt API: start frame (imagineart-2.0), then image-to-video (seedance-2.5-frames).

pip install requests, set IMAGINE_API_KEY, then: python examples/python.py
"""
import os
import sys
import time

import requests

API = "https://api.imagine.art/v1"
KEY = os.environ.get("IMAGINE_API_KEY") or sys.exit("Set IMAGINE_API_KEY (see .env.example)")
HEADERS = {"Authorization": f"Bearer {KEY}"}

FRAME_PROMPT = "Real 35mm film still, medium-wide shot across a table in a quiet train carriage. A young man in his mid 20s with short dark wavy hair and light stubble, wearing an oversized cream knit cardigan over a plain white t-shirt, sits in a window seat with a laptop open in front of him, typing, a plain clear glass of iced coffee with ice cubes and a plain straw beside the laptop, no label, no text on anything. Through the large window behind him grey-green countryside slides past, softly motion blurred. Soft overcast daylight from the window, gentle natural shadows. Kodak Portra 400 grain, muted true-to-life colour, real skin texture with pores, real knit texture, worn seat fabric. Correct hands with five fingers each. No logos on the laptop, no readable screen text, no signs, no watermarks, no CGI sheen, no HDR."
VIDEO_PROMPT = "Visual rule: real 35mm film look, soft overcast daylight in a quiet train carriage, the same young man in the cream cardigan in every shot, plain glass of iced coffee with a straw, no text anywhere. Shot 1 (0-4s) medium wide: he types on the laptop, glances out the window at the countryside sliding past, picks up the glass and takes a slow sip through the straw. Shot 2 (4-7s) close-up: still sipping, he reads the screen and his eyebrows lift slightly. Shot 3 (7-10s) medium: he lowers the glass, smiles to himself, sets it down and keeps typing. Real hands, five fingers, the straw stays in the glass. Sound: steady train rumble, keyboard clicks, ice clinking in the glass, no music, no dialogue."


def generate(kind, body):
    r = requests.post(f"{API}/{kind}/generate", json=body, headers=HEADERS, timeout=60)
    r.raise_for_status()
    gen_id = r.json()["data"]["id"]
    while True:
        s = requests.get(f"{API}/generations/{gen_id}/status", headers=HEADERS, timeout=60)
        s.raise_for_status()
        data = s.json()["data"]
        if data["status"] == "completed":
            return data
        if data["status"] == "failed":
            sys.exit(f"generation {gen_id} failed")
        time.sleep(5)


frame = generate("image", {"model": "imagineart-2.0", "input": {"prompt": FRAME_PROMPT, "aspect_ratio": "16:9"}})
frame_url = frame["images"][0]["url"]
print("start frame:", frame_url)

clip = generate("video", {"model": "seedance-2.5-frames", "input": {"image_url": frame_url, "prompt": VIDEO_PROMPT, "duration": 10, "resolution": "720P"}})
print("video:", clip["videos"][0]["url"])
