# -*- coding: utf-8 -*-
"""Composition root: settings -> DB, models, services, queue."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from .config import Settings
from .db import Database, now_iso
from .services.models import ModelManager
from .services.pipeline import Pipeline, _elapsed_ms
from .services.queue import JobQueue
from .services.search import BundleCache, SearchService
from .services.uploads import UploadService
from .services.handout import HandoutService
from .services.assistant import AssistantService
from .services.practice import PracticeService


@dataclass
class ServiceContainer:
    settings: Settings
    run_worker: bool = True
    db: Database = field(init=False)
    models: ModelManager = field(init=False)
    bundles: BundleCache = field(init=False)
    search: SearchService = field(init=False)
    handout: HandoutService = field(init=False)
    assistant: AssistantService = field(init=False)
    practice: PracticeService = field(init=False)
    pipeline: Pipeline = field(init=False)
    queue: JobQueue = field(init=False)
    uploads: UploadService = field(init=False)
    _started: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        s = self.settings
        for p in (s.data_path, s.videos_path, s.sources_path, s.uploads_path, s.logs_path, s.reports_path):
            p.mkdir(parents=True, exist_ok=True)
        self.db = Database(s.db_path)
        self.models = ModelManager(s)
        self.bundles = BundleCache(s, self.db)
        self.search = SearchService(s, self.db, self.models, self.bundles)
        self.handout = HandoutService(s, self.db, self.bundles)
        self.assistant = AssistantService(s, self.db, self.search, self.handout)
        self.practice = PracticeService(s, self.db, self.handout)
        self.pipeline = Pipeline(s, self.db, self.models, self.bundles)
        self.queue = JobQueue(s, self.db, self.pipeline)
        self.uploads = UploadService(s, self.db, self.models, self.queue)

    # ------------------------------------------------------------------
    def recover(self) -> None:
        """Mark stale processing jobs interrupted; re-enqueue jobs still queued."""
        for j in self.db.jobs_in_states(["processing"]):
            self.db.update_job(
                j["id"],
                state="interrupted",
                elapsed_ms=_elapsed_ms(j["created_at"]),
                error_code="INTERRUPTED",
                error_message="服务在任务处理过程中断开；可点击重试，已验证的阶段会复用",
                retryable=True,
            )
            self.pipeline._log(f"job {j['id']} marked interrupted on startup")
        for j in self.db.jobs_in_states(["queued"]):
            self.queue.submit(j["id"])
            self.pipeline._log(f"job {j['id']} re-enqueued on startup")

    def start(self) -> None:
        if self._started:
            return
        self._started = True
        if self.run_worker:
            self.recover()
            self.queue.start()
            # Warm the embedding model in the background so the first search is not
            # dominated by a ~10s cold load (health readiness is still file-based).
            import threading

            threading.Thread(target=self._warm_embed, name="timeseek-warm", daemon=True).start()

    def _warm_embed(self) -> None:
        try:
            if self.models.embed_ready():
                self.models.get_embed()
                self.pipeline._log("embedding model warmed up")
        except Exception as exc:  # noqa: BLE001 - warmup must never crash the server
            self.pipeline._log(f"embedding warmup skipped: {type(exc).__name__}: {exc}")

    def stop(self) -> None:
        try:
            self.queue.stop()
        finally:
            self._started = False
