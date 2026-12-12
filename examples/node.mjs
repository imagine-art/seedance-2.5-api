// Seedance 2.5 through the ImagineArt API with @imagineartofficial/sdk.
// npm i @imagineartofficial/sdk, set IMAGINE_API_KEY, then: node examples/node.mjs
import { Imagine } from "@imagineartofficial/sdk";

const FRAME_PROMPT = "Cinematic anamorphic shot, warm amber and neon light, 35mm film grain: a young woman in a yellow raincoat running across a rain-soaked city crosswalk at night, umbrellas parting around her";
const VIDEO_PROMPT = "Visual rule: cinematic, anamorphic, warm amber and neon light, 35mm film grain. Shot 1 (0-3s): a young woman in a yellow raincoat runs across a rain-soaked city crosswalk at night, umbrellas parting around her. Shot 2 (3-6s): close-up as she stops and looks up, neon reflections and rain in her eyes. Shot 3 (6-9s): top-down wide shot as hundreds of umbrellas fill the crossing. Sound rule: heavy rain, distant traffic, one soft piano note at the cut to the wide shot.";

const imagine = new Imagine(); // reads IMAGINE_API_KEY

const frame = await imagine.image.generate({
  model: "imagineart-2.0",
  input: { prompt: FRAME_PROMPT, aspect_ratio: "16:9" },
});
console.log("start frame:", frame.images?.[0]?.url);

const clip = await imagine.video.generate(
  { model: "seedance-2.5", input: { image_url: frame.images?.[0]?.url, prompt: VIDEO_PROMPT, duration: 9, resolution: "720P" } },
  { timeoutMs: 15 * 60_000 },
);
console.log("video:", clip.videos?.[0]?.url);
