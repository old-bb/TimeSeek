# -*- coding: utf-8 -*-
"""Single background worker consuming persistent jobs in FIFO order."""
from __future__ import annotations

import queue
import threading
import traceback
from typing import Any

from ..db import Database
from ..errors import AppError
from ..config import Settings


class JobQueue:
    def __init__(self, settings: Settings, db: Database, pipeline: Any):
        self.settings = settings
        self.db = db
        self.pipeline = pipeline
        self._q: queue.Queue = queue.Queue()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()

    def start(self) -> None:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._stop_event.clear()
            self._thread = threading.Thread(target=self._run, name="timeseek-worker", daemon=True)
            self._thread.start()

    def submit(self, job_id: str) -> None:
        self._q.put(job_id)

    def _run(self) -> None:
        while not self._stop_event.is_set():
            try:
                job_id = self._q.get(timeout=0.3)
            except queue.Empty:
                continue
            if job_id is None:
                self._q.task_done()
                break
            try:
                job = self.db.get_job(job_id)
                if job and job["state"] == "queued":
                    self.pipeline.run_job(job_id)
            except Exception as exc:  # noqa: BLE001 - worker must survive
                print(f"[queue] unexpected error for job {job_id}: {type(exc).__name__}: {exc}", flush=True)
                traceback.print_exc()
            finally:
                self._q.task_done()

    def stop(self, timeout: float = 10.0) -> None:
        self._stop_event.set()
        self._q.put(None)
        t = self._thread
        if t is not None and t.is_alive():
            t.join(timeout=timeout)

    def wait_idle(self, timeout: float = 600.0) -> bool:
        """Block until queue is empty and no job is queued/processing (for tests/CLI)."""
        import time

        deadline = time.time() + timeout
        while time.time() < deadline:
            if self._q.unfinished_tasks == 0 and not self.db.jobs_in_states(["queued", "processing"]):
                return True
            time.sleep(0.2)
        return False
