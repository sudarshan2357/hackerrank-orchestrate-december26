"""Describe creatives with the LLM, only where a case needs it.

A case needs media when its question asks about a creative detail (timestamp, image
detail, line of copy, opening, scene, ...); then only the media of its funded ads is
described. One file per call, sent inline (all files are under 4 MB), cached by
content, so each file is described at most once. Timestamps are mm:ss from the start
of the original file.
"""
from __future__ import annotations

import base64
import json
import re
from pathlib import Path

from agent.evidence.data import DATASET, Data
from llm.client import generate_json

OUT = Path(__file__).with_name("media_descriptions.json")
NEEDS = re.compile(r"timestamp|image detail|line of copy|video|opening|scene|frame|shot|render|artwork|caption|"
                   r"visible|cue|\bcut\b|photo|overlay|creative brief|new creative", re.I)
MIME = {".mp4": "video/mp4", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
SCHEMA = {"type": "OBJECT", "properties": {
    "kind": {"type": "STRING"},
    "summary": {"type": "STRING"},
    "scenes": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {
        "start": {"type": "STRING"}, "end": {"type": "STRING"}, "description": {"type": "STRING"},
        "on_screen_text": {"type": "STRING", "nullable": True}}, "required": ["start", "end", "description"]}},
    "visible_text": {"type": "ARRAY", "items": {"type": "STRING"}},
    "product_first_shown": {"type": "STRING", "nullable": True},
    "cta_shown": {"type": "STRING", "nullable": True}},
    "required": ["kind", "summary", "scenes", "visible_text"]}
PROMPT = ("[v1] Describe this ad creative for a media buyer. For a video, list scenes in order with start and "
          "end as mm:ss from the start of the file, what is shown, and any on-screen text verbatim; give when "
          "the product is first shown and any call to action. For an image, give one scene 00:00-00:00 and "
          "describe the layout, people, objects, background and all visible text verbatim. Do not guess "
          "brand claims that are not visible.")


def needs_media(req: dict) -> bool:
    return bool(NEEDS.search(req["question"]))


def load_descriptions() -> dict:
    return json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}


def describe(path: str, api_key: str) -> dict:
    """One call per ad creative. A carousel (several paths, one per line) is sent as one call."""
    paths = [p.strip() for p in path.splitlines() if p.strip()]
    parts = []
    for p in paths:
        f = DATASET / p
        mime = MIME.get(f.suffix.lower())
        if mime is None or not f.exists():
            return {"error": f"unsupported or missing media: {p}"}
        parts.append({"inline_data": {"mime_type": mime, "data": base64.b64encode(f.read_bytes()).decode("ascii")}})
    prompt = PROMPT if len(parts) == 1 else (PROMPT + f" This is a carousel of {len(parts)} cards in order: "
                                             "give one scene per card, with start and end both '00:00', and start "
                                             "each description with 'Card N:'.")
    return generate_json(prompt, api_key=api_key, schema=SCHEMA, purpose="describe_media",
                         extra_parts=parts, max_output_tokens=4096,
                         validate=lambda r: isinstance(r, dict) and bool(r.get("scenes")))


def media_for(data: Data, reqs: list[dict], plans: dict[str, list[dict]]) -> set[str]:
    files = set()
    for r in reqs:
        if not needs_media(r):
            continue
        for a in plans.get(r["case_id"], []):
            p = data.ads.get(a["ad_variant_id"], {}).get("media_path")
            if p:
                files.add(p)
    return files
