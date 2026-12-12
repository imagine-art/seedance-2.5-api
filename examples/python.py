"""Seedance 2.5 through the ImagineArt API: start frame (imagineart-2.0), then image-to-video (seedance-2.5).

pip install requests, set IMAGINE_API_KEY, then: python examples/python.py
"""
import os
import sys
import time

import requests

API = "https://api.imagine.art/v1"
KEY = os.environ.get("IMAGINE_API_KEY") or sys.exit("Set IMAGINE_API_KEY (see .env.example)")
HEADERS = {"Authorization": f"Bearer {KEY}"}

FRAME_PROMPT = "Cinematic anamorphic shot, warm amber and neon light, 35mm film grain: a young woman in a yellow raincoat running across a rain-soaked city crosswalk at night, umbrellas parting around her"
VIDEO_PROMPT = "Visual rule: cinematic, anamorphic, warm amber and neon light, 35mm film grain. Shot 1 (0-3s): a young woman in a yellow raincoat runs across a rain-soaked city crosswalk at night, umbrellas parting around her. Shot 2 (3-6s): close-up as she stops and looks up, neon reflections and rain in her eyes. Shot 3 (6-9s): top-down wide shot as hundreds of umbrellas fill the crossing. Sound rule: heavy rain, distant traffic, one soft piano note at the cut to the wide shot."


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

clip = generate("video", {"model": "seedance-2.5", "input": {"image_url": frame_url, "prompt": VIDEO_PROMPT, "duration": 9, "resolution": "720P"}})
print("video:", clip["videos"][0]["url"])
