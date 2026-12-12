<sub>Last updated 2026-12-12</sub>

# Seedance 2.5 API (Seedance-2.5 API, ByteDance Seedance 2.5)

**TL;DR:** Seedance 2.5 is ByteDance's video model for multi-shot scenes. Through the ImagineArt API it turns one start image and a shot list into a 3 to 12 second clip at 480p, 720p or 1080p, with sound. It costs $0.195 per second at 720p ($0.975 for a 5 s clip), from $0.087 per second at 480p.

[![GitHub stars](https://img.shields.io/github/stars/imagine-art/seedance-2.5-api?style=flat&label=stars)](https://github.com/imagine-art/seedance-2.5-api) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](./LICENSE) [![Powered by ImagineArt](https://img.shields.io/badge/Powered_by-ImagineArt-111111)](https://platform.imagine.art/models/bytedance/seedance-2.5?utm_source=github&utm_medium=repo&utm_campaign=seedance-2.5-api&utm_content=badge)

<p align="center"><img src="./assets/hero.gif" width="800" alt="Seedance 2.5 API example clip: Visual rule: cinematic, anamorphic, warm amber and neon light, 35mm film grain"></p>

<p align="center"><a href="./assets/clips/hero.mp4">▶ Watch with sound</a> · <a href="https://platform.imagine.art/models/bytedance/seedance-2.5?utm_source=github&utm_medium=repo&utm_campaign=seedance-2.5-api&utm_content=hero">Try Seedance 2.5 on ImagineArt</a></p>

If this page saved you time, a ⭐ helps other developers find it.

## Seedance 2.5 API price

Checked 2026-12-12 on each provider's own model page, image-to-video, US dollars.

| Clip | ImagineArt | fal | Replicate | Higgsfield | muapi |
|---|---|---|---|---|---|
| 5 s, 720p | **$0.975** | $2.37 | $1.16 | $1.32 | $1.70 |
| 10 s, 1080p | **$4.83** | $11.64 | – | $6.52 | $8.50 |

Looking for the cheapest Seedance 2.5 API? At these list prices ImagineArt costs less than fal, Replicate, Higgsfield and muapi for every clip in the table. ImagineArt charges 29 credits per second at 480p ($0.087/s), 65 at 720p ($0.195/s) and 161 at 1080p ($0.483/s). Replicate does not offer 1080p; its 720p price is for requests without a video input. "–" means not listed. [Live Seedance 2.5 price](https://platform.imagine.art/models/bytedance/seedance-2.5?utm_source=github&utm_medium=repo&utm_campaign=seedance-2.5-api&utm_content=price).

## Same prompt, 4 models

The same start frame and the same prompt, 5 seconds on each of four video models. Sound is on in every clip.

<p align="center"><img src="./assets/compare.gif" width="800" alt="One paper boat prompt and start frame run on Magi 2, Kling 4, Seedance 2.5 and MiniMax H3"></p>

| Model | Repo | 5 s clip on ImagineArt | Watch |
|---|---|---|---|
| Magi 2 | [imagine-art/magi-2-api](https://github.com/imagine-art/magi-2-api) | being confirmed | [clip with sound](https://github.com/imagine-art/magi-2-api/blob/main/assets/clips/compare.mp4) |
| Kling 4 | [imagine-art/kling-4-api](https://github.com/imagine-art/kling-4-api) | $0.465 (720p) | [clip with sound](https://github.com/imagine-art/kling-4-api/blob/main/assets/clips/compare.mp4) |
| Seedance 2.5 | [imagine-art/seedance-2.5-api](https://github.com/imagine-art/seedance-2.5-api) (this page) | $0.975 (720p) | [clip with sound](https://github.com/imagine-art/seedance-2.5-api/blob/main/assets/clips/compare.mp4) |
| MiniMax H3 | [imagine-art/minimax-h3-api](https://github.com/imagine-art/minimax-h3-api) | $0.165 (768p) | [clip with sound](https://github.com/imagine-art/minimax-h3-api/blob/main/assets/clips/compare.mp4) |

```text
A paper boat sails down a rain-flooded city street at night, neon reflections rippling around it, a cat watching from a doorway as it passes. Low camera at water level following the boat. Sound: rain, trickling water, distant thunder.
```

## Contents

- [Seedance 2.5 examples](#seedance-25-examples)
- [Quickstart (60 seconds)](#quickstart-60-seconds)
- [Seedance 2.5 parameters](#seedance-25-parameters)
- [Seedance 2.5 prompt tips](#seedance-25-prompt-tips)
- [FAQ](#faq)
- [Related projects](#related-projects)

## Seedance 2.5 examples

Real Seedance 2.5 clips with the exact prompts that made them. Click a frame to watch with sound, copy the prompt, or run it on ImagineArt.

### Cinematic · 9 s

<a href="./assets/clips/hero.mp4"><img src="./assets/frames/hero.jpg" width="640" alt="Seedance 2.5 hero example start frame"></a>

Video prompt (`seedance-2.5`, 9 s, 720p):

```text
Visual rule: cinematic, anamorphic, warm amber and neon light, 35mm film grain. Shot 1 (0-3s): a young woman in a yellow raincoat runs across a rain-soaked city crosswalk at night, umbrellas parting around her. Shot 2 (3-6s): close-up as she stops and looks up, neon reflections and rain in her eyes. Shot 3 (6-9s): top-down wide shot as hundreds of umbrellas fill the crossing. Sound rule: heavy rain, distant traffic, one soft piano note at the cut to the wide shot.
```

<details><summary>Start frame prompt (imagineart-2.0, 16:9)</summary>

```text
Cinematic anamorphic shot, warm amber and neon light, 35mm film grain: a young woman in a yellow raincoat running across a rain-soaked city crosswalk at night, umbrellas parting around her
```
</details>

[Run this prompt on ImagineArt →](https://platform.imagine.art/models/bytedance/seedance-2.5?utm_source=github&utm_medium=repo&utm_campaign=seedance-2.5-api&utm_content=example-hero)

### Physics · 5 s

<a href="./assets/clips/physics.mp4"><img src="./assets/frames/physics.jpg" width="640" alt="Seedance 2.5 physics example start frame"></a>

Video prompt (`seedance-2.5`, 5 s, 720p):

```text
A glass of red wine tips over on a white marble table because a cat's tail brushes it; the wine races across the surface and pours off the edge in a slow ribbon. Locked macro camera. Sound: the glass knocking over, liquid splashing on the floor.
```

<details><summary>Start frame prompt (imagineart-2.0, 16:9)</summary>

```text
Locked macro shot of a full glass of red wine on a white marble table, a cat's tail just entering the frame and about to brush the glass, soft light, photo
```
</details>

[Run this prompt on ImagineArt →](https://platform.imagine.art/models/bytedance/seedance-2.5?utm_source=github&utm_medium=repo&utm_campaign=seedance-2.5-api&utm_content=example-physics)

### UGC ad · 5 s

<a href="./assets/clips/ugc.mp4"><img src="./assets/frames/ugc.jpg" width="640" alt="Seedance 2.5 ugc example start frame"></a>

Video prompt (`seedance-2.5`, 5 s, 720p):

```text
A woman holds her phone at arm's length in a sunny kitchen and says: "Okay, this blender just fixed my mornings." She drops strawberries in and hits the button. Handheld phone-camera look, natural light. Sound: blender whir, her laugh.
```

<details><summary>Start frame prompt (imagineart-2.0, 16:9)</summary>

```text
Phone-camera selfie view of a smiling woman holding her phone at arm's length in a sunny kitchen, an unbranded blender and a bowl of strawberries on the counter beside her, natural light
```
</details>

[Run this prompt on ImagineArt →](https://platform.imagine.art/models/bytedance/seedance-2.5?utm_source=github&utm_medium=repo&utm_campaign=seedance-2.5-api&utm_content=example-ugc)

### Stop-motion · 5 s

<a href="./assets/clips/style.mp4"><img src="./assets/frames/style.jpg" width="640" alt="Seedance 2.5 style example start frame"></a>

Video prompt (`seedance-2.5`, 5 s, 720p):

```text
Stop-motion clay style. A tiny clay fox builds a snowman inside a snow globe, then looks up as the globe is shaken and snow swirls around it. Sound: soft muffled wind, a tiny squeak.
```

<details><summary>Start frame prompt (imagineart-2.0, 16:9)</summary>

```text
Stop-motion clay style: inside a snow globe, a tiny orange clay fox stands next to a half-built little snowman on a snowy base, soft studio light, handmade texture
```
</details>

[Run this prompt on ImagineArt →](https://platform.imagine.art/models/bytedance/seedance-2.5?utm_source=github&utm_medium=repo&utm_campaign=seedance-2.5-api&utm_content=example-style)

## Quickstart (60 seconds)

Get an API key at [platform.imagine.art](https://platform.imagine.art/?utm_source=github&utm_medium=repo&utm_campaign=seedance-2.5-api&utm_content=quickstart), then:

```bash
export IMAGINE_API_KEY=your_key
```

Seedance 2.5 on the API is image-to-video: make a start frame (any image model; here `imagineart-2.0`), then animate it.

### curl

```bash
curl -s https://api.imagine.art/v1/video/generate \
  -H "Authorization: Bearer $IMAGINE_API_KEY" -H "Content-Type: application/json" \
  -d '{"model": "seedance-2.5", "input": {"image_url": "https://…/start.jpg", "prompt": "the rider leans into the turn as the sun breaks through", "duration": 9, "resolution": "720P"}}'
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
  model: "seedance-2.5",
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

## Seedance 2.5 parameters

`POST https://api.imagine.art/v1/video/generate` with `{"model": "seedance-2.5", "input": {…}}`. Mode: image-to-video.

| Input | Type | Required | Range | Example |
|---|---|---|---|---|
| `image_url` | string (URL) | yes | public image URL, up to 2,048 characters | `"https://…/start.jpg"` |
| `prompt` | string | yes | 1 to 2,000 characters | `"Shot 1 (0-3s): …"` |
| `duration` | integer | no | 3 to 12 seconds | `9` |
| `resolution` | string | no | "480P", "720P" or "1080P" | `"720P"` |

Output is MP4 with an AAC stereo track. The frame follows the start image's aspect ratio. Live list: `GET https://api.imagine.art/v1/models/seedance-2.5`.

## Seedance 2.5 prompt tips

Formula: Start image: subject + place + light. Video prompt: action + camera move + `Sound:` what you hear.

- Set a visual rule first, then number the shots with times (`Shot 1 (0-3s): …`).
- Add a sound rule and tie sounds to cuts (`one soft piano note at the cut to the wide shot`).
- Quote spoken lines exactly and say who says them, as in the UGC example.
- `duration` is a number here, not a string.

Made a good Seedance 2.5 clip? [Share the prompt](https://github.com/imagine-art/seedance-2.5-api/issues/new?template=share-a-prompt.yml) and it may be added to the examples with credit.

## FAQ

**What is the Seedance 2.5 API price?** 29 credits per second at 480p ($0.087/s), 65 at 720p ($0.195/s) and 161 at 1080p ($0.483/s). 1 credit is $0.003. Comparison with other providers: [price table](#seedance-25-api-price).

**Is there a free tier?** Plans and any free credits are listed on [platform.imagine.art](https://platform.imagine.art/?utm_source=github&utm_medium=repo&utm_campaign=seedance-2.5-api&utm_content=faq-free).

**How do I call the Seedance 2.5 API from Python?** POST JSON to `/v1/video/generate` and poll `/v1/generations/<id>/status`. [`examples/python.py`](./examples/python.py) does it in about 40 lines with `requests`.

**How long can a Seedance 2.5 clip be?** 12 seconds through the API (`duration` 3 to 12).

**Does it generate audio?** Yes. Every example clip came back with an AAC stereo track. Describe the sound in the prompt; there is no input to turn audio off.

**Can I use the videos commercially?** See ImagineArt's terms on [platform.imagine.art](https://platform.imagine.art/?utm_source=github&utm_medium=repo&utm_campaign=seedance-2.5-api&utm_content=faq-terms).

**Seedance 2.5 vs Kling 4: which should I use?** Seedance 2.5: 3 to 12 s, 480p to 1080p, multi-shot prompts. Kling 4: 3 to 30 s, 720p or 1080p. Both made the same paper boat clip [above](#same-prompt-4-models); see [Kling 4 API](https://github.com/imagine-art/kling-4-api) for its examples.

**Is text-to-video available?** Not through the API: `image_url` is required. Make the start frame with any image model, as in the quickstart.

## Related projects

- [Magi 2 API](https://github.com/imagine-art/magi-2-api): long single takes with sound, 4 to 30 s.
- [Kling 4 API](https://github.com/imagine-art/kling-4-api): up to 30 s of motion with sound, 720p or 1080p.
- [MiniMax H3 API](https://github.com/imagine-art/minimax-h3-api): video with stereo sound from one image.
- [ImagineArt JavaScript SDK](https://github.com/imagine-art/imagine-js): `@imagineartofficial/sdk`, typed client with polling and retries.
- [ImagineArt CLI](https://github.com/imagine-art/cli): generate from your terminal and connect the ImagineArt MCP server with `npx imagineart`.
- [ImagineArt Skills](https://github.com/imagine-art/skills): skills for Claude Code, Codex and Cursor that make images, video, music and voice.

If this page saved you time, a ⭐ helps other developers find it. Code is [MIT](./LICENSE); the example clips and frames were made with ImagineArt.
