"""Offline response-validation tests for examples/curl.sh."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "examples" / "curl.sh"
FRAME_URL = "https://asset.example.test/frame?token=a%2Bb&expires=123"
VIDEO_URL = "http://asset.example.test/video?signature=one%2Ftwo"


class BashResponseValidation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = os.environ.get("PATH", "") + os.pathsep + os.defpath
        for command in ("bash", "jq", "curl"):
            if not shutil.which(command, path=path):
                raise RuntimeError(f"Test prerequisite missing: {command}")

    def run_example(self, image_submit=None, image_status=None,
                    video_submit=None, video_status=None, fail_status=None):
        responses = {
            "image_submit": image_submit if image_submit is not None else {"data": {"id": "image-id"}},
            "image_status": image_status if image_status is not None else {
                "data": {"status": "completed", "images": [{"url": FRAME_URL}]}
            },
            "video_submit": video_submit if video_submit is not None else {"data": {"id": "video-id"}},
            "video_status": video_status if video_status is not None else {
                "data": {"status": "completed", "videos": [{"url": VIDEO_URL}]}
            },
        }
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            fake = directory / "curl"
            fake.write_text(f"#!{sys.executable}\n" + '''
import json
import os
from pathlib import Path
import sys

args = sys.argv[1:]
url = next(arg for arg in args if arg.startswith("https://api.imagine.art/"))
kind = ("image_submit" if "/image/generate" in url else
        "video_submit" if "/video/generate" in url else
        "image_status" if "/" + os.environ["IMAGE_ID"] + "/status" in url else "video_status")
with open(os.environ["FAKE_LOG"], "a") as log:
    log.write(kind + " " + url + "\\n")
if kind == os.environ.get("FAIL_STATUS"):
    sys.exit(22)
if kind == "video_submit":
    Path(os.environ["VIDEO_BODY"]).write_text(args[args.index("-d") + 1])
print(os.environ["RESPONSE_" + kind.upper()])
''')
            fake.chmod(0o755)
            log = directory / "calls"
            body = directory / "video_body"
            env = dict(os.environ)
            env.update({
                "PATH": str(directory) + os.pathsep + os.environ.get("PATH", "") + os.pathsep + os.defpath,
                "IMAGINE_API_KEY": "offline-placeholder",
                "FAKE_LOG": str(log),
                "VIDEO_BODY": str(body),
                "FAIL_STATUS": fail_status or "",
                "IMAGE_ID": str(responses["image_submit"].get("data", {}).get("id", "image-id"))
                if isinstance(responses["image_submit"], dict) else "image-id",
            })
            env.update({f"RESPONSE_{key.upper()}": value if isinstance(value, str) else json.dumps(value)
                        for key, value in responses.items()})
            result = subprocess.run(["/bin/bash", str(SCRIPT)], env=env, text=True,
                                    capture_output=True, timeout=15)
            calls = log.read_text().splitlines() if log.exists() else []
            submitted = json.loads(body.read_text()) if body.exists() else None
            return result, calls, submitted

    def test_valid_workflow_preserves_signed_urls(self):
        result, calls, body = self.run_example()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([line.split()[0] for line in calls],
                         ["image_submit", "image_status", "video_submit", "video_status"])
        self.assertEqual(body["input"]["image_url"], FRAME_URL)
        self.assertEqual(result.stdout, f"start frame: {FRAME_URL}\n{VIDEO_URL}\n")
        result, calls, _ = self.run_example(image_submit={"data": {"id": "job:abc~v2"}})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("/generations/job:abc~v2/status", calls[1])
        failed, calls, _ = self.run_example(fail_status="image_status")
        self.assertNotEqual(failed.returncode, 0)
        self.assertEqual(len(calls), 2)

    def test_invalid_image_submission_ids_never_poll(self):
        ids = (None, "", 42, [], {}, "../other", "a/b", "a?x", "a#x", "a%2Fb", "a\\b", " ", ".", "..")
        for value in ids:
            with self.subTest(value=value):
                result, calls, _ = self.run_example(image_submit={"data": {"id": value}})
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("image generation submission returned an invalid ID", result.stderr)
                self.assertEqual(len(calls), 1)
        result, calls, _ = self.run_example(image_submit={"data": {}})
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len(calls), 1)

    def test_invalid_video_submission_ids_never_poll(self):
        for value in (None, "", 12, "a/b", "a?b"):
            with self.subTest(value=value):
                result, calls, _ = self.run_example(video_submit={"data": {"id": value}})
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("video generation submission returned an invalid ID", result.stderr)
                self.assertEqual([line.split()[0] for line in calls],
                                 ["image_submit", "image_status", "video_submit"])

    def test_invalid_image_urls_never_submit_video(self):
        urls = (None, "", "   ", 42, False, [], "ftp://asset.test/a",
                "javascript:alert(1)", "https://", "https:///missing-host",
                "https://asset.test/a b", "https://asset.test/a\x01b",
                "https://a..b/path", "https://asset.test:99999/a",
                "https://asset.test/a b?token=private", "not a url")
        cases = ([{"url": value}] for value in urls)
        for images in (*cases, [], [{}]):
            with self.subTest(images=images):
                status = {"data": {"status": "completed", "images": images}}
                result, calls, _ = self.run_example(image_status=status)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("image generation completed without a valid image URL", result.stderr)
                self.assertEqual([line.split()[0] for line in calls],
                                 ["image_submit", "image_status"])
                self.assertNotIn("start frame:", result.stdout)
                self.assertNotIn("token=private", result.stderr)
        result, calls, _ = self.run_example(image_status={"data": {"status": "completed"}})
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len(calls), 2)

    def test_invalid_video_urls_never_report_success(self):
        for videos in ([], [{}], [{"url": None}], [{"url": ""}],
                       [{"url": "  "}], [{"url": 4}], [{"url": "file:///tmp/a"}]):
            with self.subTest(videos=videos):
                status = {"data": {"status": "completed", "videos": videos}}
                result, calls, _ = self.run_example(video_status=status)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("video generation completed without a valid video URL", result.stderr)
                self.assertEqual(len(calls), 4)
                self.assertEqual(result.stdout, f"start frame: {FRAME_URL}\n")
        result, calls, _ = self.run_example(
            video_status={"data": {"status": "completed"}}
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len(calls), 4)
        self.assertEqual(result.stdout, f"start frame: {FRAME_URL}\n")

    def test_malformed_json_and_unexpected_structures(self):
        for stage, response, expected_calls in (
            ("image_submit", "{broken", 1),
            ("image_status", "{broken", 2),
            ("video_submit", "{broken", 3),
            ("video_status", "{broken", 4),
            ("image_status", {"data": []}, 2),
            ("video_status", {"data": {"videos": "wrong"}}, 4),
        ):
            with self.subTest(stage=stage, response=response):
                result, calls, _ = self.run_example(**{stage: response})
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(len(calls), expected_calls)
                self.assertIn(
                    "invalid ID" if stage.endswith("submit") else "invalid status response",
                    result.stderr,
                )
                self.assertNotIn("offline-placeholder", result.stderr)
                self.assertNotIn("token=a%2Bb", result.stderr)

    def test_http_and_https_urls(self):
        for url in ("http://asset.test/a", "https://asset.test/a?x=1&y=2"):
            with self.subTest(url=url):
                status = {"data": {"status": "completed", "images": [{"url": url}]}}
                result, _, body = self.run_example(image_status=status)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(body["input"]["image_url"], url)


if __name__ == "__main__":
    unittest.main()
