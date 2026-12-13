"""One-time media index: local video frames (ffmpeg) + one vision call per media file.

The per-request agent never looks at pixels. It reads the text this script writes to
code/media_index/media_catalog.json. A file is re-indexed only when its bytes, the prompt
version or the vision model change, so re-runs are free.

Usage (from the repository root):
    .venv/bin/python code/tools/media_prep.py --frames-only        # local step only, no API
    .venv/bin/python code/tools/media_prep.py --only starbucks --limit 2
    .venv/bin/python code/tools/media_prep.py                      # index everything not yet indexed
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sqlite3
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config  # noqa: E402
from llm import LLM  # noqa: E402

PROMPT_VERSION = {"image": "vision_image_v1", "video": "vision_video_v1"}
FRAME_STEP_S = 2.0  # safety-net grid between segment midpoints
MIN_GAP_S = 0.4  # drop grid frames this close to a kept frame
MAX_FRAMES = 40
IMAGE_KEYS = {
    "summary", "on_screen_text", "products", "people", "setting", "brand_elements",
    "call_to_action", "offer_or_price", "composition", "notable_details",
}
VIDEO_KEYS = {"summary", "frames", "scene_changes_at", "captions_or_sound_labels", "notable_details"}


# ---------------------------------------------------------------- inventory (local, no API)

def referenced_media(dataset: Path) -> dict[str, list[str]]:
    """Every media file on disk or named by an ad, mapped to the ads that use it.

    `ads.media_path` can hold several newline-separated paths (carousel ads).
    """
    files: dict[str, list[str]] = {}
    con = sqlite3.connect(dataset / "ads.sqlite")
    for ad_id, media_path in con.execute("select ad_id, media_path from ads"):
        for part in (media_path or "").splitlines():
            part = part.strip()
            if part:
                files.setdefault(part, []).append(ad_id)
    for path in sorted((dataset / "media").rglob("*")):
        if path.is_file():
            files.setdefault(path.relative_to(dataset).as_posix(), [])
    return files


def segment_bounds(dataset: Path) -> dict[str, set[tuple[int, int]]]:
    """Video file -> every (start_ms, end_ms) segment reported for any delivery of it."""
    con = sqlite3.connect(dataset / "video_segment_metrics.sqlite")
    con.execute("attach database ? as d", (str(dataset / "delivery_report.sqlite"),))
    con.execute("attach database ? as a", (str(dataset / "ads.sqlite"),))
    rows = con.execute(
        """select ad.media_path, s.segment_start_ms, s.segment_end_ms
           from video_segment_metrics s
           join d.delivery_report dr on dr.delivery_id = s.delivery_id
           join a.ads ad on ad.ad_id = dr.ad_id"""
    )
    out: dict[str, set[tuple[int, int]]] = {}
    for media_path, start, end in rows:
        for part in (media_path or "").splitlines():
            if part.strip().endswith(".mp4"):
                out.setdefault(part.strip(), set()).add((int(start), int(end)))
    return out


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def probe_video(path: Path) -> dict[str, Any]:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height:format=duration", "-of", "json", str(path)],
        check=True, capture_output=True, text=True,
    )
    data = json.loads(out.stdout)
    stream = (data.get("streams") or [{}])[0]
    return {
        "width": stream.get("width"),
        "height": stream.get("height"),
        "duration_s": round(float(data["format"]["duration"]), 3),
    }


def frame_times(duration: float, segments: set[tuple[int, int]]) -> list[float]:
    """Segment midpoints first (they line up with the reported metrics), then a 2 s grid."""
    last = max(0.0, duration - 0.15)
    mids = sorted({round(min((s + e) / 2000.0, last), 2) for s, e in segments})
    grid = [round(t, 2) for t in _frange(0.25, last, FRAME_STEP_S)] + [round(last, 2)]
    kept = list(mids)
    for t in grid:
        if all(abs(t - k) >= MIN_GAP_S for k in kept):
            kept.append(t)
    kept.sort()
    while len(kept) > MAX_FRAMES:  # thin grid frames (never midpoints) evenly
        grid_only = [t for t in kept if t not in mids]
        if not grid_only:
            break
        kept.remove(grid_only[len(grid_only) // 2])
    return kept


def _frange(start: float, stop: float, step: float):
    t = start
    while t <= stop:
        yield t
        t += step


def extract_frames(video: Path, rel: str, times: list[float]) -> list[tuple[float, Path]]:
    out_dir = config.CACHE_DIR / "frames" / rel.replace("/", "__")
    out_dir.mkdir(parents=True, exist_ok=True)
    frames = []
    for t in times:
        target = out_dir / f"{int(round(t * 1000)):06d}ms.jpg"
        if not target.exists():
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(video),
                 "-frames:v", "1", "-q:v", "3", str(target)],
                check=True,
            )
        frames.append((t, target))
    return frames


# ---------------------------------------------------------------- vision (one call per file)

def data_url(path: Path) -> str:
    return "data:image/jpeg;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def describe_image(llm: LLM, rel: str, path: Path, use_cache: bool) -> tuple[dict, Any]:
    system = (config.PROMPTS_DIR / f"{PROMPT_VERSION['image']}.md").read_text(encoding="utf-8")
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": [
            {"type": "text", "text": f"Ad image file: {Path(rel).name}. Return the json described in your instructions."},
            {"type": "image_url", "image_url": {"url": data_url(path)}},
        ]},
    ]
    result = llm.chat(messages, purpose="media_index:image", json_mode=True, max_tokens=1500,
                      use_cache=use_cache, extra_log={"media": rel})
    return result.json(), result


def describe_video(llm: LLM, rel: str, duration: float, frames: list[tuple[float, Path]],
                   use_cache: bool) -> tuple[dict, Any]:
    system = (config.PROMPTS_DIR / f"{PROMPT_VERSION['video']}.md").read_text(encoding="utf-8")
    content: list[dict[str, Any]] = [{
        "type": "text",
        "text": (f"Video ad file: {Path(rel).name}. Duration {duration:.1f} s. "
                 f"{len(frames)} frames follow, each preceded by its timestamp."),
    }]
    for t, frame in frames:
        content.append({"type": "text", "text": f"Frame at t={t:.2f} s:"})
        content.append({"type": "image_url", "image_url": {"url": data_url(frame)}})
    content.append({"type": "text", "text": "Return the json described in your instructions."})
    messages = [{"role": "system", "content": system}, {"role": "user", "content": content}]
    result = llm.chat(messages, purpose="media_index:video", json_mode=True, max_tokens=8000,
                      use_cache=use_cache, extra_log={"media": rel, "frames": len(frames)})
    return result.json(), result


def check_description(kind: str, desc: dict, times: list[float] | None) -> list[str]:
    """Problems with a description. Empty list means it is usable."""
    problems = []
    required = IMAGE_KEYS if kind == "image" else VIDEO_KEYS
    missing = sorted(required - set(desc))
    if missing:
        problems.append(f"missing keys: {missing}")
    if kind == "video" and times is not None:
        got = [f.get("t") for f in desc.get("frames", []) if isinstance(f, dict)]
        if len(got) != len(times):
            problems.append(f"frames: expected {len(times)}, got {len(got)}")
        elif any(not isinstance(g, (int, float)) or abs(g - t) > 0.06 for g, t in zip(got, times)):
            problems.append("frame timestamps do not match the frames sent")
    return problems


# ---------------------------------------------------------------- catalog

def load_catalog() -> dict[str, Any]:
    if config.MEDIA_INDEX_PATH.exists():
        return json.loads(config.MEDIA_INDEX_PATH.read_text(encoding="utf-8"))
    return {"meta": {}, "files": {}}


def save_catalog(catalog: dict[str, Any]) -> None:
    files = catalog["files"]
    catalog["meta"] = {
        "built_by": "code/tools/media_prep.py",
        "vision_model": config.VISION_MODEL,
        "prompt_versions": PROMPT_VERSION,
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "files": len(files),
        "indexed_ok": sum(1 for f in files.values() if f.get("status") == "ok"),
        "note": "Generated by the vision model. Never edit by hand.",
    }
    config.MEDIA_INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = config.MEDIA_INDEX_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(catalog, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(config.MEDIA_INDEX_PATH)


def is_current(entry: dict | None, sha: str, kind: str) -> bool:
    return bool(
        entry
        and entry.get("status") == "ok"
        and entry.get("sha256") == sha
        and entry.get("prompt_version") == PROMPT_VERSION[kind]
        and entry.get("model") == config.VISION_MODEL
    )


def index_one(llm: LLM, rel: str, ads: list[str], segs: set[tuple[int, int]],
              force: bool, frames_only: bool, existing: dict | None) -> dict[str, Any]:
    path = config.DATASET_DIR / rel
    kind = "video" if rel.lower().endswith(".mp4") else "image"
    sha = sha256_file(path)
    entry: dict[str, Any] = {"kind": kind, "sha256": sha, "ads": sorted(set(ads))}
    times = None
    frames: list[tuple[float, Path]] = []
    if kind == "video":
        entry.update(probe_video(path))
        entry["segments_ms"] = sorted(segs)
        times = frame_times(entry["duration_s"], segs)
        frames = extract_frames(path, rel, times)
        entry["frame_times_s"] = times
    if frames_only:
        return {**(existing or {}), **entry}
    if not force and is_current(existing, sha, kind):
        return existing  # already indexed with this prompt and model

    started = time.monotonic()
    desc, result, problems = None, None, ["not attempted"]
    for attempt in (1, 2):  # second attempt bypasses the response cache
        try:
            if kind == "image":
                desc, result = describe_image(llm, rel, path, use_cache=(attempt == 1))
            else:
                desc, result = describe_video(llm, rel, entry["duration_s"], frames, use_cache=(attempt == 1))
            problems = check_description(kind, desc, times)
        except (json.JSONDecodeError, RuntimeError) as exc:
            problems = [f"{type(exc).__name__}: {exc}"]
        if not problems:
            break
    entry.update({
        "status": "ok" if not problems else "error",
        "problems": problems,
        "description": desc,
        "model": config.VISION_MODEL,
        "prompt_version": PROMPT_VERSION[kind],
        "indexed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "seconds": round(time.monotonic() - started, 2),
        "usage": (result.usage if result else None),
    })
    return entry


def catalog_is_complete() -> bool:
    """True when every media file on disk is indexed with the current prompt and model."""
    catalog = load_catalog()
    for rel in referenced_media(config.DATASET_DIR):
        entry = catalog["files"].get(rel)
        kind = "video" if rel.lower().endswith(".mp4") else "image"
        if not entry or entry.get("status") != "ok" or entry.get("prompt_version") != PROMPT_VERSION[kind] \
                or entry.get("model") != config.VISION_MODEL:
            return False
    return True


def build_catalog(only: str | None = None, limit: int | None = None, workers: int = 8,
                  force: bool = False, frames_only: bool = False, verbose: bool = True) -> dict[str, int]:
    """Index media files not yet indexed (or all with force). Returns counts by status."""
    dataset = config.DATASET_DIR
    media = referenced_media(dataset)
    segs = segment_bounds(dataset)
    todo = sorted(media)
    if only:
        todo = [p for p in todo if only in p]
    if limit:
        todo = todo[:limit]

    catalog = load_catalog()
    lock = threading.Lock()
    llm = LLM(config.VISION_MODEL, usage_log=config.CACHE_DIR / "usage" / "media_index.jsonl")
    started = time.monotonic()
    counts = {"ok": 0, "error": 0}
    if verbose:
        print(f"{len(todo)} media files ({sum(p.endswith('.mp4') for p in todo)} videos); "
              f"{'frames only' if frames_only else 'model ' + config.VISION_MODEL}")

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = {
            pool.submit(index_one, llm, rel, media[rel], segs.get(rel, set()), force,
                        frames_only, catalog["files"].get(rel)): rel
            for rel in todo
        }
        for fut in as_completed(futures):
            rel = futures[fut]
            try:
                entry = fut.result()
            except Exception as exc:  # keep going; record the failure in the catalog
                entry = {**(catalog["files"].get(rel) or {}), "status": "error", "problems": [repr(exc)]}
            status = entry.get("status", "frames")
            counts[status] = counts.get(status, 0) + 1
            with lock:
                catalog["files"][rel] = entry
                save_catalog(catalog)
            if verbose:
                extra = f"{len(entry.get('frame_times_s', []))} frames" if entry.get("kind") == "video" else ""
                print(f"  [{status}] {rel} {extra} {'; '.join(entry.get('problems') or [])}")

    if verbose:
        print(f"done in {time.monotonic() - started:.1f} s: {counts}. Catalog: {config.MEDIA_INDEX_PATH}")
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--frames-only", action="store_true", help="extract video frames only; no API calls")
    parser.add_argument("--only", help="index only paths containing this text")
    parser.add_argument("--limit", type=int, help="index at most this many files")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--force", action="store_true", help="re-index even if already current")
    args = parser.parse_args()
    counts = build_catalog(args.only, args.limit, args.workers, args.force, args.frames_only)
    return 0 if counts.get("error", 0) == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
