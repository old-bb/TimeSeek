# -*- coding: utf-8 -*-
"""Index a local video through the same pipeline as the HTTP upload.

Usage:
    python -m scripts.index_video --file samples/local/demo.mp4 --alias demo
    python -m scripts.index_video --file samples/local/lecture_main.mp4 --alias lecture_main --title "模型评估、过拟合与正则化"

Writes the alias -> video/rev mapping into data/videos.json (evaluation reads it).
An existing alias pointing to a different file is never overwritten silently
unless --replace is given.
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.config import load_settings  # noqa: E402
from app.container import ServiceContainer  # noqa: E402
from app.db import now_iso  # noqa: E402
from app.errors import AppError  # noqa: E402
from app.services.uploads import sha256_file  # noqa: E402


def _videos_json_path(settings) -> Path:
    return settings.data_path / "videos.json"


def load_videos_json(path: Path) -> dict:
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("videos"), dict):
                return data
        except (OSError, ValueError):
            pass
    return {"updated_at": None, "videos": {}}


def main(argv=None) -> int:
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--file", required=True, help="local MP4 path")
    ap.add_argument("--alias", required=True, help="short alias used by questions.jsonl")
    ap.add_argument("--title", default=None, help="display title (default: file name)")
    ap.add_argument("--replace", action="store_true", help="allow replacing an alias that points to another video")
    ap.add_argument("--timeout", type=int, default=2400, help="seconds to wait for the job")
    ap.add_argument("--root", default=str(ROOT))
    args = ap.parse_args(argv)

    src = Path(args.file)
    if not src.is_absolute():
        src = (Path.cwd() / src).resolve() if (Path.cwd() / src).exists() else (ROOT / src).resolve()
    if not src.exists():
        print(f"文件不存在: {src}")
        return 2
    settings = load_settings(root=Path(args.root).resolve())
    vpath = _videos_json_path(settings)
    vdata = load_videos_json(vpath)
    alias = args.alias.strip()
    if not alias:
        print("alias 不能为空")
        return 2
    sha = sha256_file(src)
    existing_alias = vdata["videos"].get(alias)
    if existing_alias and existing_alias.get("sha256") != sha and not args.replace:
        print(f"别名 {alias!r} 已指向另一个视频（sha256 {str(existing_alias.get('sha256'))[:12]}…）。如确需替换请加 --replace。")
        return 2

    container = ServiceContainer(settings, run_worker=True)
    container.start()
    try:
        code, payload = container.uploads.accept_path(src, name=args.title or src.name)
        video_id = payload["video_id"]
        job_id = payload["job_id"]
        print(f"register: http-equivalent status={code} cache_hit={payload['cache_hit']} video_id={video_id} job_id={job_id}")

        job = container.db.get_job(job_id)
        if job and job["state"] in ("failed", "interrupted"):
            print(f"上次任务状态为 {job['state']}，创建重试任务…")
            payload = container.uploads.retry(video_id)
            job_id = payload["job_id"]
            job = container.db.get_job(job_id)

        deadline = time.time() + args.timeout
        last_state = None
        last_stage = None
        while time.time() < deadline:
            job = container.db.get_job(job_id)
            if job is None:
                print("任务不存在")
                return 1
            if (job["state"], job["stage"]) != (last_state, last_stage):
                last_state, last_stage = job["state"], job["stage"]
                print(f"  job {job_id[:8]}… state={job['state']} stage={job['stage']} elapsed={job['elapsed_ms']}ms")
            if job["state"] in ("ready", "failed", "interrupted"):
                break
            time.sleep(1.0)
        else:
            print("等待任务超时；服务/任务可能仍在后台处理。")
            return 1

        if job["state"] != "ready":
            print(f"解析失败（{job['state']}）：code={job.get('error_code')} message={job.get('error_message')}")
            if job.get("warnings"):
                print("warnings:", "; ".join(job["warnings"]))
            return 1

        video = container.db.get_video(video_id)
        rev = video["active_rev"]
        rev_row = container.db.get_revision(video_id, rev)
        manifest_path = settings.videos_path / video_id / rev / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
        try:
            file_rel = str(src.resolve().relative_to(ROOT.resolve()))
        except ValueError:
            file_rel = str(src.resolve())
        entry = {
            "video_id": video_id,
            "rev": rev,
            "sha256": sha,
            "file": file_rel,
            "name": video["name"],
            "duration_ms": int(video["duration_ms"]),
            "channels": rev_row["channels"] if rev_row else manifest.get("channels", []),
            "config_hash": manifest.get("config_hash"),
            "indexed_at": now_iso(),
        }
        vdata["videos"][alias] = entry
        vdata["updated_at"] = now_iso()
        vpath.write_text(json.dumps(vdata, ensure_ascii=False, indent=2), encoding="utf-8")
        counts = manifest.get("counts", {})
        print(f"READY alias={alias} video_id={video_id} rev={rev} duration={video['duration_ms']}ms channels={entry['channels']}")
        print(f"counts: {json.dumps(counts, ensure_ascii=False)}")
        print(f"timings_ms: {json.dumps(manifest.get('timings_ms', {}), ensure_ascii=False)}")
        if job.get("warnings"):
            print("warnings:", "; ".join(job["warnings"]))
        print(f"alias mapping written: {vpath}")
        return 0
    except AppError as exc:
        print(f"ERROR [{exc.code}] {exc.message}")
        return 1
    finally:
        container.stop()


if __name__ == "__main__":
    raise SystemExit(main())
