#!/usr/bin/env bash
# Seedance 2.5 through the ImagineArt API: start frame (imagineart-2.0), then image-to-video (seedance-2.5-frames).
# Needs IMAGINE_API_KEY, curl and jq. Run: bash examples/curl.sh
set -euo pipefail
: "${IMAGINE_API_KEY:?Set IMAGINE_API_KEY (see .env.example)}"
API=https://api.imagine.art/v1
FRAME_PROMPT="Real 35mm film still, medium-wide shot across a table in a quiet train carriage. A young man in his mid 20s with short dark wavy hair and light stubble, wearing an oversized cream knit cardigan over a plain white t-shirt, sits in a window seat with a laptop open in front of him, typing, a plain clear glass of iced coffee with ice cubes and a plain straw beside the laptop, no label, no text on anything. Through the large window behind him grey-green countryside slides past, softly motion blurred. Soft overcast daylight from the window, gentle natural shadows. Kodak Portra 400 grain, muted true-to-life colour, real skin texture with pores, real knit texture, worn seat fabric. Correct hands with five fingers each. No logos on the laptop, no readable screen text, no signs, no watermarks, no CGI sheen, no HDR."
VIDEO_PROMPT="Visual rule: real 35mm film look, soft overcast daylight in a quiet train carriage, the same young man in the cream cardigan in every shot, plain glass of iced coffee with a straw, no text anywhere. Shot 1 (0-4s) medium wide: he types on the laptop, glances out the window at the countryside sliding past, picks up the glass and takes a slow sip through the straw. Shot 2 (4-7s) close-up: still sipping, he reads the screen and his eyebrows lift slightly. Shot 3 (7-10s) medium: he lowers the glass, smiles to himself, sets it down and keeps typing. Real hands, five fingers, the straw stays in the glass. Sound: steady train rumble, keyboard clicks, ice clinking in the glass, no music, no dialogue."

post() { curl -sSf "$API/$1" -H "Authorization: Bearer $IMAGINE_API_KEY" -H "Content-Type: application/json" -d "$2"; }
generation_id() {
  jq -er '.data.id | select(
    type == "string" and length > 0 and . != "." and . != ".." and
    (test("[\\\\/?#%[:space:][:cntrl:]]") | not)
  )' <<<"$1" 2>/dev/null || {
    echo "$2 generation submission returned an invalid ID" >&2
    return 1
  }
}
asset_url() {
  jq -er --arg asset "$2" '.data[$asset][0].url | select(
    type == "string" and
    test("^https?://(\\[[0-9a-f:.]+\\]|[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)*)(:[0-9]{1,5})?([/?#][^[:space:][:cntrl:]]*)?$"; "i") and
    ((capture("^https?://(?:\\[[0-9a-f:.]+\\]|[a-z0-9.-]+)(?::(?<port>[0-9]{1,5}))?"; "i").port // "0" | tonumber) <= 65535)
  )' <<<"$1" 2>/dev/null || {
    echo "$3 generation completed without a valid $4 URL" >&2
    return 1
  }
}
wait_for() {
  while :; do
    s=$(curl -sSf "$API/generations/$1/status" -H "Authorization: Bearer $IMAGINE_API_KEY") || exit 1
    status=$(jq -er '.data.status | select(type == "string" and length > 0)' <<<"$s" 2>/dev/null) || {
      echo "generation $1 returned an invalid status response" >&2
      return 1
    }
    case $status in
      completed) echo "$s"; return ;;
      failed) echo "generation $1 failed" >&2; exit 1 ;;
    esac
    sleep 5
  done
}

response=$(post image/generate "$(jq -n --arg p "$FRAME_PROMPT" '{model: "imagineart-2.0", input: {prompt: $p, aspect_ratio: "16:9"}}')")
id=$(generation_id "$response" image)
response=$(wait_for "$id")
frame=$(asset_url "$response" images image image)
echo "start frame: $frame"

response=$(post video/generate "$(jq -n --arg u "$frame" --arg p "$VIDEO_PROMPT" '{model: "seedance-2.5-frames", input: {image_url: $u, prompt: $p, duration: 10, "resolution": "720P"}}')")
id=$(generation_id "$response" video)
response=$(wait_for "$id")
asset_url "$response" videos video video
