# -*- coding: utf-8 -*-
"""Pydantic request/response models aligned with the handoff `contract.json`."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Mode = Literal["keyword", "asr", "ocr", "fusion"]
JobState = Literal["queued", "processing", "ready", "failed", "interrupted"]
Stage = Literal["probe", "asr", "ocr", "index"]
Group = Literal["all", "exact", "paraphrase", "screen", "mixed", "absent"]
QType = Literal["exact", "paraphrase", "screen", "mixed", "absent"]
Status = Literal["ok", "weak", "empty"]


class ErrorBody(BaseModel):
    code: str
    message: str
    retryable: bool


class Health(BaseModel):
    version: str
    offline: bool
    asr_ready: bool
    ocr_ready: bool
    embed_ready: bool
    asr_device: str
    embed_device: str


class Upload(BaseModel):
    video_id: str
    job_id: str
    cache_hit: bool


class Job(BaseModel):
    id: str
    video_id: str
    rev: str
    state: JobState
    stage: Stage | None
    elapsed_ms: int
    error_code: str | None
    warnings: list[str]
    retryable: bool
    updated_at: datetime
    # extension: human readable failure detail (error_code stays machine readable)
    error_message: str | None = None


class Video(BaseModel):
    id: str
    name: str
    duration_ms: int
    active_rev: str | None
    channels: list[Literal["asr", "ocr"]]
    media_url: str
    latest_job: Job
    created_at: datetime


class Library(BaseModel):
    items: list[Video]


class Utterance(BaseModel):
    unit_id: str
    start_ms: int
    end_ms: int
    text: str


class Frame(BaseModel):
    frame_id: str
    pts_ms: int
    end_ms: int
    image_url: str
    ocr_text: str | None


class Timeline(BaseModel):
    rev: str
    utterances: list[Utterance]
    frames: list[Frame]


class Scores(BaseModel):
    asr: float | None
    ocr: float | None
    final: float


class Hit(BaseModel):
    window_id: str
    start_ms: int
    end_ms: int
    anchor_ms: int
    seek_ms: int
    source: Literal["asr", "ocr"]
    unit_id: str
    frame_id: str | None
    asr_text: str | None
    ocr_text: str | None
    scores: Scores


class SearchRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    query: str = Field(min_length=1, max_length=200)
    mode: Mode = "fusion"
    top_k: int = Field(default=3, ge=1, le=10)
    rev: str | None = Field(default=None, min_length=1)

    @field_validator("query")
    @classmethod
    def _strip_query(cls, v: str) -> str:
        v = (v or "").strip()
        if len(v) < 1:
            raise ValueError("query 不能为空")
        if len(v) > 200:
            raise ValueError("query 不能超过 200 个字符")
        return v

    @field_validator("rev")
    @classmethod
    def _clean_rev(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = v.strip()
        if not v:
            raise ValueError("rev 不能为空")
        return v


class SearchResult(BaseModel):
    rev: str
    mode: Mode
    status: Status
    elapsed_ms: int
    hits: list[Hit]


class Metric(BaseModel):
    mode: Mode
    group: Group
    n_positive: int
    n_absent: int
    hit_at_1: float | None
    hit_at_3: float | None
    false_accept: float | None
    positive_reject: float | None
    median_error_ms: float | None
    missing: int
    median_ms: float | None
    p95_ms: float | None


class TrialHit(BaseModel):
    """Compact evidence record stored on a trial (extension field)."""

    window_id: str | None = None
    anchor_ms: int | None = None
    seek_ms: int | None = None
    source: str | None = None
    score: float | None = None
    unit_id: str | None = None
    frame_id: str | None = None
    asr_text: str | None = None
    ocr_text: str | None = None


class Trial(BaseModel):
    question_id: str
    query: str
    video_id: str
    rev: str
    mode: Mode
    hit1: bool | None
    hit3: bool | None
    top_anchor_ms: int | None
    status: Status
    # ---- optional extensions used by the experiment page ----
    type: str | None = None
    intervals_ms: list[list[int]] | None = None
    error_ms: int | None = None
    latency_ms: int | None = None
    hits: list[TrialHit] | None = None
    video_alias: str | None = None


class Experiment(BaseModel):
    state: Literal["empty", "ready"]
    run_id: str | None
    created_at: datetime | None
    metrics: list[Metric]
    trials: list[Trial]
    # ---- optional extensions ----
    thresholds: dict[str, float | None] | None = None
    config: dict | None = None
    calibration: dict | None = None
    split: str | None = None
    notes: list[str] | None = None


# ---- 配套讲义 / 多智能体评议（扩展功能） ----
class AssistantQARequest(BaseModel):
    query: str = Field(min_length=1, max_length=200)
    video_id: str | None = None
    student_answer: str | None = Field(default=None, max_length=2000)
    mode: Mode = "fusion"
    top_k: int = Field(default=5, ge=1, le=10)

    @field_validator("query")
    @classmethod
    def _clean_query(cls, v: str) -> str:
        v = (v or "").strip()
        if not v:
            raise ValueError("query 不能为空")
        return v

    @field_validator("video_id", "student_answer")
    @classmethod
    def _clean_optional(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = v.strip()
        return v or None


class AssistantPlanRequest(BaseModel):
    video_id: str | None = None
    days: int = Field(default=7, ge=1, le=30)
    minutes_per_day: int = Field(default=30, ge=10, le=240)
    goal: str = Field(default="期末速成", max_length=80)

    @field_validator("video_id")
    @classmethod
    def _clean_video(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = v.strip()
        return v or None


    @field_validator("goal")
    @classmethod
    def _clean_goal(cls, v: str) -> str:
        v = (v or "").strip()
        return v or "期末速成"


class PracticeExtensionRequest(BaseModel):
    chapter: int = Field(ge=1, le=1000)
