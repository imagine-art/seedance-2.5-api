#!/usr/bin/env bash
# Seedance 2.5 through the ImagineArt API: start frame (imagineart-2.0), then image-to-video (seedance-2.5-frames).
# Needs IMAGINE_API_KEY, curl and jq. Run: bash examples/curl.sh
set -euo pipefail
usage() { echo "Usage: bash examples/curl.sh [--timeout SECONDS] [--resume image|video ID]" >&2; exit 2; }
timeout=900
resume_stage=
resume_id=
resume_requested=0
while (($#)); do
  case $1 in
    --timeout) (($# >= 2)) || usage; timeout=$2; shift 2 ;;
    --resume) (($# >= 3)) || usage; resume_requested=1; resume_stage=$2; resume_id=$3; shift 3 ;;
    *) usage ;;
  esac
done
[[ $timeout =~ ^[0-9]{1,5}$ ]] || usage
((10#$timeout > 0 && 10#$timeout <= 86400)) || usage
timeout=$((10#$timeout))
if ((resume_requested)); then
  [[ $resume_stage == image || $resume_stage == video ]] || usage
  [[ $resume_id =~ ^[a-zA-Z0-9_-]+$ ]] || usage
fi
: "${IMAGINE_API_KEY:?Set IMAGINE_API_KEY (see .env.example)}"
trap 'echo "Polling interrupted. Resume the existing generation with the ID printed above: bash examples/curl.sh --resume image|video ID" >&2; exit 130' INT
API=https://api.imagine.art/v1
FRAME_PROMPT="Real 35mm film still, medium-wide shot across a table in a quiet train carriage. A young man in his mid 20s with short dark wavy hair and light stubble, wearing an oversized cream knit cardigan over a plain white t-shirt, sits in a window seat with a laptop open in front of him, typing, a plain clear glass of iced coffee with ice cubes and a plain straw beside the laptop, no label, no text on anything. Through the large window behind him grey-green countryside slides past, softly motion blurred. Soft overcast daylight from the window, gentle natural shadows. Kodak Portra 400 grain, muted true-to-life colour, real skin texture with pores, real knit texture, worn seat fabric. Correct hands with five fingers each. No logos on the laptop, no readable screen text, no signs, no watermarks, no CGI sheen, no HDR."
VIDEO_PROMPT="Visual rule: real 35mm film look, soft overcast daylight in a quiet train carriage, the same young man in the cream cardigan in every shot, plain glass of iced coffee with a straw, no text anywhere. Shot 1 (0-4s) medium wide: he types on the laptop, glances out the window at the countryside sliding past, picks up the glass and takes a slow sip through the straw. Shot 2 (4-7s) close-up: still sipping, he reads the screen and his eyebrows lift slightly. Shot 3 (7-10s) medium: he lowers the glass, smiles to himself, sets it down and keeps typing. Real hands, five fingers, the straw stays in the glass. Sound: steady train rumble, keyboard clicks, ice clinking in the glass, no music, no dialogue."

post() {
  curl -sSf --connect-timeout 10 --max-time 60 "$API/$1" \
    -H "Authorization: Bearer $IMAGINE_API_KEY" -H "Content-Type: application/json" -d "$2" || {
      echo "Submission response unavailable; the generation may have been created. Check your account before submitting again." >&2
      return 1
    }
}
wait_for() {
  local id=$1 stage=$2 last=none failures=0 elapsed remaining code delay header s status curl_status
  local body headers cleanup
  body=$(mktemp) || exit 1
  headers=$(mktemp) || { rm -f "$body"; exit 1; }
  printf -v cleanup 'rm -f %q %q' "$body" "$headers"
  trap "$cleanup" EXIT
  SECONDS=0
  while :; do
    elapsed=$SECONDS
    remaining=$((timeout - elapsed))
    if ((remaining <= 0)); then
      echo "$stage generation $id timed out after ${timeout}s; last status: $last. Resume: bash examples/curl.sh --resume $stage $id" >&2
      return 1
    fi
    curl_status=0
    code=$(curl -sS -o "$body" -D "$headers" -w '%{http_code}' --connect-timeout 10 --max-time "$remaining" "$API/generations/$id/status" -H "Authorization: Bearer $IMAGINE_API_KEY") || curl_status=$?
    if ((curl_status != 0)); then
      case $curl_status in
        5|6|7|28|52|55|56) code=000 ;;
        *) echo "$stage generation $id: curl error $curl_status; check local configuration or TLS. Resume: bash examples/curl.sh --resume $stage $id" >&2; return 1 ;;
      esac
    fi
    if ((SECONDS >= timeout)); then continue; fi
    if [[ $code == 200 ]]; then
      s=$(cat "$body")
      status=$(jq -er '.data.status | select(type == "string" and length > 0)' <<<"$s") || {
        echo "$stage generation $id: malformed status response" >&2; return 1;
      }
      failures=0
      last=$status
      case $status in
        completed) echo "$s"; return 0 ;;
        failed) echo "$stage generation $id failed. Resume: bash examples/curl.sh --resume $stage $id" >&2; return 1 ;;
      esac
      delay=5
    elif [[ $code == 000 || $code == 429 || $code == 500 || $code == 502 || $code == 503 || $code == 504 ]]; then
      failures=$((failures + 1))
      if ((failures > 3)); then
        echo "$stage generation $id: polling failed after 3 retries; last status: $last. Resume: bash examples/curl.sh --resume $stage $id" >&2
        return 1
      fi
      delay=$((1 << (failures - 1)))
      header=$(awk 'tolower($0) ~ /^retry-after:/ {sub(/^[^:]*:[[:space:]]*/, ""); gsub(/\r/, ""); print}' "$headers" | tail -n 1)
      if [[ $header =~ ^[0-9]{1,5}$ ]] && ((10#$header <= 86400)); then delay=$((10#$header)); fi
      echo "$stage generation $id: transient polling error ($code); retry $failures/3" >&2
    else
      echo "$stage generation $id: polling HTTP $code. Resume: bash examples/curl.sh --resume $stage $id" >&2
      return 1
    fi
    remaining=$((timeout - SECONDS))
    if ((remaining <= 0)); then continue; fi
    if ((delay > remaining)); then delay=$remaining; fi
    sleep "$delay"
  done
}

if ((resume_requested)); then
  result=$(wait_for "$resume_id" "$resume_stage") || exit 1
  if [[ $resume_stage == image ]]; then
    echo "start frame: $(jq -r '.data.images[0].url' <<<"$result")"
  else
    jq -r '.data.videos[0].url' <<<"$result"
  fi
  exit 0
fi

id=$(post image/generate "$(jq -n --arg p "$FRAME_PROMPT" '{model: "imagineart-2.0", input: {prompt: $p, aspect_ratio: "16:9"}}')" | jq -r .data.id)
echo "image generation ID: $id" >&2
frame=$(wait_for "$id" image | jq -r '.data.images[0].url')
echo "start frame: $frame"

id=$(post video/generate "$(jq -n --arg u "$frame" --arg p "$VIDEO_PROMPT" '{model: "seedance-2.5-frames", input: {image_url: $u, prompt: $p, duration: 10, "resolution": "720P"}}')" | jq -r .data.id)
echo "video generation ID: $id" >&2
wait_for "$id" video | jq -r '.data.videos[0].url'
