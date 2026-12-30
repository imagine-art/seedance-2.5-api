#!/usr/bin/env python3
"""Make videos longer than one Seedance 2.5 generation by chaining keyframes.

Segment N starts on keyframe N and ends on keyframe N+1 (`end_image_url`), so neighbouring
segments meet on the same picture. The last segment may be left open-ended.

    python tools/sequence.py plan      examples/sequences/day.json
    python tools/sequence.py plan      my-story.json --out out/story    # and what is still to pay
    python tools/sequence.py keyframes examples/sequences/day.json --out out/day --max-credits 100
    python tools/sequence.py render my-story.json --out out/story --max-credits 3000
    python tools/sequence.py stitch --out out/story

A keyframe is an image URL, {"file": "photo.jpg"} to upload your own, or {"prompt": "...", "like": N} to have it made (N, optional, edits
keyframe N so the same person and place carry over). `keyframes` makes those images and writes
<out>/sequence.json with their URLs, so you can look at them before paying for video.

`plan` is offline and free. `keyframes` and `render` spend credits and needs IMAGINE_API_KEY; it records every
submission in <out>/state.json so that running it again never pays for the same segment twice.
"""
from __future__ import annotations

import argparse
import calendar
import contextlib
import hashlib
import http.client
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import seedance_api as api
import shotlist

_TOP = {"keyframes", "segments", "resolution", "rule", "sound", "aspect_ratio"}
_PLACEHOLDER = "https://example.com/keyframe.png"
_REFRESH_AFTER = 160 * 3600  # Signed output links last 166 hours.
_REFRESH_SIGNED_AFTER = 50 * 60  # From a private bucket they last one hour.
_ASSET_URL = "https://asset.imagine.art/processed/"  # Where the official SDK says uploads are served.
_MAX_UPLOAD = 100 * 1024 * 1024
_SEGMENT = {"shots", "rule", "sound"}
_TRANSIENT = {429, 500, 502, 503, 504}
_NETWORK = (OSError, http.client.HTTPException)


class RenderError(RuntimeError):
    pass


def compile_sequence(spec: dict, catalog: dict) -> list:
    """Return one validated request body per segment. Fails before anything is spent."""
    shotlist.check_keys(spec, _TOP, "sequence")
    frames, segments = spec.get("keyframes"), spec.get("segments")
    if not isinstance(segments, list) or not segments:
        raise api.SpecError("'segments' must be a non-empty list")
    if not isinstance(frames, list) or len(frames) not in (len(segments), len(segments) + 1):
        raise api.SpecError(
            f"{len(segments)} segment(s) need {len(segments) + 1} keyframes "
            f"(or {len(segments)} to leave the ending open)"
        )
    if any(isinstance(frame, dict) for frame in frames):
        raise api.SpecError("some keyframes are still prompts or files; run 'keyframes' first, then use its sequence.json")
    bodies = []
    for index, segment in enumerate(segments):
        where = f"segment {index + 1}"
        if not isinstance(segment, dict):
            raise api.SpecError(f"{where} must be an object")
        shotlist.check_keys(segment, _SEGMENT, where)
        one = {key: spec[key] for key in ("rule", "sound", "resolution") if key in spec}
        one.update(segment)
        one["image_url"] = frames[index]
        if index + 1 < len(frames):
            one["end_image_url"] = frames[index + 1]
        try:
            bodies.append(shotlist.compile_shotlist(one, catalog))
        except api.SpecError as error:
            raise api.SpecError(f"{where}: {error}") from error
    return bodies


def keyframe_requests(spec: dict, catalog: dict) -> dict:
    """Validate the keyframes that still have to be made. Returns {number: (body, parent number)}."""
    wanted = {}
    frames = spec.get("keyframes")
    for number, frame in enumerate(frames if isinstance(frames, list) else [], 1):
        if not isinstance(frame, dict):
            continue
        if "file" in frame:
            shotlist.check_keys(frame, {"file"}, f"keyframe {number}")
            continue
        where = f"keyframe {number}"
        shotlist.check_keys(frame, {"prompt", "like"}, where)
        parent = frame.get("like")
        if parent is not None and (type(parent) is not int or not 1 <= parent < number):
            raise api.SpecError(f"{where}: 'like' must be the number of an earlier keyframe")
        values = {"prompt": frame.get("prompt")}
        if parent is None:
            model = api.IMAGE_MODEL
            values["aspect_ratio"] = spec.get("aspect_ratio", "16:9")
        else:
            model, values["image_urls"] = api.EDIT_MODEL, [_PLACEHOLDER]
        try:
            api.validate(catalog, model, values)
        except api.SpecError as error:
            raise api.SpecError(f"{where}: {error}") from error
        wanted[number] = ({"model": model, "input": values}, parent)
    return wanted


def keyframe_identities(spec: dict, wanted: dict, files: dict) -> dict:
    """{number: digest} for each keyframe still to be made or uploaded. Equal digests are one picture."""
    digests = {n: "file-" + hashlib.sha256(data).hexdigest()[:16] for n, (data, _) in files.items()}
    for number, (body, parent) in wanted.items():  # In keyframe order, so a parent comes before its edits.
        # Identify an image by its prompt and parent, not the parent's signed URL, which can change.
        source = digests.get(parent, spec["keyframes"][parent - 1]) if parent else None
        stable = {name: value for name, value in body["input"].items() if name != "image_urls"}
        digests[number] = fingerprint({"model": body["model"], "input": stable, "like": source})
    return digests


def with_placeholders(spec: dict, digests: dict) -> dict:
    """The same sequence with a stand-in URL for every keyframe not made yet, for checking and pricing.

    Each picture gets its own stand-in: segments that differ only in a keyframe are each paid for.
    """
    frames = spec.get("keyframes")
    if not isinstance(frames, list):
        return spec
    return {**spec, "keyframes": [f"https://example.com/{digests[n]}.png" if isinstance(f, dict) else f
                                  for n, f in enumerate(frames, 1)]}


def keyframe_files(spec: dict, folder: Path) -> dict:
    """Read the local images named as keyframes. Returns {number: (bytes, content type)}."""
    found = {}
    frames = spec.get("keyframes")
    for number, frame in enumerate(frames if isinstance(frames, list) else [], 1):
        if not (isinstance(frame, dict) and "file" in frame):
            continue
        path = folder / str(frame["file"])
        try:
            # Uploads get public URLs, and a borrowed sequence file must not choose pictures from elsewhere.
            if folder.resolve() not in path.resolve().parents:  # resolve() also follows symlinks.
                raise api.SpecError(f"keyframe {number}: {path} is outside the sequence file's folder; copy it there")
            if path.stat().st_size > _MAX_UPLOAD:
                raise api.SpecError(f"keyframe {number}: {path} is over 100 MB")
            data = path.read_bytes()
        except OSError as error:
            raise api.SpecError(f"keyframe {number}: cannot read {path}: {error.strerror}") from error
        kind = image_type(data)
        if not kind:  # A borrowed sequence file must not be able to upload anything but pictures.
            raise api.SpecError(f"keyframe {number}: {path} is not a PNG, JPEG or WebP image")
        found[number] = (data, kind)
    return found


def image_type(data: bytes):
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def fingerprint(body: dict) -> str:
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:16]


def segment_fingerprint(body: dict, jobs: dict) -> str:
    """Fingerprint a segment so that a re-issued link to the same generated keyframe changes nothing."""
    same = {url: f"keyframe:{digest}" for digest, job in jobs.items() for url in job.get("urls", [])}
    stable = {name: same.get(value, value) if isinstance(value, str) else value
              for name, value in body["input"].items()}
    return fingerprint({**body, "input": stable})


def total_credits(catalog: dict, bodies: list) -> float:
    return sum(api.credits(catalog, b["model"], b["input"]) for b in bodies)


def still_to_pay(spec: dict, catalog: dict, stills: dict, digests: dict, out: Path) -> tuple:
    """(credits the next runs would spend, submissions with no answer) for work recorded in `out`. Reads only."""
    jobs = load_state(out)["jobs"]
    known = with_placeholders(spec, digests)
    for number, digest in digests.items():  # A picture already made or uploaded has its real URL.
        url = jobs.get(digest, {}).get("url")
        if url:
            known["keyframes"][number - 1] = url
    wanted = {digests[number]: body for number, (body, _) in stills.items()}
    wanted.update({segment_fingerprint(body, jobs): body for body in compile_sequence(known, catalog)})
    statuses = {digest: jobs.get(digest, {}).get("status") for digest in wanted}
    due = [body for digest, body in wanted.items() if statuses[digest] not in ("submitted", "completed")]
    return total_credits(catalog, due), list(statuses.values()).count("submitting")


# --- state -----------------------------------------------------------------------------------


def load_state(out: Path) -> dict:
    path = out / "state.json"
    if not path.exists():
        return {"jobs": {}, "order": []}
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
        jobs, order = state["jobs"], state["order"]
        if not (isinstance(jobs, dict) and isinstance(order, list)
                and all(isinstance(job, dict) and "status" in job for job in jobs.values())
                and all(job["status"] == "submitting" or "id" in job or "url" in job for job in jobs.values())):
            raise ValueError("not the layout this tool writes")
        return state
    except (OSError, ValueError, KeyError, TypeError) as error:
        # Never start over silently: that would submit paid jobs a second time.
        raise RenderError(f"{path} is unreadable ({error}); fix or remove it by hand") from error


def save_state(out: Path, state: dict) -> None:
    temporary = out / "state.json.tmp"
    temporary.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, out / "state.json")


@contextlib.contextmanager
def locked(out: Path):
    """Stop two renders of one folder from submitting the same segment."""
    path = out / ".lock"
    try:
        os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        raise RenderError(f"another render is using {out}; if none is running, delete {path}") from None
    try:
        yield
    finally:
        path.unlink()


# --- HTTP ------------------------------------------------------------------------------------


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """urllib would forward the Authorization header to wherever a redirect points."""

    def redirect_request(self, *args, **kwargs):
        return None


_API = urllib.request.build_opener(_NoRedirect)


def _call(path: str, key: str, body: dict = None) -> dict:
    request = urllib.request.Request(
        f"{api.base_url()}{path}",
        data=None if body is None else json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    with _API.open(request, timeout=60) as response:
        return json.load(response)["data"]


def submit(body: dict, key: str, state: dict, out: Path, digest: str, path: str = "/video/generate") -> None:
    """POST once. The intent is saved first, so a lost response is never mistaken for 'not sent'."""
    state["jobs"][digest] = {"status": "submitting", "at": time.time()}
    save_state(out, state)
    try:
        job_id = _call(path, key, body)["id"]
        if not isinstance(job_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", job_id):
            raise ValueError(f"unexpected generation id {job_id!r}")
    except urllib.error.HTTPError as error:
        if 400 <= error.code < 500 and error.code != 408:  # Rejected outright: nothing was created.
            del state["jobs"][digest]
            save_state(out, state)
            raise RenderError(f"submission rejected with HTTP {error.code}: {error.read(500).decode(errors='replace')}") from error
        raise RenderError(_unknown(f"HTTP {error.code}")) from error
    except (*_NETWORK, ValueError, KeyError, TypeError) as error:
        raise RenderError(_unknown(repr(error))) from error
    state["jobs"][digest] = {"status": "submitted", "id": job_id}
    save_state(out, state)


def _created(entry: dict):
    """Seconds since the epoch for a history entry's UTC `created_at`, or None."""
    match = re.fullmatch(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(\.\d+)?(Z|\+00:00)", str(entry.get("created_at")))
    return calendar.timegm(time.strptime(match[1], "%Y-%m-%dT%H:%M:%S")) if match else None


def _is_same_job(entry: dict, body: dict, sent_at: float) -> bool:
    sent, got = body["input"], entry.get("input")
    if entry.get("model") != body["model"] or not isinstance(got, dict):
        return False
    if any(got.get(name) != value for name, value in sent.items()):
        return False
    if any(got.get(name) for name in ("image_url", "end_image_url", "image_urls") if name not in sent):
        return False  # Same words, different pictures.
    created = _created(entry)
    return created is not None and created >= sent_at - 300  # Allow for clock differences.


def _show_candidates(history: list, body: dict, sent_at: float, claimed: set) -> None:
    """List jobs that could be the unanswered one, for the user to pick with --adopt."""
    for entry in history:
        created = _created(entry)
        if (entry.get("model") == body["model"] and entry.get("id") not in claimed
                and created is not None and created >= sent_at - 300):
            print(f"possibly the unanswered job: {entry.get('id')} (created {entry.get('created_at')}, "
                  f"{entry.get('status')}, {entry.get('credits')} credits)", file=sys.stderr)


def adopt_by_id(job_id: str, pending: dict, key: str, state: dict, out: Path) -> None:
    """Record a job the user found in their history as the one unanswered submission. Reading it is free."""
    if len(pending) != 1:
        raise RenderError(f"--adopt needs exactly one unanswered submission here, found {len(pending)}")
    (digest, body), = pending.items()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", job_id):
        raise RenderError(f"{job_id!r} is not a generation id")
    if job_id in {job.get("id") for job in state["jobs"].values()}:
        raise RenderError(f"{job_id} already belongs to other work in {out}")
    try:
        model = _call(f"/generations/{job_id}/status", key).get("model")
    except (*_NETWORK, ValueError, KeyError, TypeError, AttributeError) as error:
        raise RenderError(f"could not check {job_id} ({error}); nothing was changed") from error
    if model not in (None, body["model"]):
        raise RenderError(f"{job_id} was made with {model}, not {body['model']}")
    state["jobs"][digest] = {"status": "submitted", "id": job_id}
    save_state(out, state)


def adopt(body: dict, key: str, state: dict, out: Path, digest: str) -> bool:
    """Look for a submission that got no answer in the account's history. Reading it is free.

    Adopts it only when exactly one unclaimed job matches. Anything else leaves the state alone,
    so a doubtful case is still the user's decision and nothing is ever resubmitted from here.
    """
    sent_at = state["jobs"][digest].get("at")
    if sent_at is None:
        return False
    try:
        history = _call(f"/generations?limit=50&model={body['model']}", key)
        claimed = {job.get("id") for job in state["jobs"].values()}
        found = [e["id"] for e in history
                 if _is_same_job(e, body, sent_at) and e.get("id") not in claimed
                 and re.fullmatch(r"[A-Za-z0-9_-]+", str(e.get("id")))]
    except (*_NETWORK, ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"could not read the generation history ({error})", file=sys.stderr)
        return False
    if len(found) != 1:  # The documented history list has no inputs, so this is the usual case.
        _show_candidates([e for e in history if isinstance(e, dict)], body, sent_at, claimed)
        return False
    state["jobs"][digest] = {"status": "submitted", "id": found[0]}
    save_state(out, state)
    print(f"found the unanswered submission in your history as {found[0]}; not sending it again", file=sys.stderr)
    return True


def _unknown(reason: str) -> str:
    return (
        f"submission outcome unknown ({reason}). The job may exist and be billed. Check your ImagineArt "
        "history. If it is there, run again with --adopt ID; if it is not, with --retry-unknown"
    )


def _delay(error: urllib.error.HTTPError, fallback: float) -> float:
    """Seconds to wait after an error: what Retry-After asks (up to 2 minutes), else the fallback."""
    try:
        asked = float(error.headers.get("Retry-After"))
    except (TypeError, ValueError):
        return fallback
    return max(fallback, min(asked, 120)) if asked >= 0 else fallback


def wait(job_id: str, key: str, timeout: float, interval: float) -> dict:
    deadline, failures = time.monotonic() + timeout, 0
    while True:
        asked = 0
        try:
            data = _call(f"/generations/{job_id}/status", key)
            if data["status"] in ("completed", "failed"):
                return data
            failures = 0  # Only a readable status ends a run of failures.
        except urllib.error.HTTPError as error:
            if error.code not in _TRANSIENT:
                raise RenderError(f"status check for {job_id} returned HTTP {error.code}") from error
            failures += 1
            asked = _delay(error, 0)
        except (*_NETWORK, ValueError, KeyError, TypeError) as error:
            failures += 1
            if failures > 5:
                raise RenderError(f"status checks for {job_id} keep failing: {error!r}") from error
        if failures > 5 or time.monotonic() >= deadline:
            raise RenderError(f"gave up waiting for {job_id}; run the same command again to resume")
        time.sleep(max(asked, interval * (1 + failures)))


def download(url: str, target: Path) -> None:
    """Fetch a signed asset URL, without the API key, into place only once complete."""
    allowed = ("https://", "http://") if api.base_url().startswith("http://") else ("https://",)
    if not isinstance(url, str) or not url.startswith(allowed):
        raise RenderError(f"refusing to download from {url!r}")
    part = target.with_name(target.name + ".part")
    try:
        with urllib.request.urlopen(url, timeout=120) as response, open(part, "wb") as handle:
            shutil.copyfileobj(response, handle)
            expected = response.headers.get("Content-Length")
        if expected is not None and part.stat().st_size != int(expected):
            raise OSError("incomplete download")
        os.replace(part, target)
    except _NETWORK as error:
        raise RenderError(f"download failed ({error}); run again to retry, nothing will be resubmitted") from error
    finally:
        if part.exists():
            part.unlink()


def render(bodies: list, catalog: dict, out: Path, key: str, max_credits: float,
           timeout: float = 1800, interval: float = 5, retry_unknown: bool = False, adopt_id: str = None) -> list:
    """Submit what is missing, wait, download. Returns the clip paths in order."""
    out.mkdir(parents=True, exist_ok=True)
    with locked(out):
        state = load_state(out)
        jobs = state["jobs"]
        digests = [segment_fingerprint(b, jobs) for b in bodies]
        unknown = {d: b for d, b in zip(digests, bodies) if jobs.get(d, {}).get("status") == "submitting"}
        unresolved = [d for d, b in unknown.items() if not adopt(b, key, state, out, d)]
        if adopt_id:
            adopt_by_id(adopt_id, {d: unknown[d] for d in unresolved}, key, state, out)
        elif unresolved and not retry_unknown:
            raise RenderError(_unknown("an earlier run stopped mid-submission"))
        to_pay = {d: b for d, b in zip(digests, bodies) if jobs.get(d, {}).get("status") not in ("submitted", "completed")}
        cost = total_credits(catalog, list(to_pay.values()))
        if cost > max_credits:
            raise RenderError(f"this run needs {cost} credits ({api.usd(cost)}), above --max-credits {max_credits}")
        print(f"{len(to_pay)} segment(s) to submit: {cost} credits ({api.usd(cost)})", file=sys.stderr)
        state["order"] = digests
        save_state(out, state)

        clips = []
        for number, (digest, body) in enumerate(zip(digests, bodies), 1):
            clip = out / f"segment-{digest}.mp4"
            clips.append(clip)
            if jobs.get(digest, {}).get("status") == "completed" and clip.exists():
                continue
            if jobs.get(digest, {}).get("status") not in ("submitted", "completed"):
                submit(body, key, state, out, digest)
            job_id = jobs[digest]["id"]
            print(f"segment {number}/{len(bodies)}: waiting for {job_id}", file=sys.stderr)
            result = wait(job_id, key, timeout, interval)  # Also refreshes an expired asset URL.
            if result["status"] == "failed":
                jobs[digest]["status"] = "failed"
                save_state(out, state)
                raise RenderError(f"segment {number} ({job_id}) failed; run again to submit it once more")
            try:
                url = result["videos"][0]["url"]
            except (KeyError, IndexError, TypeError):
                raise RenderError(f"segment {number} ({job_id}) completed without a video URL") from None
            download(url, clip)
            jobs[digest]["status"] = "completed"
            save_state(out, state)
        return clips


def upload(data: bytes, kind: str, key: str, timeout: float, interval: float) -> str:
    """Upload one image through the files API and return its public URL once processed."""
    try:
        created = _call("/assets/files/uploads", key, {"content_type": kind, "content_length": len(data)})
        target, file_id = created["upload_url"], created["id"]
        allowed = ("https://", "http://") if api.base_url().startswith("http://") else ("https://",)
        if not (isinstance(target, str) and target.startswith(allowed)
                and isinstance(file_id, str) and re.fullmatch(r"[A-Za-z0-9_-]+", file_id)):
            raise ValueError("unexpected upload response")
        # The upload link is already signed: the API key is not sent to it.
        put = urllib.request.Request(target, data=data, method="PUT", headers={"Content-Type": kind})
        with urllib.request.urlopen(put, timeout=300):
            pass
        deadline = time.monotonic() + timeout
        errors_until = None
        while True:
            try:
                status = _call(f"/assets/files/{file_id}/status", key)["status"]
                errors_until = None
            except urllib.error.HTTPError as error:
                # The API documents 500 as "still processing, keep checking, for up to a minute".
                errors_until = errors_until or time.monotonic() + 60
                if error.code not in _TRANSIENT or time.monotonic() >= min(deadline, errors_until):
                    raise
                time.sleep(_delay(error, interval))
                continue
            if status == "finished":
                return _ASSET_URL + file_id
            if status == "error" or time.monotonic() >= deadline:
                raise RenderError(f"upload {file_id} was not processed (status: {status})")
            time.sleep(interval)
    except (*_NETWORK, ValueError, KeyError, TypeError) as error:
        raise RenderError(f"upload failed ({error}); run again to retry") from error


def make_keyframes(spec: dict, catalog: dict, out: Path, key: str, max_credits: float,
                   timeout: float = 1800, interval: float = 5, retry_unknown: bool = False,
                   folder: Path = Path("."), adopt_id: str = None) -> Path:
    """Generate the prompted keyframes and write a copy of the sequence that holds their URLs."""
    wanted = keyframe_requests(spec, catalog)
    files = keyframe_files(spec, folder)
    if not wanted and not files:
        raise api.SpecError("every keyframe is already a URL; go straight to 'render'")
    digests = keyframe_identities(spec, wanted, files)
    compile_sequence(with_placeholders(spec, digests), catalog)  # Do not pay for frames of an invalid sequence.
    out.mkdir(parents=True, exist_ok=True)
    with locked(out):
        state = load_state(out)
        jobs = state["jobs"]
        unanswered = {}
        for number, (body, parent) in wanted.items():
            if jobs.get(digests[number], {}).get("status") == "submitting":
                if parent:  # Match on the picture that was really sent.
                    source = spec["keyframes"][parent - 1]
                    url = source if isinstance(source, str) else jobs.get(digests[parent], {}).get("url")
                    body = {**body, "input": {**body["input"], "image_urls": [url]}}
                if not adopt(body, key, state, out, digests[number]):
                    unanswered[digests[number]] = body
        if adopt_id:
            adopt_by_id(adopt_id, unanswered, key, state, out)
        statuses = {n: jobs.get(digests[n], {}).get("status") for n in wanted}
        if "submitting" in statuses.values() and not retry_unknown:
            raise RenderError(_unknown("an earlier run stopped mid-submission"))
        to_pay = {digests[n]: wanted[n][0] for n, s in statuses.items() if s not in ("submitted", "completed")}
        cost = total_credits(catalog, list(to_pay.values()))
        if cost > max_credits:
            raise RenderError(f"this run needs {cost} credits ({api.usd(cost)}), above --max-credits {max_credits}")
        print(f"{len(to_pay)} keyframe(s) to submit: {cost} credits ({api.usd(cost)})", file=sys.stderr)

        frames = list(spec["keyframes"])
        for number, (data, kind) in files.items():  # Uploaded once per distinct picture.
            digest = digests[number]
            if digest not in jobs:
                print(f"keyframe {number}: uploading", file=sys.stderr)
                jobs[digest] = {"status": "completed", "url": upload(data, kind, key, timeout, interval)}
                save_state(out, state)
            frames[number - 1] = jobs[digest]["url"]
        for number, (body, parent) in wanted.items():
            digest = digests[number]
            job = jobs.get(digest, {})
            # A link with a query string is signed; renew it well before the shortest documented lifetime.
            lasts = _REFRESH_SIGNED_AFTER if "?" in job.get("url", "") else _REFRESH_AFTER
            expired = time.time() - job.get("at", 0) > lasts
            if job.get("status") != "completed" or expired:  # A status check is free and re-signs the link.
                if job.get("status") == "completed":
                    print(f"keyframe {number}: link expired, fetching a new one", file=sys.stderr)
                    job = jobs[digest] = {**job, "status": "submitted"}
                if job.get("status") != "submitted":
                    if parent:
                        body = {**body, "input": {**body["input"], "image_urls": [frames[parent - 1]]}}
                    submit(body, key, state, out, digest, "/image/generate")
                job_id = jobs[digest]["id"]
                print(f"keyframe {number}: waiting for {job_id}", file=sys.stderr)
                result = wait(job_id, key, timeout, interval)
                if result["status"] == "failed":
                    jobs[digest]["status"] = "failed"
                    save_state(out, state)
                    raise RenderError(f"keyframe {number} ({job_id}) failed; run again to submit it once more")
                try:
                    url = result["images"][0]["url"]
                except (KeyError, IndexError, TypeError):
                    raise RenderError(f"keyframe {number} ({job_id}) completed without an image URL") from None
                download(url, out / f"keyframe-{number}-{digest}.img")
                urls = job.get("urls", [])
                jobs[digest].update(status="completed", url=url, at=time.time(),
                                    urls=urls + [url] if url not in urls else urls)
                save_state(out, state)
            frames[number - 1] = jobs[digest]["url"]
            _name_image(out, number, digest)

        ready = out / "sequence.json"
        ready.write_text(json.dumps({**spec, "keyframes": frames}, indent=2, ensure_ascii=False) + "\n",
                         encoding="utf-8")
        return ready


def _name_image(out: Path, number: int, digest: str) -> None:
    """Give a downloaded keyframe the extension its contents call for, so it opens on double-click."""
    raw = out / f"keyframe-{number}-{digest}.img"
    if not raw.exists():
        return
    head = raw.read_bytes()[:12]
    suffix = ".png" if head.startswith(b"\x89PNG") else ".webp" if head[8:12] == b"WEBP" else ".jpg"
    os.replace(raw, out / f"keyframe-{number}{suffix}")


# --- stitching -------------------------------------------------------------------------------


def _probe(path: Path) -> dict:
    command = ["ffprobe", "-v", "error", "-show_entries",
               "stream=codec_type,width,height,r_frame_rate,duration", "-of", "json", str(path.resolve())]
    streams = json.loads(subprocess.run(command, check=True, capture_output=True, text=True).stdout)["streams"]
    video = next(s for s in streams if s["codec_type"] == "video")
    video["audio"] = any(s["codec_type"] == "audio" for s in streams)
    return video


def stitch(clips: list, target: Path) -> None:
    """Join clips, dropping each later clip's first frame: it repeats the previous clip's last."""
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        raise RenderError("stitching needs ffmpeg and ffprobe on PATH")
    missing = [str(c) for c in clips if not c.exists()]
    if not clips or missing:
        raise RenderError(f"nothing to stitch, missing: {', '.join(missing) or 'all clips'}")
    try:
        info = [_probe(c) for c in clips]
        width, height, rate = info[0]["width"], info[0]["height"], info[0]["r_frame_rate"]
        top, bottom = (int(n) for n in rate.split("/"))
        frame = bottom / top
        command, graph, pads = ["ffmpeg", "-y", "-v", "error"], [], ""
        for index, (clip, meta) in enumerate(zip(clips, info)):
            command += ["-i", str(clip.resolve())]
            skip = "trim=start_frame=1," if index else ""
            graph.append(
                f"[{index}:v]scale={width}:{height}:force_original_aspect_ratio=decrease,"
                f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={rate},{skip}setpts=PTS-STARTPTS[v{index}]"
            )
            length = float(meta["duration"]) - (frame if index else 0)
            if meta["audio"]:  # Cut or pad the sound to the picture so sync cannot drift across joins.
                head = f"[{index}:a]" + (f"atrim=start={frame:.6f}," if index else "")
                audio = head + "asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,apad,"
            else:
                audio = "anullsrc=r=48000:cl=stereo,"
            graph.append(f"{audio}atrim=duration={length:.6f}[a{index}]")
            pads += f"[v{index}][a{index}]"
        graph.append(f"{pads}concat=n={len(clips)}:v=1:a=1[v][a]")
        partial = target.with_name("partial-" + target.name)
        command += ["-filter_complex", ";".join(graph), "-map", "[v]", "-map", "[a]", "-c:v", "libx264",
                    "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart",
                    str(partial.resolve())]
        subprocess.run(command, check=True, capture_output=True, text=True)
        os.replace(partial, target)
    except subprocess.CalledProcessError as error:
        raise RenderError(f"ffmpeg failed: {error.stderr.strip()[-800:]}") from error
    except (OSError, KeyError, StopIteration, ValueError, ZeroDivisionError) as error:
        raise RenderError(f"could not stitch: {error!r}") from error


def saved_clips(out: Path) -> list:
    state = load_state(out)
    if not state["order"]:
        raise RenderError(f"{out} has no rendered sequence")
    return [out / f"segment-{digest}.mp4" for digest in state["order"]]


def _limit(text: str) -> float:
    """A spending or time limit. "nan" would pass every comparison, so only real numbers count."""
    value = float(text)
    if not math.isfinite(value) or value < 0:
        raise argparse.ArgumentTypeError(f"must be a number of 0 or more, not {text}")
    return value


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan", help="validate and price, offline and free")
    plan.add_argument("file")
    plan.add_argument("--live", action="store_true", help="use today's limits and prices")
    plan.add_argument("--out", type=Path, help="also show what is still to pay for the work recorded in this folder")
    run = commands.add_parser("render", help="generate, download and stitch (spends credits)")
    run.add_argument("file")
    for command in (plan, run):
        command.add_argument("--resolution", help="override the file's resolution, e.g. 480P for a cheap draft")
    run.add_argument("--out", required=True, type=Path)
    run.add_argument("--max-credits", required=True, type=_limit, help="refuse to submit more than this")
    run.add_argument("--timeout", type=_limit, default=1800, help="seconds to wait per segment")
    run.add_argument("--retry-unknown", action="store_true", help="resubmit a segment whose submission got no answer")
    run.add_argument("--adopt", metavar="ID", help="resume an unanswered submission you found in your history")
    run.add_argument("--no-stitch", action="store_true")
    stills = commands.add_parser("keyframes", help="upload local keyframes and make prompted ones (spends credits)")
    stills.add_argument("file")
    stills.add_argument("--out", required=True, type=Path)
    stills.add_argument("--max-credits", required=True, type=_limit, help="refuse to submit more than this")
    stills.add_argument("--timeout", type=_limit, default=1800, help="seconds to wait per image")
    stills.add_argument("--retry-unknown", action="store_true", help="resubmit an image whose submission got no answer")
    stills.add_argument("--adopt", metavar="ID", help="resume an unanswered image you found in your history")
    join = commands.add_parser("stitch", help="join already downloaded segments")
    join.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "stitch":
            clips = saved_clips(args.out)
        else:
            # Spending decisions use live limits and prices, never a stale copy.
            live = args.command != "plan" or args.live
            catalog = api.fetch_live() if live else api.load_snapshot()
            spec = shotlist.read_json(args.file)
            if getattr(args, "resolution", None):
                spec["resolution"] = args.resolution
            if args.command == "keyframes":
                key = os.environ.get("IMAGINE_API_KEY")
                if not key:
                    raise RenderError("set IMAGINE_API_KEY (see .env.example)")
                ready = make_keyframes(spec, catalog, args.out, key, args.max_credits, args.timeout,
                                       retry_unknown=args.retry_unknown, folder=Path(args.file).parent,
                                       adopt_id=args.adopt)
                print(f"look at the images in {args.out}, then: python tools/sequence.py render {ready} "
                      f"--out {args.out} --max-credits N")
                return 0
            stills = keyframe_requests(spec, catalog) if args.command == "plan" else {}
            files = keyframe_files(spec, Path(args.file).parent) if args.command == "plan" else {}
            digests = keyframe_identities(spec, stills, files)
            bodies = compile_sequence(with_placeholders(spec, digests) if digests else spec, catalog)
            if args.command == "plan":
                for number, body in enumerate(bodies, 1):
                    cost = total_credits(catalog, [body])
                    print(f"segment {number}: {body['input']['duration']}s, {cost} credits ({api.usd(cost)})")
                seconds = sum(b["input"]["duration"] for b in bodies)
                unique = list({fingerprint(b): b for b in bodies}.values())
                cost = total_credits(catalog, unique)
                if stills:
                    images = {digests[n]: body for n, (body, _) in stills.items()}  # Repeats are made once.
                    extra = total_credits(catalog, list(images.values()))
                    print(f"keyframes to make: {len(images)}, {extra} credits ({api.usd(extra)})")
                    cost += extra
                print(f"total: {seconds}s, {cost} credits ({api.usd(cost)})")
                if args.out:
                    due, unknown = still_to_pay(spec, catalog, stills, digests, args.out)
                    if not (args.out / "state.json").exists():
                        print(f"nothing is recorded in {args.out} yet")
                    print(f"still to pay: {due} credits ({api.usd(due)})")
                    if unknown:
                        print(f"includes {unknown} submission(s) that got no answer and may already be billed")
                return 0
            key = os.environ.get("IMAGINE_API_KEY")
            if not key:
                raise RenderError("set IMAGINE_API_KEY (see .env.example)")
            clips = render(bodies, catalog, args.out, key, args.max_credits, args.timeout,
                           retry_unknown=args.retry_unknown, adopt_id=args.adopt)
            if args.no_stitch:
                return 0
        stitch(clips, args.out / "sequence.mp4")
        print(args.out / "sequence.mp4")
        return 0
    except (api.SpecError, RenderError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("stopped; jobs already submitted keep running. Run the same command to resume.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
