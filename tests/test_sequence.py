"""Sequence tests. The API is a local stand-in server; nothing here reaches ImagineArt or spends credits."""
import contextlib
import io
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import support
import seedance_api as api
import sequence

FFMPEG = shutil.which("ffmpeg") and shutil.which("ffprobe")


class Plan(unittest.TestCase):
    def plan(self, *extra):
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            code = sequence.main(["plan", str(support.ROOT / "examples/sequences/day.json"), *extra])
        return code, printed.getvalue()

    def test_resolution_can_be_overridden_for_a_draft(self):
        rates = api.load_snapshot()["prices"]["seedance-2.5-frames"]["factors"]["resolution"]["values"]
        for resolution in ("480P", "720P"):
            code, text = self.plan("--resolution", resolution)
            self.assertEqual(code, 0)
            self.assertIn(f"segment 1: 20s, {20 * rates[resolution]} credits", text)
        self.assertEqual(self.plan("--resolution", "4K")[0], 1)

    def total(self, keyframes):
        """Plan two segments with identical shots between the given keyframes."""
        segment = {"shots": [{"seconds": 10, "action": "the camera moves forward"}]}
        with tempfile.TemporaryDirectory() as folder:
            for name, pixels in (("a.png", b"a"), ("b.png", b"b"), ("copy.png", b"a")):
                (Path(folder) / name).write_bytes(b"\x89PNG\r\n\x1a\n" + pixels)
            path = Path(folder) / "loop.json"
            path.write_text(json.dumps({"keyframes": keyframes, "segments": [segment, segment]}))
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                self.assertEqual(sequence.main(["plan", str(path)]), 0)
        return float(printed.getvalue().split("total: 20s, ")[1].split()[0])

    def test_segments_between_different_pending_keyframes_are_each_priced(self):
        catalog = api.load_snapshot()
        image = api.credits(catalog, api.IMAGE_MODEL, {})
        clip = api.credits(catalog, api.FRAMES_MODEL, {"duration": 10, "resolution": "720P"})
        red, blue, green = ({"prompt": f"a {colour} door"} for colour in ("red", "blue", "green"))
        a, b, copy = ({"file": name} for name in ("a.png", "b.png", "copy.png"))
        self.assertEqual(self.total([red, blue, green]), 3 * image + 2 * clip)
        self.assertEqual(self.total([a, b, a]), 2 * clip)
        # The same pictures again are made and rendered once, so they are priced once.
        self.assertEqual(self.total([red, red, red]), image + clip)
        self.assertEqual(self.total([a, copy, a]), clip)


class Server:
    def __init__(self):
        self.posts, self.seen_auth, self.post_code, self.outcome = [], {}, 200, "completed"
        self.signature, self.puts, self.history = 0, [], []
        self.upload_replies, self.status_replies = [], []  # Served before the normal reply: (code, headers).
        server = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def reply(self, code, payload, headers=()):
                raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
                self.send_response(code)
                for name, value in headers:
                    self.send_header(name, value)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_PUT(self):
                body = self.rfile.read(int(self.headers["Content-Length"]))
                server.puts.append((body, self.headers.get("Authorization")))
                self.reply(200, {})

            def do_POST(self):
                if self.path == "/assets/files/uploads":
                    self.rfile.read(int(self.headers["Content-Length"]))
                    file_id = f"file-{len(server.puts) + 1}"
                    return self.reply(200, {"data": {"id": file_id, "upload_url": f"{server.url}/put/{file_id}"}})
                server.posts.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                if server.post_code == 302:
                    return self.reply(302, {}, [("Location", server.url + "/elsewhere")])
                self.reply(server.post_code, {"data": {"id": f"job-{len(server.posts)}"}})

            def do_GET(self):
                server.seen_auth[self.path] = self.headers.get("Authorization")
                if self.path.startswith("/generations?"):
                    return self.reply(200, {"data": server.history})
                if self.path.startswith("/assets/files/"):
                    if server.upload_replies:
                        return self.reply(server.upload_replies.pop(0), {})
                    return self.reply(200, {"data": {"status": "finished"}})
                if self.path.startswith("/asset/"):
                    return self.reply(200, b"clip-bytes")
                if server.status_replies:
                    code, headers = server.status_replies.pop(0)
                    return self.reply(code, {}, headers)
                job = self.path.split("/")[-2]
                server.signature += 1  # Signed URLs differ on every status check.
                asset = [{"url": f"{server.url}/asset/{job}?sig={server.signature}"}]
                self.reply(200, {"data": {"status": server.outcome, "videos": asset, "images": asset}})

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_port}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


class Render(unittest.TestCase):
    def setUp(self):
        self.catalog = api.load_snapshot()
        self.spec = json.loads((support.ROOT / "examples/sequences/day.json").read_text(encoding="utf-8"))
        self.prompted = self.spec["keyframes"]
        self.spec["keyframes"] = [f"https://example.com/{n}.jpg" for n in (1, 2, 3)]
        self.server = Server()
        self.addCleanup(self.server.close)
        environment = patch.dict(os.environ, {"IMAGINE_BASE_URL": self.server.url, "no_proxy": "127.0.0.1", "NO_PROXY": "127.0.0.1"})
        environment.start()
        self.addCleanup(environment.stop)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name) / "out"
        quiet = contextlib.redirect_stderr(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)

    def render(self, max_credits=10_000, **options):
        bodies = sequence.compile_sequence(self.spec, self.catalog)
        return sequence.render(bodies, self.catalog, self.out, "secret", max_credits, interval=0, **options)

    def make_keyframes(self, max_credits=1000):
        return sequence.make_keyframes(self.spec, self.catalog, self.out, "secret", max_credits, interval=0)

    def test_keyframes_are_made_once_and_edit_the_frame_they_name(self):
        self.spec["keyframes"] = self.prompted
        first = self.make_keyframes().read_text()
        self.assertEqual(self.make_keyframes(max_credits=0).read_text(), first)
        self.assertEqual([p["model"] for p in self.server.posts],
                         ["imagineart-2.0", "imagineart-2.0-edit", "imagineart-2.0-edit"])
        urls = json.loads(first)["keyframes"]
        self.assertEqual(self.server.posts[1]["input"]["image_urls"], [urls[0]])
        self.assertEqual(len(list(self.out.glob("keyframe-*.jpg"))), 3)
        self.spec = json.loads(first)
        self.render()
        self.assertEqual(len(self.server.posts), 5)

    def test_expired_keyframe_links_are_renewed_without_paying_again(self):
        self.spec["keyframes"] = self.prompted
        original = self.spec
        first = json.loads(self.make_keyframes().read_text())
        self.spec = first
        self.render()
        state = json.loads((self.out / "state.json").read_text())
        for job in state["jobs"].values():
            job["at"] = 0  # As if 166 hours had passed.
        (self.out / "state.json").write_text(json.dumps(state))
        self.spec = original
        renewed = json.loads(self.make_keyframes(max_credits=0).read_text())
        self.assertNotEqual(renewed["keyframes"], first["keyframes"])
        self.spec = renewed
        self.render(max_credits=0)
        self.assertEqual(len(self.server.posts), 5)

    def test_hour_long_keyframe_links_are_renewed(self):
        self.spec["keyframes"] = self.prompted
        first = json.loads(self.make_keyframes().read_text())
        state = json.loads((self.out / "state.json").read_text())
        for job in state["jobs"].values():
            job["at"] = time.time() - 3600
        (self.out / "state.json").write_text(json.dumps(state))
        renewed = json.loads(self.make_keyframes(max_credits=0).read_text())
        for old, new in zip(first["keyframes"], renewed["keyframes"]):
            self.assertNotEqual(old, new)
        self.assertEqual(len(self.server.posts), 3)

    def test_unanswered_edited_keyframe_is_recovered(self):
        self.spec["keyframes"] = ["https://example.com/1.jpg", {"prompt": "dusk", "like": 1},
                                  "https://example.com/3.jpg"]
        self.server.post_code = 500
        with self.assertRaises(sequence.RenderError):
            self.make_keyframes()
        sent = self.server.posts[0]
        self.server.history = [{"id": "job-lost", "model": sent["model"], "input": sent["input"],
                                "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}]
        self.server.post_code = 200
        self.make_keyframes(max_credits=0)
        self.assertEqual(len(self.server.posts), 1)

    def test_keyframe_budget_and_order_are_checked_first(self):
        self.spec["keyframes"] = self.prompted
        with self.assertRaisesRegex(sequence.RenderError, "above --max-credits"):
            self.make_keyframes(max_credits=1)
        self.spec["keyframes"][0]["like"] = 2
        with self.assertRaisesRegex(api.SpecError, "earlier keyframe"):
            self.make_keyframes()
        self.assertEqual(self.server.posts, [])

    def test_local_images_are_uploaded_once_without_sending_the_key(self):
        self.out.parent.mkdir(exist_ok=True)
        picture = b"\x89PNG\r\n\x1a\n" + b"pixels"
        (self.out.parent / "a.png").write_bytes(picture)
        self.spec["keyframes"][0] = {"file": "a.png"}
        for _ in range(2):
            ready = sequence.make_keyframes(self.spec, self.catalog, self.out, "secret", 0,
                                            interval=0, folder=self.out.parent)
        self.assertEqual(self.server.puts, [(picture, None)])
        self.assertEqual(json.loads(ready.read_text())["keyframes"][0],
                         "https://asset.imagine.art/processed/file-1")
        self.assertEqual(self.server.posts, [])

    def upload_one(self, **options):
        self.out.parent.mkdir(exist_ok=True)
        (self.out.parent / "a.png").write_bytes(b"\x89PNG\r\n\x1a\npixels")
        self.spec["keyframes"][0] = {"file": "a.png"}
        return sequence.make_keyframes(self.spec, self.catalog, self.out, "secret", 0,
                                       interval=0, folder=self.out.parent, **options)

    def test_upload_waits_through_the_documented_still_processing_error(self):
        self.server.upload_replies = [500, 429, 503]  # The API answers 500 while a file is processing.
        self.upload_one()
        self.assertEqual((len(self.server.puts), self.server.upload_replies), (1, []))

    def test_upload_stops_on_an_error_that_waiting_cannot_fix(self):
        self.server.upload_replies = [404]
        with self.assertRaisesRegex(sequence.RenderError, "upload failed"):
            self.upload_one()

    def test_only_pictures_can_be_uploaded(self):
        (self.out.parent / "secrets.png").write_text("IMAGINE_API_KEY=abc")
        for name in ("secrets.png", "missing.png"):
            self.spec["keyframes"][0] = {"file": name}
            with self.subTest(name=name), self.assertRaises(api.SpecError):
                sequence.make_keyframes(self.spec, self.catalog, self.out, "secret", 0, folder=self.out.parent)
        self.assertEqual(self.server.puts, [])

    def test_pictures_outside_the_sequence_folder_are_not_uploaded(self):
        folder = self.out.parent / "story"
        (folder / "frames").mkdir(parents=True)
        picture = b"\x89PNG\r\n\x1a\n" + b"pixels"
        private = self.out.parent / "private.png"
        private.write_bytes(picture)
        (folder / "frames" / "link.png").symlink_to(private)
        for name in ("../private.png", str(private), "frames/link.png"):
            self.spec["keyframes"][0] = {"file": name}
            with self.subTest(name=name), self.assertRaisesRegex(api.SpecError, "outside"):
                sequence.make_keyframes(self.spec, self.catalog, self.out, "secret", 0, folder=folder)
        self.assertEqual(self.server.puts, [])
        (folder / "frames" / "own.png").write_bytes(picture)
        self.spec["keyframes"][0] = {"file": "frames/own.png"}
        sequence.make_keyframes(self.spec, self.catalog, self.out, "secret", 0, interval=0, folder=folder)
        self.assertEqual(self.server.puts, [(picture, None)])

    def still_to_pay(self, spec):
        path = self.out.parent / "story.json"
        path.write_text(json.dumps(spec))
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            self.assertEqual(sequence.main(["plan", str(path), "--out", str(self.out)]), 0)
        return float(printed.getvalue().split("still to pay: ")[1].split()[0])

    def test_plan_shows_what_is_still_to_pay(self):
        self.spec["keyframes"] = self.prompted
        original = json.loads(json.dumps(self.spec))
        image = sum(api.credits(self.catalog, model, {}) for model in (api.IMAGE_MODEL, api.EDIT_MODEL, api.EDIT_MODEL))
        clip = api.credits(self.catalog, api.FRAMES_MODEL, {"duration": 20, "resolution": "720P"})
        self.assertEqual(self.still_to_pay(original), image + 2 * clip)
        self.assertFalse(self.out.exists())
        ready = json.loads(self.make_keyframes().read_text())
        self.assertEqual(self.still_to_pay(original), 2 * clip)
        self.spec = ready
        self.render()
        before = (self.out / "state.json").read_text()
        self.assertEqual(self.still_to_pay(original), 0)
        self.assertEqual(self.still_to_pay(ready), 0)
        ready["segments"][1]["shots"][0]["action"] = "something new"
        self.assertEqual(self.still_to_pay(ready), clip)
        self.assertEqual((self.out / "state.json").read_text(), before)
        self.assertEqual(len(self.server.posts), 5)

    def test_render_needs_keyframe_urls(self):
        self.spec["keyframes"] = self.prompted
        with self.assertRaisesRegex(api.SpecError, "run 'keyframes' first"):
            sequence.compile_sequence(self.spec, self.catalog)

    def test_segments_share_their_boundary_keyframe(self):
        first, second = sequence.compile_sequence(self.spec, self.catalog)
        self.assertEqual(first["input"]["end_image_url"], second["input"]["image_url"])

    def test_open_ending_and_keyframe_count(self):
        self.spec["keyframes"].pop()
        self.assertNotIn("end_image_url", sequence.compile_sequence(self.spec, self.catalog)[-1]["input"])
        self.spec["keyframes"].pop()
        with self.assertRaisesRegex(api.SpecError, "need 3 keyframes"):
            sequence.compile_sequence(self.spec, self.catalog)

    def test_second_run_submits_and_pays_nothing(self):
        clips = self.render()
        self.assertEqual([c.read_bytes() for c in clips], [b"clip-bytes"] * 2)
        self.assertEqual(self.render(max_credits=0), clips)
        self.assertEqual(len(self.server.posts), 2)

    def test_api_key_is_not_sent_to_the_asset_host(self):
        self.render()
        assets = [auth for path, auth in self.server.seen_auth.items() if path.startswith("/asset/")]
        self.assertEqual(assets, [None, None])

    def test_budget_is_checked_before_the_first_submission(self):
        with self.assertRaisesRegex(sequence.RenderError, "above --max-credits"):
            self.render(max_credits=1)
        self.assertEqual(self.server.posts, [])

    def test_damaged_state_is_reported_and_nothing_is_submitted(self):
        self.out.mkdir(parents=True)
        for text in ("[]", "{}", '{"jobs": [], "order": []}', '{"jobs": {"a": 1}, "order": []}',
                     '{"jobs": {"a": {"status": "submitted"}}, "order": []}'):
            (self.out / "state.json").write_text(text)
            with self.subTest(text=text), self.assertRaisesRegex(sequence.RenderError, "unreadable"):
                self.render()
        self.assertEqual(self.server.posts, [])

    def test_limits_must_be_real_numbers(self):
        for bad in ("nan", "inf", "-1"):
            with self.subTest(bad=bad), self.assertRaises(SystemExit):
                sequence.main(["render", "x.json", "--out", str(self.out), "--max-credits", bad])

    def test_editing_one_segment_regenerates_only_that_one(self):
        self.render()
        self.spec["segments"][1]["shots"][0]["action"] = "rain starts outside"
        self.render()
        self.assertEqual(len(self.server.posts), 3)

    def test_lost_submission_is_not_repeated_without_consent(self):
        self.server.post_code = 500
        with self.assertRaisesRegex(sequence.RenderError, "outcome unknown"):
            self.render()
        self.server.post_code = 200
        with self.assertRaisesRegex(sequence.RenderError, "outcome unknown"):
            self.render()
        self.assertEqual(len(self.server.posts), 1)
        self.render(retry_unknown=True)
        self.assertEqual(len(self.server.posts), 3)

    def lose_first_submission(self, **changes):
        """The server takes the job, the answer is lost, and the job shows up in the history."""
        self.server.post_code = 500
        with self.assertRaises(sequence.RenderError):
            self.render()
        self.server.post_code = 200
        sent = self.server.posts[0]
        entry = {"id": "job-lost", "model": sent["model"], "input": {**sent["input"], "seed": 7},
                 "created_at": time.strftime("%Y-%m-%dT%H:%M:%S.12345Z", time.gmtime())}
        entry.update(changes)
        return entry

    def test_unanswered_submission_is_found_in_history_and_not_paid_twice(self):
        self.server.history = [self.lose_first_submission()]
        self.render(max_credits=1320)  # Only the second segment is left to pay for.
        self.assertEqual(len(self.server.posts), 2)
        self.assertIn("/generations/job-lost/status", self.server.seen_auth)

    def test_doubtful_history_matches_are_left_to_the_user(self):
        good = self.lose_first_submission()
        doubtful = {
            "two candidates": [good, {**good, "id": "job-other"}],
            "older job": [{**good, "created_at": "2020-01-01T00:00:00Z"}],
            "other prompt": [{**good, "input": {**good["input"], "prompt": "x"}}],
            "other model": [{**good, "model": "seedance-2.5"}],
            "no inputs": [{**good, "input": None}],
            "not a list": {"oops": 1},
        }
        for name, history in doubtful.items():
            self.server.history = history
            with self.subTest(name), self.assertRaisesRegex(sequence.RenderError, "outcome unknown"):
                self.render()
        self.assertEqual(len(self.server.posts), 1)

    def test_job_found_in_a_history_without_inputs_can_be_adopted(self):
        self.server.post_code = 500
        with self.assertRaises(sequence.RenderError):
            self.render()
        entry = {"id": "job-lost", "type": "video", "model": "seedance-2.5-frames", "status": "processing",
                 "credits": 1320, "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        self.server.history = [entry]  # As documented: no inputs, so it cannot be matched automatically.
        self.server.post_code = 200
        printed = io.StringIO()
        with contextlib.redirect_stderr(printed), self.assertRaisesRegex(sequence.RenderError, "--adopt"):
            self.render()
        self.assertIn("possibly the unanswered job: job-lost", printed.getvalue())
        self.assertEqual(len(self.server.posts), 1)
        with self.assertRaisesRegex(sequence.RenderError, "not a generation id"):
            self.render(adopt_id="../x")
        self.render(adopt_id="job-lost")
        self.assertEqual(len(self.server.posts), 2)  # Only the second segment was still to be sent.
        with self.assertRaisesRegex(sequence.RenderError, "found 0"):
            self.render(adopt_id="job-lost")

    def test_rejected_submission_can_simply_be_run_again(self):
        self.server.post_code = 402
        with self.assertRaisesRegex(sequence.RenderError, "rejected with HTTP 402"):
            self.render()
        self.server.post_code = 200
        self.render()

    def test_redirects_are_not_followed_with_the_key(self):
        self.server.post_code = 302
        with self.assertRaises(sequence.RenderError):
            self.render()
        self.assertNotIn("/elsewhere", self.server.seen_auth)

    def test_rate_limited_status_checks_wait_as_long_as_asked(self):
        self.server.status_replies = [(429, [("Retry-After", "7")]), (503, [("Retry-After", "soon")])]
        with patch.object(sequence.time, "sleep") as sleep:
            sequence.wait("job-1", "secret", timeout=60, interval=1)
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [7, 3])

    def test_timeout_resumes_the_same_job(self):
        self.server.outcome = "processing"
        with self.assertRaisesRegex(sequence.RenderError, "resume"):
            self.render(timeout=0)
        self.server.outcome = "completed"
        self.render()
        self.assertEqual(len(self.server.posts), 2)

    def test_failed_generation_stops_then_is_resubmitted(self):
        self.server.outcome = "failed"
        with self.assertRaisesRegex(sequence.RenderError, "segment 1"):
            self.render()
        self.assertEqual(len(self.server.posts), 1)  # Later segments were not paid for.
        self.server.outcome = "completed"
        self.render()
        self.assertEqual(len(self.server.posts), 3)

    def test_corrupt_state_and_live_lock_stop_the_run(self):
        self.out.mkdir(parents=True)
        (self.out / ".lock").touch()
        with self.assertRaisesRegex(sequence.RenderError, "another render"):
            self.render()
        (self.out / ".lock").unlink()
        (self.out / "state.json").write_text("{")
        with self.assertRaisesRegex(sequence.RenderError, "unreadable"):
            self.render()
        self.assertEqual(self.server.posts, [])


@unittest.skipUnless(FFMPEG, "ffmpeg not installed")
class Wait(unittest.TestCase):
    def test_unreadable_status_replies_stop_after_six(self):
        with patch.object(sequence, "_call", return_value={}) as call, patch.object(sequence.time, "sleep"):
            with self.assertRaisesRegex(sequence.RenderError, "keep failing"):
                sequence.wait("job", "key", timeout=1, interval=0)
        self.assertEqual(call.call_count, 6)


class Stitch(unittest.TestCase):
    def clip(self, path, size, audio=True):
        command = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc=size={size}:rate=24:duration=2"]
        if audio:
            command += ["-f", "lavfi", "-i", "sine=frequency=440:duration=2", "-c:a", "aac"]
        subprocess.run(command + ["-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)], check=True)

    def test_joins_drop_the_repeated_frame_and_keep_sound_in_step(self):
        with tempfile.TemporaryDirectory() as folder:
            clips = [Path(folder) / f"{n}.mp4" for n in range(3)]
            self.clip(clips[0], "320x180")
            self.clip(clips[1], "320x180", audio=False)
            self.clip(clips[2], "160x120")
            target = Path(folder) / "sequence.mp4"
            sequence.stitch(clips, target)
            raw = subprocess.run(
                ["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                 "stream=codec_type,width,height,nb_read_frames,duration", "-of", "json", str(target)],
                check=True, capture_output=True, text=True).stdout
            streams = {s["codec_type"]: s for s in json.loads(raw)["streams"]}
            self.assertEqual(int(streams["video"]["nb_read_frames"]), 48 + 47 + 47)
            self.assertEqual((streams["video"]["width"], streams["video"]["height"]), (320, 180))
            self.assertAlmostEqual(float(streams["audio"]["duration"]), 142 / 24, delta=0.06)

    def test_missing_clip(self):
        with self.assertRaisesRegex(sequence.RenderError, "missing"):
            sequence.stitch([Path("nope.mp4")], Path("out.mp4"))


if __name__ == "__main__":
    unittest.main()
