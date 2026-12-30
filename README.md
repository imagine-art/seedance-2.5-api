<sub>Last updated 2026-12-30</sub>

# Seedance 2.5 API (Seedance-2.5 API, ByteDance Seedance 2.5)

**TL;DR:** Seedance 2.5 is ByteDance's video model for multi-shot scenes. Through the ImagineArt API it turns one start image and a shot list into a 4 to 30 second clip at 480p, 720p or 1080p, with sound. It costs $0.198 per second at 720p ($0.99 for a 5 s clip), from $0.09 per second at 480p.

[![GitHub stars](https://img.shields.io/github/stars/imagine-art/seedance-2.5-api?style=flat&label=stars)](https://github.com/imagine-art/seedance-2.5-api) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](./LICENSE) [![Powered by ImagineArt](https://img.shields.io/badge/Powered_by-ImagineArt-111111)](https://platform.imagine.art/models/bytedance/seedance-2.5?utm_source=github&utm_medium=repo&utm_campaign=seedance-2.5-api&utm_content=badge)

<p align="center"><img src="./assets/hero.gif" width="800" alt="Seedance 2.5 API example clip: the same man talking to camera through seven scene changes"></p>

<p align="center"><a href="./assets/clips/talking.mp4">▶ Watch with sound</a> · <a href="https://platform.imagine.art/models/bytedance/seedance-2.5?utm_source=github&utm_medium=repo&utm_campaign=seedance-2.5-api&utm_content=hero">Try Seedance 2.5 on ImagineArt</a></p>

If this page saved you time, a ⭐ helps other developers find it.

## Seedance 2.5 API price

Image-to-video, US dollars. ImagineArt prices are from its public `/v1/cost` list, checked 2026-12-30; the other providers were checked 2026-12-12 on their own model pages.

| Clip | ImagineArt | fal | Replicate | Higgsfield | muapi |
|---|---|---|---|---|---|
| 5 s, 720p | **$0.99** | $2.37 | $1.16 | $1.32 | $1.70 |
| 10 s, 1080p | **$4.86** | $11.64 | – | $6.52 | $8.50 |

Looking for the cheapest Seedance 2.5 API? At these list prices ImagineArt costs less than fal, Replicate, Higgsfield and muapi for every clip in the table. ImagineArt charges 30 credits per second at 480p ($0.09/s), 66 at 720p ($0.198/s) and 162 at 1080p ($0.486/s). Replicate does not offer 1080p; its 720p price is for requests without a video input. "–" means not listed. [Live Seedance 2.5 price](https://platform.imagine.art/models/bytedance/seedance-2.5?utm_source=github&utm_medium=repo&utm_campaign=seedance-2.5-api&utm_content=price).

## Same prompt, 4 models

The same start frame and the same prompt, 5 seconds on each of four video models. Sound is on in every clip.

<p align="center"><img src="./assets/compare.gif" width="800" alt="One tea-pouring prompt and start frame run on Magi 2, Kling 4, Seedance 2.5 and MiniMax H3"></p>
<p align="center"><a href="./assets/clips/compare-grid.mp4">▶ Watch all 4 with sound</a> (each model's sound plays in turn)</p>

| Model | Repo | 5 s clip on ImagineArt | Watch |
|---|---|---|---|
| Magi 2 | [imagine-art/magi-2-api](https://github.com/imagine-art/magi-2-api) | being confirmed | [clip with sound](https://github.com/imagine-art/magi-2-api/blob/main/assets/clips/compare.mp4) |
| Kling 4 | [imagine-art/kling-4-api](https://github.com/imagine-art/kling-4-api) | $0.48 (720p) | [clip with sound](https://github.com/imagine-art/kling-4-api/blob/main/assets/clips/compare.mp4) |
| Seedance 2.5 | [imagine-art/seedance-2.5-api](https://github.com/imagine-art/seedance-2.5-api) (this page) | $0.99 (720p) | [clip with sound](https://github.com/imagine-art/seedance-2.5-api/blob/main/assets/clips/compare.mp4) |
| MiniMax H3 | [imagine-art/minimax-h3-api](https://github.com/imagine-art/minimax-h3-api) | $0.18 (768p) | [clip with sound](https://github.com/imagine-art/minimax-h3-api/blob/main/assets/clips/compare.mp4) |

```text
He pours the tea slowly, steam rising through the sunlight, he sets the kettle down, looks out the window and gives a small smile. Locked-off camera. Sound: kettle pour, cup clink, birds outside, quiet room.
```

<details><summary>Start frame prompt (seedream-v5.5, 16:9)</summary>

```text
Real 35mm film still, eye-level medium shot, 40mm lens. An old man in his late 70s with white stubble, thinning white hair and a lined face, wearing a grey wool cardigan over a plain collared shirt, sits at a small worn wooden kitchen table by a window in the early morning. He holds an old steel kettle with a clearly visible dent in its side, the spout just above an empty clear glass cup on the table, about to pour; nothing is pouring yet, the glass is completely empty and dry. A thin wisp of steam rises from the kettle spout. Very low, warm golden sunrise light comes through the window at a shallow angle, long warm shadows across the table, the steam glowing in the light, a small potted plant on the sill, a simple plain kitchen behind him slightly out of focus. Kodak Portra 400 grain, muted true-to-life colour, real skin texture with pores, age spots and fine wrinkles, real wool texture, real scratches on the steel. Correct hands with five fingers each. No text, no labels, no logos, no watermarks, no CGI sheen, no HDR.
```
</details>

## Contents

- [Seedance 2.5 examples](#seedance-25-examples)
- [Quickstart (60 seconds)](#quickstart-60-seconds)
- [Plan a video before you pay](#plan-a-seedance-25-video-before-you-pay-for-it)
- [Seedance 2.5 parameters](#seedance-25-parameters)
- [Seedance 2.5 prompt tips](#seedance-25-prompt-tips)
- [FAQ](#faq)
- [Related projects](#related-projects)

## Seedance 2.5 examples

Real Seedance 2.5 clips with the exact prompts that made them. Click a clip to watch with sound, copy the prompt, or run it on ImagineArt.

### Talking, 7 scene changes · 7 × 4 s

<a href="./assets/clips/talking.mp4"><img src="./assets/hero.gif" width="640" alt="Seedance 2.5 talking example clip, silent preview"></a>

Seven clips of the same man, one line per scene, cut to about 2 s each. Every clip used this video prompt with its line swapped in (`seedance-2.5-frames`, 4 s, 720p):

```text
He looks into the lens and says: "Okay. So this is me." Warm, low male voice, light American accent, relaxed and a little amused, like talking to a friend. Natural lip-sync, real breathing, tiny head movements, eyes stay on the lens, one small smile at the end. Locked-off camera. Sound: his voice and quiet room tone only, no music, no subtitles, no text.
```

Lines in order: "Okay. So this is me." · "Now it's evening." · "Now you're looking down at me." · "Now I'm somewhere else entirely." · "Now I'm on a roof." · "Now it's raining. Great." · "And yeah... I got a hat."

<details><summary>Start frame prompt (seedream-v5.5, 16:9)</summary>

```text
Real 35mm film still, eye-level medium-wide shot, 40mm lens. A man in his late 20s with dark curly hair, a short neat beard and tortoiseshell glasses, wearing an olive cable-knit sweater and dark trousers, sits forward on a worn tan leather sofa, elbows on knees, hands loosely clasped, looking slightly off camera with a calm expression. Warm 1970s-style living room: a big window behind him onto green trees, potted plants, a wooden record shelf full of records, a woven rug, a teak side table. Soft natural daylight from the window, gentle falloff, true shadows. Kodak Portra 400 grain, muted true-to-life colour, real skin texture with pores and slight redness, real knit texture, natural fabric creases on the leather. Correct hands with five fingers each. No text, no logos, no record cover art legible, no watermarks, no CGI sheen, no HDR.
```
</details>

<details><summary>Scene edit prompts (nano-banana-pro, start frame as the reference)</summary>

2. Evening:

```text
Keep this photo exactly: same man, same face, glasses, beard, hair, sweater, trousers, same pose with hands clasped, same sofa, same room and same framing. Change only the lighting: it is now dusk, cool deep blue light comes through the window behind him, and a warm tungsten table lamp is switched on beside the sofa casting warm light on one side of his face and the leather. Real 35mm film grain, real skin texture. No text, no logos.
```

3. Overhead:

```text
Same man as this photo, identical face proportions: same face width, same jaw, same nose, same eyes, glasses, short beard and curly hair; same olive cable-knit sweater, dark trousers; same pose sitting forward on the same tan leather sofa with elbows on knees and hands clasped. New camera position only: a high overhead shot from about two metres above and slightly in front of him, camera pointing steeply down at about 70 degrees, so we see the top of his curly head, his shoulders, his clasped hands, his knees, the seat cushions of the sofa and the patterned rug and wooden floor around it; he looks up toward the camera so his face is visible with natural foreshortening, not stretched. Natural window daylight, real 35mm film grain, real skin and knit texture. No text, no logos.
```

4. White loft:

```text
Keep the same man exactly: same face, glasses, beard, curly hair, olive cable-knit sweater, dark trousers, same pose sitting forward with hands clasped, same framing and camera height. Change only the location: he now sits on a black leather sofa in a bright white minimal loft with large industrial windows, white walls, pale concrete floor and a metal clothing rack with a few plain garments behind him. Soft bright daylight, real 35mm film grain, real skin texture. No text, no logos, no brand labels.
```

5. Rooftop:

```text
Keep the man exactly as in this photo: identical face proportions (same face width, same jaw, same nose, same eyes), same glasses, short beard, curly hair, olive cable-knit sweater, dark trousers; same pose sitting forward facing the camera, elbows on knees, hands clasped; same centred framing, same camera height and lens. Replace only the surroundings: he sits on a low wooden bench on a city rooftop at night, a low brick parapet behind him and a city skyline far beyond it, all lights soft out-of-focus bokeh; warm practical light from one side on his face; a light breeze lifts a few curls. Real 35mm film still, Kodak Vision3 500T grain, real skin texture, no HDR. No text, no signs, no logos.
```

6. Rain:

```text
Keep the man exactly as in this photo: identical face, glasses, short beard, curly hair, olive cable-knit sweater, dark trousers; same pose sitting forward facing the camera, elbows on knees, hands clasped; same centred framing and camera height. Replace only the surroundings with a quiet rainy street at night, like a still from a naturalistic indie film: he sits on a wooden bus-stop style bench under a simple dark awning, dry, rain dripping from its edge; behind him a wet cobbled street, soft out-of-focus warm window lights of apartment buildings and one cool white streetlight, reflections in puddles, light mist from the rain. Muted natural colour, no neon, no shop signs. Soft practical light on his face from a window behind camera. Real 35mm film, Kodak Vision3 500T grain, real skin texture, nothing glossy. No text, no lettering, no logos.
```

7. Hat:

```text
Keep this photo exactly: same man, same face, glasses, beard, sweater, trousers, same pose with hands clasped, same sofa, same room, same light and same framing. Change only one thing: he is now wearing a black felt wide-brim hat, sitting naturally on his curly hair, casting a soft shadow across his forehead. Real 35mm film grain, real felt texture. No text, no logos.
```
</details>

[Run this prompt on ImagineArt →](https://platform.imagine.art/models/bytedance/seedance-2.5?utm_source=github&utm_medium=repo&utm_campaign=seedance-2.5-api&utm_content=example-talking)

### Train scene · 10 s

<a href="./assets/clips/train.mp4"><img src="./assets/previews/train.gif" width="640" alt="Seedance 2.5 train scene example clip, silent preview"></a>

Video prompt (`seedance-2.5-frames`, 10 s, 720p):

```text
Visual rule: real 35mm film look, soft overcast daylight in a quiet train carriage, the same young man in the cream cardigan in every shot, plain glass of iced coffee with a straw, no text anywhere. Shot 1 (0-4s) medium wide: he types on the laptop, glances out the window at the countryside sliding past, picks up the glass and takes a slow sip through the straw. Shot 2 (4-7s) close-up: still sipping, he reads the screen and his eyebrows lift slightly. Shot 3 (7-10s) medium: he lowers the glass, smiles to himself, sets it down and keeps typing. Real hands, five fingers, the straw stays in the glass. Sound: steady train rumble, keyboard clicks, ice clinking in the glass, no music, no dialogue.
```

<details><summary>Start frame prompt (seedream-v5.5, 16:9)</summary>

```text
Real 35mm film still, medium-wide shot across a table in a quiet train carriage. A young man in his mid 20s with short dark wavy hair and light stubble, wearing an oversized cream knit cardigan over a plain white t-shirt, sits in a window seat with a laptop open in front of him, typing, a plain clear glass of iced coffee with ice cubes and a plain straw beside the laptop, no label, no text on anything. Through the large window behind him grey-green countryside slides past, softly motion blurred. Soft overcast daylight from the window, gentle natural shadows. Kodak Portra 400 grain, muted true-to-life colour, real skin texture with pores, real knit texture, worn seat fabric. Correct hands with five fingers each. No logos on the laptop, no readable screen text, no signs, no watermarks, no CGI sheen, no HDR.
```
</details>

[Run this prompt on ImagineArt →](https://platform.imagine.art/models/bytedance/seedance-2.5?utm_source=github&utm_medium=repo&utm_campaign=seedance-2.5-api&utm_content=example-train)

## Quickstart (60 seconds)

Get an API key at [platform.imagine.art](https://platform.imagine.art/?utm_source=github&utm_medium=repo&utm_campaign=seedance-2.5-api&utm_content=quickstart), then:

```bash
export IMAGINE_API_KEY=your_key
```

`seedance-2.5-frames` is image-to-video: make a start frame (any image model; here `imagineart-2.0`), then animate it.

### curl

```bash
curl -s https://api.imagine.art/v1/video/generate \
  -H "Authorization: Bearer $IMAGINE_API_KEY" -H "Content-Type: application/json" \
  -d '{"model": "seedance-2.5-frames", "input": {"image_url": "https://…/start.jpg", "prompt": "the rider leans into the turn as the sun breaks through", "duration": 9, "resolution": "720P"}}'
# -> {"status":"success","data":{"id":"…"}}. Poll GET /v1/generations/<id>/status until data.status is "completed"; the clip is data.videos[0].url
```

Full loop with the start frame and polling: [`examples/curl.sh`](./examples/curl.sh).

### Node.js with [@imagineartofficial/sdk](https://github.com/imagine-art/imagine-js)

```js
import { Imagine } from "@imagineartofficial/sdk"; // npm i @imagineartofficial/sdk

const imagine = new Imagine(); // reads IMAGINE_API_KEY

const frame = await imagine.image.generate({
  model: "imagineart-2.0",
  input: { prompt: "a red motorcycle on a wet coastal road at dawn", aspect_ratio: "16:9" },
});

const clip = await imagine.video.generate({
  model: "seedance-2.5-frames",
  input: { image_url: frame.images?.[0]?.url, prompt: "the rider leans into the turn as the sun breaks through", duration: 9, resolution: "720P" },
});

console.log(clip.videos?.[0]?.url);
```

### Seedance 2.5 API in Python

[`examples/python.py`](./examples/python.py) uses `requests` only: `pip install requests && python examples/python.py`.

### CLI and Claude Code (sign-in, no API key)

```bash
npx imagineart video "the rider leans into the turn as the sun breaks through" --model seedance-2.5 --image ./start.jpg --duration 9

claude mcp add --transport http --scope user ImagineArt https://mcp.imagine.art   # then ask Claude for a Seedance 2.5 video
```

## Plan a Seedance 2.5 video before you pay for it

The scripts in [`tools/`](./tools) use the Python standard library only. Planning needs no API key and spends no credits.

### Shot list to request

Write the shots and their lengths; the timestamps, total duration and prompt are built for you, checked against the model's limits and priced.

```bash
python tools/shotlist.py examples/shotlists/train.json > body.json
# seedance-2.5-frames · 10s · 720P · 700 characters · 660 credits ($1.98)

curl -s https://api.imagine.art/v1/video/generate \
  -H "Authorization: Bearer $IMAGINE_API_KEY" -H "Content-Type: application/json" -d @body.json
```

A shot list is JSON: `shots` (each with `seconds`, `action` and optionally `framing`), plus optional `rule`, `sound`, `resolution` (default `"720P"`), `image_url`, `end_image_url` and `aspect_ratio`. Without `image_url` the request goes to `seedance-2.5` (text-to-video). Unknown keys are errors, so a typo cannot quietly change what you are billed for. See [the example](./examples/shotlists/train.json); its image URL is a placeholder, so replace it before sending. Add `--live` to check against today's limits and prices instead of [the saved copy](./tools/api_snapshot.json).

### Videos longer than 30 seconds

[`tools/sequence.py`](./tools/sequence.py) chains several generations through keyframes: segment N starts on keyframe N and ends on keyframe N+1 (`end_image_url`), so neighbouring clips meet on the same picture. Motion and sound can still change at a join.

```bash
python tools/sequence.py plan examples/sequences/day.json                                       # free
python tools/sequence.py keyframes examples/sequences/day.json --out out/day --max-credits 100  # spends credits
# look at out/day/keyframe-*, then:
python tools/sequence.py render out/day/sequence.json --out out/day --max-credits 2640          # spends credits
```

A sequence file lists `keyframes` (each a public image URL, `{"file": "photo.jpg"}` to upload a PNG, JPEG or WebP kept in the sequence file's folder or below it, or `{"prompt": …}` to have it made, with `"like": 1` to edit keyframe 1 and keep the same person and place; leave out the last one for an open ending) and `segments`, each with its own `shots`; `rule`, `sound` and `resolution` are shared. Generated keyframe links expire after 166 hours, or after one hour if your organization writes to its own private bucket; run `keyframes` again with the same `--out` for new ones, at no cost. `keyframes` and `render` need `IMAGINE_API_KEY`; joining the clips needs `ffmpeg`. See the [example](./examples/sequences/day.json).

- `plan my.json --out out/story` also shows what is still to pay after a partial run or an edit, without a key and without submitting anything.
- Add `--resolution 480P` to `plan` or `render` for a draft at under half the 720p price. A draft is a separate generation, so the final will not match it frame for frame.
- Every segment is validated and priced with live data before the first one is submitted, and nothing above `--max-credits` is sent.
- `out/story/state.json` records each submission. Running the command again resumes, and editing one segment regenerates only that segment.
- If a submission gets no answer, the job may exist and be billed. The next run reads your generation history and lists the jobs that could be it. Run again with `--adopt ID` to resume one of them, or with `--retry-unknown` if none is yours. It resumes by itself only when the history shows inputs matching exactly one job, which the documented list does not.
- Clips are downloaded as they finish. `python tools/sequence.py stitch --out out/story` joins them again, offline.

### Keeping this page accurate

`python tools/check_drift.py` compares the prices, the parameter table and the examples with the saved catalog; add `--live` to compare the catalog with today's API. After an API change, `--update` refreshes the saved copy and lists what the README now gets wrong. CI runs the offline check on pull requests and the live one weekly. Run the tests with `python -m unittest discover -s tests`.

## Seedance 2.5 parameters

`POST https://api.imagine.art/v1/video/generate` with `{"model": "seedance-2.5-frames", "input": {…}}`. Mode: image-to-video.

| Input | Type | Required | Range | Example |
|---|---|---|---|---|
| `image_url` | string (URL) | yes | public image URL, up to 2,048 characters | `"https://…/start.jpg"` |
| `prompt` | string | yes | 1 to 2,000 characters | `"Shot 1 (0-3s): …"` |
| `duration` | integer | no | 4 to 30 seconds | `9` |
| `resolution` | string | no | "480P", "720P" or "1080P" | `"720P"` |
| `end_image_url` | string (URL) | no | public image URL for the last frame, up to 2,048 characters | `"https://…/end.jpg"` |
| `aspect_ratio` | string | no | "adaptive" only | `"adaptive"` |

Output is MP4 with an AAC stereo track. The frame follows the start image's aspect ratio. Live list: `GET https://api.imagine.art/v1/models/seedance-2.5-frames`.

## Seedance 2.5 prompt tips

Formula: Start image: subject + place + light. Video prompt: action + camera move + `Sound:` what you hear.

- Set a visual rule first, then number the shots with times (`Shot 1 (0-3s): …`).
- Add a sound rule and tie sounds to cuts (`one soft piano note at the cut to the wide shot`).
- Quote spoken lines exactly and say who says them, as in the talking example.
- `duration` is a number here, not a string.

Made a good Seedance 2.5 clip? [Share the prompt](https://github.com/imagine-art/seedance-2.5-api/issues/new?template=share-a-prompt.yml) and it may be added to the examples with credit.

## FAQ

**What is the Seedance 2.5 API price?** 30 credits per second at 480p ($0.09/s), 66 at 720p ($0.198/s) and 162 at 1080p ($0.486/s). 1 credit is $0.003. Comparison with other providers: [price table](#seedance-25-api-price).

**Is there a free tier?** Plans and any free credits are listed on [platform.imagine.art](https://platform.imagine.art/?utm_source=github&utm_medium=repo&utm_campaign=seedance-2.5-api&utm_content=faq-free).

**How do I call the Seedance 2.5 API from Python?** POST JSON to `/v1/video/generate` and poll `/v1/generations/<id>/status`. [`examples/python.py`](./examples/python.py) does it in about 40 lines with `requests`.

**How long can a Seedance 2.5 clip be?** 30 seconds (`duration` 4 to 30).

**Does it generate audio?** Yes. Every example clip came back with an AAC stereo track. Describe the sound in the prompt; there is no input to turn audio off.

**Can I use the videos commercially?** See ImagineArt's terms on [platform.imagine.art](https://platform.imagine.art/?utm_source=github&utm_medium=repo&utm_campaign=seedance-2.5-api&utm_content=faq-terms).

**Seedance 2.5 vs Kling 4: which should I use?** Seedance 2.5: 4 to 30 s, 480p to 1080p, multi-shot prompts. Kling 4: 3 to 30 s, 720p or 1080p. Both made the same tea clip [above](#same-prompt-4-models); see [Kling 4 API](https://github.com/imagine-art/kling-4-api) for its examples.

**Is text-to-video available?** Yes: send a `prompt` and no `image_url` to `seedance-2.5`. To animate an image, use `seedance-2.5-frames`, as in the quickstart.

## Related projects

- [Magi 2 API](https://github.com/imagine-art/magi-2-api): long single takes with sound, 4 to 30 s.
- [Kling 4 API](https://github.com/imagine-art/kling-4-api): up to 30 s of motion with sound, 720p or 1080p.
- [MiniMax H3 API](https://github.com/imagine-art/minimax-h3-api): video with stereo sound from one image.
- [ImagineArt JavaScript SDK](https://github.com/imagine-art/imagine-js): `@imagineartofficial/sdk`, typed client with polling and retries.
- [ImagineArt CLI](https://github.com/imagine-art/cli): generate from your terminal and connect the ImagineArt MCP server with `npx imagineart`.
- [ImagineArt Skills](https://github.com/imagine-art/skills): skills for Claude Code, Codex and Cursor that make images, video, music and voice.

If this page saved you time, a ⭐ helps other developers find it. Code is [MIT](./LICENSE); the example clips and frames were made with ImagineArt.
