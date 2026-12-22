// Seedance 2.5 through the ImagineArt API with @imagineartofficial/sdk.
// npm i @imagineartofficial/sdk, set IMAGINE_API_KEY, then: node examples/node.mjs
import { Imagine } from "@imagineartofficial/sdk";

const FRAME_PROMPT = "Real 35mm film still, medium-wide shot across a table in a quiet train carriage. A young man in his mid 20s with short dark wavy hair and light stubble, wearing an oversized cream knit cardigan over a plain white t-shirt, sits in a window seat with a laptop open in front of him, typing, a plain clear glass of iced coffee with ice cubes and a plain straw beside the laptop, no label, no text on anything. Through the large window behind him grey-green countryside slides past, softly motion blurred. Soft overcast daylight from the window, gentle natural shadows. Kodak Portra 400 grain, muted true-to-life colour, real skin texture with pores, real knit texture, worn seat fabric. Correct hands with five fingers each. No logos on the laptop, no readable screen text, no signs, no watermarks, no CGI sheen, no HDR.";
const VIDEO_PROMPT = "Visual rule: real 35mm film look, soft overcast daylight in a quiet train carriage, the same young man in the cream cardigan in every shot, plain glass of iced coffee with a straw, no text anywhere. Shot 1 (0-4s) medium wide: he types on the laptop, glances out the window at the countryside sliding past, picks up the glass and takes a slow sip through the straw. Shot 2 (4-7s) close-up: still sipping, he reads the screen and his eyebrows lift slightly. Shot 3 (7-10s) medium: he lowers the glass, smiles to himself, sets it down and keeps typing. Real hands, five fingers, the straw stays in the glass. Sound: steady train rumble, keyboard clicks, ice clinking in the glass, no music, no dialogue.";

const imagine = new Imagine(); // reads IMAGINE_API_KEY

const frame = await imagine.image.generate({
  model: "imagineart-2.0",
  input: { prompt: FRAME_PROMPT, aspect_ratio: "16:9" },
});
console.log("start frame:", frame.images?.[0]?.url);

const clip = await imagine.video.generate(
  { model: "seedance-2.5-frames", input: { image_url: frame.images?.[0]?.url, prompt: VIDEO_PROMPT, duration: 10, resolution: "720P" } },
  { timeoutMs: 15 * 60_000 },
);
console.log("video:", clip.videos?.[0]?.url);
