#!/usr/bin/env bash
# Seedance 2.5 through the ImagineArt API: start frame (imagineart-2.0), then image-to-video (seedance-2.5).
# Needs IMAGINE_API_KEY, curl and jq. Run: bash examples/curl.sh
set -euo pipefail
: "${IMAGINE_API_KEY:?Set IMAGINE_API_KEY (see .env.example)}"
API=https://api.imagine.art/v1
FRAME_PROMPT="Cinematic anamorphic shot, warm amber and neon light, 35mm film grain: a young woman in a yellow raincoat running across a rain-soaked city crosswalk at night, umbrellas parting around her"
VIDEO_PROMPT="Visual rule: cinematic, anamorphic, warm amber and neon light, 35mm film grain. Shot 1 (0-3s): a young woman in a yellow raincoat runs across a rain-soaked city crosswalk at night, umbrellas parting around her. Shot 2 (3-6s): close-up as she stops and looks up, neon reflections and rain in her eyes. Shot 3 (6-9s): top-down wide shot as hundreds of umbrellas fill the crossing. Sound rule: heavy rain, distant traffic, one soft piano note at the cut to the wide shot."

post() { curl -sf "$API/$1" -H "Authorization: Bearer $IMAGINE_API_KEY" -H "Content-Type: application/json" -d "$2"; }
wait_for() {
  while :; do
    s=$(curl -sf "$API/generations/$1/status" -H "Authorization: Bearer $IMAGINE_API_KEY")
    case $(jq -r .data.status <<<"$s") in
      completed) echo "$s"; return ;;
      failed) echo "generation $1 failed" >&2; exit 1 ;;
    esac
    sleep 5
  done
}

id=$(post image/generate "$(jq -n --arg p "$FRAME_PROMPT" '{model: "imagineart-2.0", input: {prompt: $p, aspect_ratio: "16:9"}}')" | jq -r .data.id)
frame=$(wait_for "$id" | jq -r '.data.images[0].url')
echo "start frame: $frame"

id=$(post video/generate "$(jq -n --arg u "$frame" --arg p "$VIDEO_PROMPT" '{model: "seedance-2.5", input: {image_url: $u, prompt: $p, duration: 9, "resolution": "720P"}}')" | jq -r .data.id)
wait_for "$id" | jq -r '.data.videos[0].url'
