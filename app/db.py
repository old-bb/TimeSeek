# -*- coding: utf-8 -*-
"""SQLite persistence.

One short-lived connection per operation (WAL, busy_timeout) keeps the HTTP
threadpool and the single worker thread out of each other's way. All public
functions return plain dicts; binary payloads such as vectors/frames live in
the per-revision directory and are referenced by relative path.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

SCHEMA = """
CREATE TABLE IF NOT EXISTS videos (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  sha256 TEXT NOT NULL UNIQUE,
  duration_ms INTEGER NOT NULL,
  source_rel TEXT NOT NULL,
  active_rev TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS jobs (
  id TEXT PRIMARY KEY,
  video_id TEXT NOT NULL,
  rev TEXT NOT NULL,
  state TEXT NOT NULL,
  stage TEXT,
  elapsed_ms INTEGER NOT NULL DEFAULT 0,
  error_code TEXT,
  error_message TEXT,
  warnings TEXT NOT NULL DEFAULT '[]',
  retryable INTEGER NOT NULL DEFAULT 0,
  config_hash TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_jobs_video ON jobs(video_id, created_at);
CREATE TABLE IF NOT EXISTS revisions (
  video_id TEXT NOT NULL,
  rev TEXT NOT NULL,
  config_hash TEXT NOT NULL,
  manifest_rel TEXT NOT NULL,
  channels_json TEXT NOT NULL DEFAULT '[]',
  created_at TEXT NOT NULL,
  PRIMARY KEY (video_id, rev)
);
CREATE TABLE IF NOT EXISTS units (
  video_id TEXT NOT NULL,
  rev TEXT NOT NULL,
  unit_id TEXT NOT NULL,
  kind TEXT NOT NULL,
  start_ms INTEGER NOT NULL,
  end_ms INTEGER NOT NULL,
  text TEXT NOT NULL,
  norm_text TEXT NOT NULL,
  frame_id TEXT,
  row_no INTEGER NOT NULL DEFAULT -1,
  PRIMARY KEY (video_id, rev, unit_id)
);
CREATE INDEX IF NOT EXISTS idx_units_time ON units(video_id, rev, kind, start_ms);
CREATE TABLE IF NOT EXISTS frames (
  video_id TEXT NOT NULL,
  rev TEXT NOT NULL,
  frame_id TEXT NOT NULL,
  pts_ms INTEGER NOT NULL,
  end_ms INTEGER NOT NULL,
  image_rel TEXT NOT NULL,
  lines_json TEXT NOT NULL DEFAULT '{}',
  ocr_text TEXT,
  PRIMARY KEY (video_id, rev, frame_id)
);
CREATE INDEX IF NOT EXISTS idx_frames_time ON frames(video_id, rev, pts_ms);
CREATE TABLE IF NOT EXISTS windows (
  video_id TEXT NOT NULL,
  rev TEXT NOT NULL,
  window_id TEXT NOT NULL,
  start_ms INTEGER NOT NULL,
  end_ms INTEGER NOT NULL,
  unit_ids_json TEXT NOT NULL DEFAULT '[]',
  PRIMARY KEY (video_id, rev, window_id)
);
CREATE INDEX IF NOT EXISTS idx_windows_time ON windows(video_id, rev, start_ms);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Database:
    def __init__(self, path: str | Path):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.init()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=15000")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    @contextmanager
    def session(self) -> Iterator[sqlite3.Connection]:
        conn = self._connect()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init(self) -> None:
        with self.session() as conn:
            conn.executescript(SCHEMA)

    # ---------------- videos ----------------
    def insert_video(self, *, id: str, name: str, sha256: str, duration_ms: int, source_rel: str, created_at: str | None = None) -> dict:
        created_at = created_at or now_iso()
        with self.session() as conn:
            conn.execute(
                "INSERT INTO videos(id,name,sha256,duration_ms,source_rel,active_rev,created_at) VALUES(?,?,?,?,?,NULL,?)",
                (id, name, sha256, int(duration_ms), source_rel, created_at),
            )
        return self.get_video(id)  # type: ignore[return-value]

    def get_video(self, video_id: str) -> dict | None:
        with self.session() as conn:
            row = conn.execute("SELECT * FROM videos WHERE id=?", (video_id,)).fetchone()
        return dict(row) if row else None

    def get_video_by_sha(self, sha256: str) -> dict | None:
        with self.session() as conn:
            row = conn.execute("SELECT * FROM videos WHERE sha256=?", (sha256,)).fetchone()
        return dict(row) if row else None

    def list_videos(self) -> list[dict]:
        with self.session() as conn:
            rows = conn.execute("SELECT * FROM videos ORDER BY created_at DESC, rowid DESC").fetchall()
        return [dict(r) for r in rows]

    def set_active_rev(self, video_id: str, rev: str) -> None:
        with self.session() as conn:
            conn.execute("UPDATE videos SET active_rev=? WHERE id=?", (rev, video_id))

    # ---------------- jobs ----------------
    def insert_job(self, *, id: str, video_id: str, rev: str, state: str, stage: str | None, config_hash: str, warnings: list[str] | None = None) -> dict:
        ts = now_iso()
        with self.session() as conn:
            conn.execute(
                "INSERT INTO jobs(id,video_id,rev,state,stage,elapsed_ms,error_code,warnings,retryable,config_hash,created_at,updated_at) "
                "VALUES(?,?,?,?,?,0,NULL,?,0,?,?,?)",
                (id, video_id, rev, state, stage, json.dumps(warnings or [], ensure_ascii=False), config_hash, ts, ts),
            )
        return self.get_job(id)  # type: ignore[return-value]

    def get_job(self, job_id: str) -> dict | None:
        with self.session() as conn:
            row = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        try:
            d["warnings"] = json.loads(d.get("warnings") or "[]")
        except ValueError:
            d["warnings"] = []
        d["retryable"] = bool(d.get("retryable"))
        return d

    def latest_job(self, video_id: str) -> dict | None:
        with self.session() as conn:
            row = conn.execute(
                "SELECT * FROM jobs WHERE video_id=? ORDER BY created_at DESC, rowid DESC LIMIT 1", (video_id,)
            ).fetchone()
        if not row:
            return None
        d = dict(row)
        try:
            d["warnings"] = json.loads(d.get("warnings") or "[]")
        except ValueError:
            d["warnings"] = []
        d["retryable"] = bool(d.get("retryable"))
        return d

    def update_job(self, job_id: str, **fields: Any) -> None:
        if not fields:
            return
        allowed = {"state", "stage", "elapsed_ms", "error_code", "error_message", "warnings", "retryable", "config_hash", "updated_at"}
        sets: list[str] = []
        vals: list[Any] = []
        for k, v in fields.items():
            if k not in allowed:
                raise ValueError(f"cannot update job field {k}")
            if k == "warnings" and not isinstance(v, str):
                v = json.dumps(v or [], ensure_ascii=False)
            if k == "retryable":
                v = int(bool(v))
            sets.append(f"{k}=?")
            vals.append(v)
        if "updated_at" not in fields:
            sets.append("updated_at=?")
            vals.append(now_iso())
        vals.append(job_id)
        with self.session() as conn:
            conn.execute(f"UPDATE jobs SET {', '.join(sets)} WHERE id=?", vals)

    def jobs_in_states(self, states: list[str] | tuple[str, ...]) -> list[dict]:
        marks = ",".join("?" for _ in states)
        with self.session() as conn:
            rows = conn.execute(f"SELECT * FROM jobs WHERE state IN ({marks}) ORDER BY created_at, rowid", tuple(states)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["warnings"] = json.loads(d.get("warnings") or "[]")
            d["retryable"] = bool(d.get("retryable"))
            out.append(d)
        return out

    def active_job(self, video_id: str) -> dict | None:
        with self.session() as conn:
            row = conn.execute(
                "SELECT * FROM jobs WHERE video_id=? AND state IN ('queued','processing') ORDER BY created_at DESC, rowid DESC LIMIT 1",
                (video_id,),
            ).fetchone()
        if not row:
            return None
        d = dict(row)
        d["warnings"] = json.loads(d.get("warnings") or "[]")
        d["retryable"] = bool(d.get("retryable"))
        return d

    # ---------------- revisions ----------------
    def get_revision(self, video_id: str, rev: str) -> dict | None:
        with self.session() as conn:
            row = conn.execute("SELECT * FROM revisions WHERE video_id=? AND rev=?", (video_id, rev)).fetchone()
        if not row:
            return None
        d = dict(row)
        try:
            d["channels"] = json.loads(d.get("channels_json") or "[]")
        except ValueError:
            d["channels"] = []
        return d

    def list_revisions(self, video_id: str) -> list[dict]:
        with self.session() as conn:
            rows = conn.execute("SELECT * FROM revisions WHERE video_id=? ORDER BY rev", (video_id,)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["channels"] = json.loads(d.get("channels_json") or "[]")
            out.append(d)
        return out

    def next_rev(self, video_id: str) -> str:
        nums = [0]
        with self.session() as conn:
            for table in ("revisions", "jobs"):
                rows = conn.execute(f"SELECT rev FROM {table} WHERE video_id=?", (video_id,)).fetchall()
                for r in rows:
                    try:
                        nums.append(int(str(r["rev"]).lstrip("r")))
                    except ValueError:
                        pass
        return f"r{max(nums) + 1}"

    # ---------------- index payload ----------------
    def publish_revision(
        self,
        *,
        video_id: str,
        rev: str,
        config_hash: str,
        manifest_rel: str,
        channels: list[str],
        units: list[dict],
        frames: list[dict],
        windows: list[dict],
        job_id: str,
        elapsed_ms: int,
        warnings: list[str],
    ) -> None:
        """Atomically publish a revision and mark its job ready."""
        ts = now_iso()
        with self.session() as conn:
            conn.execute("DELETE FROM units WHERE video_id=? AND rev=?", (video_id, rev))
            conn.execute("DELETE FROM frames WHERE video_id=? AND rev=?", (video_id, rev))
            conn.execute("DELETE FROM windows WHERE video_id=? AND rev=?", (video_id, rev))
            conn.executemany(
                "INSERT INTO units(video_id,rev,unit_id,kind,start_ms,end_ms,text,norm_text,frame_id,row_no) VALUES(?,?,?,?,?,?,?,?,?,?)",
                [
                    (video_id, rev, u["unit_id"], u["kind"], int(u["start_ms"]), int(u["end_ms"]), u["text"], u["norm_text"], u.get("frame_id"), int(u.get("row_no", -1)))
                    for u in units
                ],
            )
            conn.executemany(
                "INSERT INTO frames(video_id,rev,frame_id,pts_ms,end_ms,image_rel,lines_json,ocr_text) VALUES(?,?,?,?,?,?,?,?)",
                [
                    (
                        video_id,
                        rev,
                        f["frame_id"],
                        int(f["pts_ms"]),
                        int(f["end_ms"]),
                        f["image_rel"],
                        json.dumps(f.get("lines_doc") or {}, ensure_ascii=False),
                        f.get("ocr_text", f.get("text")),
                    )
                    for f in frames
                ],
            )
            conn.executemany(
                "INSERT INTO windows(video_id,rev,window_id,start_ms,end_ms,unit_ids_json) VALUES(?,?,?,?,?,?)",
                [
                    (video_id, rev, w["window_id"], int(w["start_ms"]), int(w["end_ms"]), json.dumps(w.get("unit_ids", []), ensure_ascii=False))
                    for w in windows
                ],
            )
            conn.execute(
                "INSERT INTO revisions(video_id,rev,config_hash,manifest_rel,channels_json,created_at) VALUES(?,?,?,?,?,?) "
                "ON CONFLICT(video_id,rev) DO UPDATE SET config_hash=excluded.config_hash, manifest_rel=excluded.manifest_rel, "
                "channels_json=excluded.channels_json, created_at=excluded.created_at",
                (video_id, rev, config_hash, manifest_rel, json.dumps(channels), ts),
            )
            conn.execute("UPDATE videos SET active_rev=? WHERE id=?", (rev, video_id))
            conn.execute(
                "UPDATE jobs SET state='ready', stage='index', elapsed_ms=?, error_code=NULL, error_message=NULL, warnings=?, retryable=0, updated_at=? WHERE id=?",
                (int(elapsed_ms), json.dumps(warnings, ensure_ascii=False), ts, job_id),
            )

    def get_units(self, video_id: str, rev: str, kind: str | None = None) -> list[dict]:
        with self.session() as conn:
            if kind:
                rows = conn.execute(
                    "SELECT unit_id,kind,start_ms,end_ms,text,norm_text,frame_id,row_no FROM units WHERE video_id=? AND rev=? AND kind=? ORDER BY start_ms, unit_id",
                    (video_id, rev, kind),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT unit_id,kind,start_ms,end_ms,text,norm_text,frame_id,row_no FROM units WHERE video_id=? AND rev=? ORDER BY start_ms, unit_id",
                    (video_id, rev),
                ).fetchall()
        return [dict(r) for r in rows]

    def get_frames(self, video_id: str, rev: str) -> list[dict]:
        with self.session() as conn:
            rows = conn.execute(
                "SELECT frame_id,pts_ms,end_ms,image_rel,lines_json,ocr_text FROM frames WHERE video_id=? AND rev=? ORDER BY pts_ms, frame_id",
                (video_id, rev),
            ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            try:
                d["lines_doc"] = json.loads(d.pop("lines_json") or "{}")
            except ValueError:
                d["lines_doc"] = {}
            d["text"] = d.pop("ocr_text")
            out.append(d)
        return out

    def get_frame(self, video_id: str, rev: str, frame_id: str) -> dict | None:
        with self.session() as conn:
            row = conn.execute(
                "SELECT frame_id,pts_ms,end_ms,image_rel,lines_json,ocr_text FROM frames WHERE video_id=? AND rev=? AND frame_id=?",
                (video_id, rev, frame_id),
            ).fetchone()
        return dict(row) if row else None

    def get_windows(self, video_id: str, rev: str) -> list[dict]:
        with self.session() as conn:
            rows = conn.execute(
                "SELECT window_id,start_ms,end_ms,unit_ids_json FROM windows WHERE video_id=? AND rev=? ORDER BY start_ms, window_id",
                (video_id, rev),
            ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["unit_ids"] = json.loads(d.pop("unit_ids_json") or "[]")
            out.append(d)
        return out

    def delete_video(self, video_id: str) -> None:  # pragma: no cover - maintenance helper
        with self.session() as conn:
            for table in ("units", "frames", "windows", "revisions", "jobs", "videos"):
                conn.execute(f"DELETE FROM {table} WHERE {'id' if table == 'videos' else 'video_id'}=?", (video_id,))
