# -*- coding: utf-8 -*-
"""End-to-end acceptance check over real HTTP (starts/stops its own uvicorn twice).

It uploads a NEW video through the real upload API, waits for the real pipeline
(ASR + OCR + BGE), checks evidence/timeline/frames/media Range, then restarts the
server to prove persistence and offline reuse.

Usage:
    python -m scripts.e2e_check                 # default port 8010, uploads samples/local/new_demo.mp4
    python -m scripts.e2e_check --port 8010 --query "知识蒸馏"
Reports: reports/e2e/e2e_<timestamp>.json (+ server logs)
"""
from __future__ import annotations

import argparse
import io
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import httpx  # noqa: E402


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Checker:
    def __init__(self):
        self.results: list[dict] = []

    def record(self, name: str, ok: bool, detail: str = "", required: bool = True) -> bool:
        self.results.append({"name": name, "ok": bool(ok), "detail": detail, "required": required})
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""), flush=True)
        return bool(ok)

    @property
    def failed_required(self) -> list[dict]:
        return [r for r in self.results if r["required"] and not r["ok"]]


def start_server(port: int, log_path: Path) -> subprocess.Popen:
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log = open(log_path, "a", encoding="utf-8")
    log.write(f"\n===== start {now()} =====\n")
    log.flush()
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=str(ROOT), env=env, stdout=log, stderr=subprocess.STDOUT,
    )
    return proc


def stop_server(proc: subprocess.Popen, timeout: float = 15.0) -> None:
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)


def wait_health(client: httpx.Client, timeout: float = 180.0) -> dict | None:
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        try:
            r = client.get("/api/health", timeout=5.0)
            if r.status_code == 200:
                return r.json()
            last = r.text[:200]
        except Exception as exc:  # noqa: BLE001
            last = f"{type(exc).__name__}: {exc}"
        time.sleep(1.0)
    print("health wait failed:", last)
    return None


def main(argv=None) -> int:
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", type=int, default=8010)
    ap.add_argument("--upload", default=str(ROOT / "samples" / "local" / "new_demo.mp4"))
    ap.add_argument("--query", default="知识蒸馏")
    ap.add_argument("--query2", default="剪枝与量化")
    ap.add_argument("--skip-upload", action="store_true")
    ap.add_argument("--timeout", type=float, default=900.0)
    args = ap.parse_args(argv)

    base = f"http://127.0.0.1:{args.port}"
    out_dir = ROOT / "reports" / "e2e"
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = out_dir / f"server_{stamp}.log"
    chk = Checker()
    chk.record("端口空闲检查", not _port_busy(args.port), f"port={args.port}", required=True)
    if _port_busy(args.port):
        print("port already in use; abort")
        return 2

    client = httpx.Client(base_url=base, timeout=120.0)
    state: dict = {"started_at": now(), "base": base, "port": args.port}
    proc = start_server(args.port, log_path)
    try:
        health = wait_health(client, timeout=180)
        if not chk.record("服务启动 /api/health", health is not None, json.dumps(health, ensure_ascii=False) if health else "timeout"):
            return 1
        state["health"] = health
        chk.record("健康检查三项就绪", all(health.get(k) for k in ("asr_ready", "ocr_ready", "embed_ready")), str({k: health.get(k) for k in ("asr_ready", "ocr_ready", "embed_ready")}))
        chk.record("离线模式标记", health.get("offline") is True, f"offline={health.get('offline')}")

        # ---- frontend & docs ----
        r = client.get("/", timeout=30)
        is_html = "text/html" in r.headers.get("content-type", "")
        chk.record("前端首页由 FastAPI 托管", r.status_code == 200 and is_html and "<div id=\"app\"" in r.text.replace("'", '"'), f"status={r.status_code} ct={r.headers.get('content-type','')[:30]} len={len(r.text)}")
        r = client.get("/watch/abc", timeout=30)
        chk.record("history 路由 /watch/abc 回退 index.html", r.status_code == 200 and "text/html" in r.headers.get("content-type", ""), f"status={r.status_code}")
        r = client.get("/experiments", timeout=30)
        chk.record("history 路由 /experiments 回退 index.html", r.status_code == 200 and "text/html" in r.headers.get("content-type", ""), f"status={r.status_code}")
        r = client.get("/openapi.json", timeout=30)
        npaths = len(r.json().get("paths", {})) if r.status_code == 200 else 0
        chk.record("OpenAPI 可读且包含 10 条路径", r.status_code == 200 and npaths >= 10, f"paths={npaths}")

        # ---- library before ----
        r = client.get("/api/videos")
        lib = r.json().get("items", [])
        state["library_before"] = [{"id": v["id"], "name": v["name"], "state": v["latest_job"]["state"], "channels": v["channels"]} for v in lib]
        chk.record("视频库接口可读", r.status_code == 200, f"{len(lib)} 个视频；" + "; ".join(f"{v['name']}({v['latest_job']['state']})" for v in lib[:4]))
        state["experiments_before"] = client.get("/api/experiments/latest").json().get("state")

        uploaded = None
        if not args.skip_upload:
            up = Path(args.upload)
            if not up.exists():
                chk.record("待上传新视频存在", False, str(up))
                return 1
            data = up.read_bytes()
            t0 = time.perf_counter()
            r = client.post("/api/videos", files={"file": (up.name, data, "video/mp4")}, timeout=180)
            payload = r.json()
            chk.record("上传新视频（multipart）", r.status_code in (200, 202) and "video_id" in payload, f"status={r.status_code} {json.dumps(payload, ensure_ascii=False)}")
            if r.status_code not in (200, 202):
                return 1
            vid, jid = payload["video_id"], payload["job_id"]
            state["upload"] = {"video_id": vid, "job_id": jid, "cache_hit": payload.get("cache_hit"), "file": up.name, "size": len(data)}
            # poll job
            transitions: list[str] = []
            last = None
            job = None
            deadline = time.time() + args.timeout
            while time.time() < deadline:
                jr = client.get(f"/api/jobs/{jid}", timeout=30)
                if jr.status_code != 200:
                    chk.record("轮询任务状态", False, f"{jr.status_code} {jr.text[:120]}")
                    break
                job = jr.json()
                tag = f"{job['state']}/{job['stage']}"
                if tag != last:
                    transitions.append(tag)
                    last = tag
                    print(f"    job transition: {tag} elapsed={job['elapsed_ms']}ms warnings={job['warnings']}", flush=True)
                if job["state"] in ("ready", "failed", "interrupted"):
                    break
                time.sleep(1.0)
            state["job"] = job
            state["job"]["transitions"] = transitions
            elapsed = time.perf_counter() - t0
            chk.record("新视频真实解析完成（ASR→OCR→index）", bool(job and job["state"] == "ready"), f"{transitions}; total {elapsed:.1f}s; warnings={job.get('warnings') if job else None}")
            if not job or job["state"] != "ready":
                return 1
            # video detail + timeline
            v = client.get(f"/api/videos/{vid}").json()
            state["video"] = {"id": v["id"], "name": v["name"], "duration_ms": v["duration_ms"], "active_rev": v["active_rev"], "channels": v["channels"]}
            chk.record("视频详情：active_rev/channels", bool(v.get("active_rev")) and len(v["channels"]) >= 1, f"rev={v['active_rev']} channels={v['channels']} duration={v['duration_ms']}ms")
            tl = client.get(f"/api/videos/{vid}/timeline").json()
            state["timeline"] = {"utterances": len(tl["utterances"]), "frames": len(tl["frames"])}
            chk.record("时间轴含字幕与关键帧", len(tl["utterances"]) > 0 and len(tl["frames"]) > 0, f"utterances={len(tl['utterances'])} frames={len(tl['frames'])}")
            if tl["frames"]:
                fr = client.get(tl["frames"][0]["image_url"])
                chk.record("关键帧图片可回看", fr.status_code == 200 and fr.headers.get("content-type", "").startswith("image/jpeg"), f"{tl['frames'][0]['image_url']} status={fr.status_code} bytes={len(fr.content)}")
            # media range
            full = client.get(f"/api/videos/{vid}/media")
            chk.record("媒体完整读取", full.status_code == 200 and len(full.content) == len(data) and full.headers.get("accept-ranges") == "bytes", f"status={full.status_code} bytes={len(full.content)}")
            rr = client.get(f"/api/videos/{vid}/media", headers={"Range": "bytes=0-1023"})
            chk.record("媒体 Range 206", rr.status_code == 206 and len(rr.content) == 1024 and rr.headers.get("content-range", "").startswith("bytes 0-1023/"), f"status={rr.status_code} content-range={rr.headers.get('content-range')}")
            rr2 = client.get(f"/api/videos/{vid}/media", headers={"Range": "bytes=100000000-"})
            chk.record("非法 Range 返回 416", rr2.status_code == 416 and rr2.headers.get("content-range", "").startswith("bytes */"), f"status={rr2.status_code} content-range={rr2.headers.get('content-range')}")
            # searches
            searches = []
            for q in (args.query, args.query2):
                sr = client.post(f"/api/videos/{vid}/search", json={"query": q, "mode": "fusion", "top_k": 3}, timeout=120)
                sj = sr.json()
                searches.append({"query": q, "mode": "fusion", "status": sr.status_code, "body": sj})
                hits = sj.get("hits", [])
                detail = "; ".join(f"{h['window_id']} anchor={h['anchor_ms']}ms seek={h['seek_ms']}ms {h['source']} final={h['scores']['final']:.3f}" for h in hits[:3])
                chk.record(f"新视频语义检索：{q}", sr.status_code == 200 and len(hits) > 0, f"status={sj.get('status')} elapsed={sj.get('elapsed_ms')}ms hits: {detail}")
            state["searches"] = searches
            # search modes on the same video
            modes = {}
            for m in ("keyword", "asr", "ocr"):
                sr = client.post(f"/api/videos/{vid}/search", json={"query": args.query, "mode": m, "top_k": 3}, timeout=120)
                modes[m] = {"status": sr.status_code, "result": sr.json().get("status"), "n_hits": len(sr.json().get("hits", [])), "elapsed_ms": sr.json().get("elapsed_ms")}
            state["modes"] = modes
            chk.record("四模式均可调用", all(v["status"] == 200 for v in modes.values()), json.dumps(modes, ensure_ascii=False))
            # duplicate upload -> cache hit
            r2 = client.post("/api/videos", files={"file": (up.name, data, "video/mp4")}, timeout=180)
            p2 = r2.json()
            chk.record("重复上传命中缓存（cache_hit=true）", r2.status_code == 200 and p2.get("cache_hit") is True and p2.get("video_id") == vid, f"status={r2.status_code} {json.dumps(p2, ensure_ascii=False)}")
            uploaded = vid
        else:
            uploaded = next((v["id"] for v in lib if v["latest_job"]["state"] == "ready"), None)

        # ---- restart persistence ----
        stop_server(proc)
        proc = start_server(args.port, log_path)
        health2 = wait_health(client, timeout=180)
        chk.record("服务重启后健康检查", health2 is not None and all(health2.get(k) for k in ("asr_ready", "ocr_ready", "embed_ready")), json.dumps(health2, ensure_ascii=False) if health2 else "timeout")
        lib2 = client.get("/api/videos").json().get("items", [])
        state["library_after"] = [{"id": v["id"], "name": v["name"], "state": v["latest_job"]["state"], "active_rev": v["active_rev"]} for v in lib2]
        if uploaded:
            v2 = client.get(f"/api/videos/{uploaded}").json()
            chk.record("重启后已建库视频仍可读且就绪", v2["latest_job"]["state"] == "ready" and v2.get("active_rev") is not None, f"{v2['name']} rev={v2['active_rev']} channels={v2['channels']}")
            sr = client.post(f"/api/videos/{uploaded}/search", json={"query": args.query, "mode": "fusion", "top_k": 3}, timeout=120)
            sj = sr.json()
            chk.record("重启后检索复用旧索引", sr.status_code == 200 and len(sj.get("hits", [])) > 0, f"status={sj.get('status')} elapsed={sj.get('elapsed_ms')}ms top_anchor={sj.get('hits',[{}])[0].get('anchor_ms') if sj.get('hits') else None}")
            tl2 = client.get(f"/api/videos/{uploaded}/timeline")
            chk.record("重启后时间轴可读", tl2.status_code == 200 and len(tl2.json().get("utterances", [])) > 0, f"status={tl2.status_code}")
        exp = client.get("/api/experiments/latest").json()
        state["experiments_after"] = {"state": exp.get("state"), "run_id": exp.get("run_id"), "metrics": len(exp.get("metrics", [])), "trials": len(exp.get("trials", []))}
        chk.record("实验接口可读（记录当前状态）", exp.get("state") in ("empty", "ready"), json.dumps(state["experiments_after"], ensure_ascii=False), required=False)
    finally:
        stop_server(proc)
        client.close()

    ok = not chk.failed_required
    report = {
        "started_at": state.get("started_at"), "finished_at": now(), "base": base, "ok": ok,
        "passed": sum(1 for r in chk.results if r["ok"]), "failed_required": len(chk.failed_required),
        "checks": chk.results, "state": state, "server_log": str(log_path),
    }
    out = out_dir / f"e2e_{stamp}.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("-" * 60)
    print(f"E2E {'PASS' if ok else 'FAIL'}  passed={report['passed']}/{len(chk.results)} failed_required={report['failed_required']}")
    print(f"report: {out}")
    return 0 if ok else 1


def _port_busy(port: int) -> bool:
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


if __name__ == "__main__":
    raise SystemExit(main())
