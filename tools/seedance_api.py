"""Seedance 2.5 input limits and prices, shared by the tools in this folder.

The model catalog and price list are public: reading them needs no API key and costs nothing.
`api_snapshot.json` is a committed copy of the parts used here, so the tools also work offline.
Standard library only.
"""
from __future__ import annotations

import http.client
import json
import os
import urllib.request
from pathlib import Path

DEFAULT_BASE_URL = "https://api.imagine.art/v1"
SNAPSHOT_PATH = Path(__file__).with_name("api_snapshot.json")
TEXT_MODEL = "seedance-2.5"
FRAMES_MODEL = "seedance-2.5-frames"
MODELS = (TEXT_MODEL, FRAMES_MODEL)
# Other models whose prices the README's comparison table quotes: table name -> (model, resolution).
COMPARED = {"Kling 4": ("kling-4.0-frames", "720p"), "MiniMax H3": ("minimax-h3-frames", "768P")}
IMAGE_MODEL = "imagineart-2.0"
EDIT_MODEL = "imagineart-2.0-edit"
PRICE_GROUPS = {TEXT_MODEL: "video/generate", FRAMES_MODEL: "video/generate",
                IMAGE_MODEL: "image/generate", EDIT_MODEL: "image/generate"}
USD_PER_CREDIT = 0.003  # From the README; the API itself quotes prices in credits only.
_LIMITS = ("kind", "required", "values", "min", "max", "min_length", "max_length")


class SpecError(ValueError):
    """A request, or a file describing one, that should not be sent."""


def base_url() -> str:
    return (os.environ.get("IMAGINE_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")


def _public_get(path: str):
    request = urllib.request.Request(f"{base_url()}{path}", headers={"Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)["data"]


def fetch_live() -> dict:
    """Read today's limits and prices, in the same shape as the committed snapshot."""
    try:
        models = {}
        for model in PRICE_GROUPS:
            inputs = _public_get(f"/models/{model}")["inputs"]
            models[model] = {i["name"]: {k: i[k] for k in _LIMITS if i.get(k) is not None} for i in inputs}
        cost = _public_get("/cost")
        prices = {m: cost[group][m] for m, group in PRICE_GROUPS.items()}
        prices.update({m: cost["video/generate"][m] for m, _ in COMPARED.values()})
        return {"models": models, "prices": prices}
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError) as error:
        raise SpecError(f"could not read the live model catalog: {error!r}") from error


def load_snapshot() -> dict:
    return json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))


def validate(catalog: dict, model: str, values: dict) -> None:
    """Raise SpecError listing every input the model would not accept."""
    fields = catalog["models"].get(model)
    if fields is None:
        raise SpecError(f"unknown model {model!r}")
    problems = [f"{name!r} is not an input of {model}" for name in values if name not in fields]
    for name, rule in fields.items():
        if name not in values:
            if rule.get("required"):
                problems.append(f"{name!r} is required")
            continue
        value = values[name]
        if rule["kind"] == "int":
            if not isinstance(value, int) or isinstance(value, bool):
                problems.append(f"{name!r} must be a whole number")
                continue
            if value < rule.get("min", value) or value > rule.get("max", value):
                problems.append(f"{name!r} must be {rule.get('min')} to {rule.get('max')}, got {value}")
        elif rule["kind"] in ("string", "url", "enum"):
            if not isinstance(value, str):
                problems.append(f"{name!r} must be a string")
                continue
            if "values" in rule and value not in rule["values"]:
                problems.append(f"{name!r} must be one of {', '.join(rule['values'])}, got {value!r}")
            if len(value) < rule.get("min_length", 0) or len(value) > rule.get("max_length", len(value)):
                problems.append(
                    f"{name!r} must be {rule.get('min_length', 0)} to {rule.get('max_length')} characters, got {len(value)}"
                )
            if rule["kind"] == "url" and not value.startswith(("https://", "http://")):
                problems.append(f"{name!r} must be an http(s) URL")
    if problems:
        raise SpecError("; ".join(problems))


def credits(catalog: dict, model: str, values: dict) -> float:
    """Price one request. Refuses any formula it does not understand rather than guessing."""
    price = catalog["prices"].get(model)
    if isinstance(price, dict) and "formula" not in price and "factors" not in price and "base" in price:
        return price["base"]  # A flat price per generation, as the image models have.
    try:
        head, *names = [part.strip() for part in price["formula"].split("*")]
        if head != "base" or sorted(names) != sorted(price["factors"]):
            raise SpecError(f"unsupported price formula for {model}: {price['formula']!r}")
        total = price["base"]
        for name in names:
            factor = price["factors"][name]
            value = values.get(name, factor.get("default"))
            total *= factor["values"][str(value)] if "values" in factor else float(value)
    except (KeyError, TypeError, ValueError) as error:
        if isinstance(error, SpecError):
            raise
        raise SpecError(f"cannot price this {model} request: {error!r}") from error
    return int(total) if total == int(total) else total


def usd(amount: float) -> str:
    text = f"{amount * USD_PER_CREDIT:.3f}"
    return "$" + (text[:-1] if text.endswith("0") else text)
