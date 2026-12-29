# -*- coding: utf-8 -*-
"""Tests for external-API extension questions (no real network calls are made)."""
from __future__ import annotations

import io
import json
import os
import urllib.error
from pathlib import Path

import pytest

from app.config import DEFAULT_CONFIG, load_settings
from app.errors import AppError
from app.services.practice import PracticeService
from tests.helpers import make_settings

ROOT = Path(__file__).resolve().parents[1]
POINTS = ["留出一批样本，不参与训练", "用它检查模型在新数据上的表现"]
CLEAN = {
    "question": "小周想判断模型在新数据上的表现，哪种做法最合适？",
    "options": [
        "直接用训练时的分数作为判断依据",
        "留出一批不参与训练的样本，用它检查模型表现",
        "把训练样本再拿来测试，看分数是否更高",
        "只看模型在训练数据上是否全部答对",
    ],
    "answer": 1,
    "explanation": "应留出一批样本不参与训练，再用它检查模型在新数据上的表现。",
    "basis": "留出一批样本，不参与训练",
}


class _FakeResponse:
    def __init__(self, payload: bytes):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return self.payload


def _service(tmp_path: Path) -> PracticeService:
    return PracticeService(settings=make_settings(tmp_path), db=None, handout=None)


def test_extension_defaults_are_external_and_env_file_loads_key(tmp_path, monkeypatch):
    ext = DEFAULT_CONFIG["extension"]
    assert ext["provider"] == "openai_compatible"
    assert ext["base_url"] == "https://api.deepseek.com"
    assert ext["model"] == "deepseek-chat"
    assert ext["api_key_env"] == "TIMESEEK_LLM_API_KEY"
    assert "api_key" not in ext

    committed = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))["extension"]
    assert "api_key" not in committed and "sk-" not in json.dumps(committed)
    assert committed["provider"] == "openai_compatible"

    (tmp_path / ".env").write_text(
        '# local only\n'
        'export TIMESEEK_LLM_API_KEY="sk-local-test"\n'
        'TIMESEEK_LLM_MODEL=should-not-override\n',
        encoding="utf-8",
    )
    monkeypatch.delenv("TIMESEEK_LLM_API_KEY", raising=False)
    monkeypatch.setenv("TIMESEEK_LLM_MODEL", "from-process")
    settings = load_settings(root=tmp_path)
    svc = PracticeService(settings=settings, db=None, handout=None)
    cfg = svc._llm_config()
    assert settings.extension.api_key_env == "TIMESEEK_LLM_API_KEY"
    assert os.environ["TIMESEEK_LLM_API_KEY"] == "sk-local-test"
    assert cfg["api_key"] == "sk-local-test"
    assert cfg["model"] == "from-process"  # an explicit process env wins over .env
    assert cfg["base_url"] == "https://api.deepseek.com"


def test_extension_calls_external_api_and_caches_result(tmp_path, monkeypatch):
    monkeypatch.setenv("TIMESEEK_LLM_API_KEY", "sk-test-key")
    svc = _service(tmp_path)
    monkeypatch.setattr(
        svc,
        "build",
        lambda video_id, rev=None: {
            "video": {"id": video_id, "rev": "r1"},
            "sections": [
                {
                    "index": 1,
                    "title": "模型评估",
                    "time_range": "00:00–00:20",
                    "start_ms": 0,
                    "end_ms": 20000,
                    "knowledge_points": POINTS,
                    "questions": [],
                }
            ],
        },
    )
    calls: list[dict] = []

    def fake_call(base_url, api_key, model, system, user, timeout_s, max_tokens):
        calls.append(
            {
                "base_url": base_url,
                "api_key": api_key,
                "model": model,
                "system": system,
                "user": user,
                "timeout_s": timeout_s,
                "max_tokens": max_tokens,
            }
        )
        return json.dumps(CLEAN, ensure_ascii=False), "deepseek-flash"

    monkeypatch.setattr(svc, "_call_llm", fake_call)
    out = svc.extension("v1", 1)
    assert out["kind"] == "extension" and out["chapter"] == 1 and out["answer"] == 1
    assert out["stem"] == CLEAN["question"] and out["basis"] == POINTS[0]
    assert out["model"] == "deepseek-chat" and out["source_time"] == "00:00–00:20"
    assert out["reported_model"] == "deepseek-flash"
    assert len(calls) == 1
    call = calls[0]
    assert call["base_url"] == "https://api.deepseek.com"
    assert call["api_key"] == "sk-test-key"
    assert call["model"] == "deepseek-chat"
    assert call["max_tokens"] == 1800 and call["timeout_s"] == 120
    assert "不要自拟多轮数值序列" in call["user"]

    # The same chapter must be served from the in-memory cache (no second API call).
    out2 = svc.extension("v1", 1)
    assert out2 == out and len(calls) == 1


def test_extension_request_is_openai_compatible_and_maps_auth_errors(tmp_path, monkeypatch):
    svc = _service(tmp_path)
    captured: dict = {}

    def fake_urlopen(req, timeout):
        captured["url"] = req.full_url
        captured["headers"] = dict(req.header_items())
        captured["payload"] = json.loads(req.data.decode("utf-8"))
        captured["timeout"] = timeout
        body = {"choices": [{"message": {"content": json.dumps(CLEAN, ensure_ascii=False)}, "finish_reason": "stop"}]}
        return _FakeResponse(json.dumps(body, ensure_ascii=False).encode("utf-8"))

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    content, reported = svc._call_llm(
        "https://api.deepseek.com/",
        "sk-test-key",
        "deepseek-chat",
        "system prompt",
        "user prompt",
        120,
        1800,
    )
    assert json.loads(content)["answer"] == 1
    assert reported is None
    assert captured["url"] == "https://api.deepseek.com/chat/completions"
    headers = {k.lower(): v for k, v in captured["headers"].items()}
    assert headers["authorization"] == "Bearer sk-test-key"
    assert headers["content-type"] == "application/json"
    payload = captured["payload"]
    assert payload["model"] == "deepseek-chat" and payload["max_tokens"] == 1800
    assert payload["response_format"] == {"type": "json_object"}
    assert payload["temperature"] == 0.4 and payload["stream"] is False
    assert payload["messages"] == [
        {"role": "system", "content": "system prompt"},
        {"role": "user", "content": "user prompt"},
    ]

    def unauthorized(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 401, "Unauthorized", {}, io.BytesIO(b'{"error":"bad key"}'))

    monkeypatch.setattr("urllib.request.urlopen", unauthorized)
    with pytest.raises(AppError) as err:
        svc._call_llm("https://api.deepseek.com", "sk-wrong", "deepseek-chat", "s", "u", 30, 800)
    assert err.value.code == "EXTENSION_AUTH_FAILED" and err.value.status == 502
    assert "API Key" in err.value.message and "sk-wrong" not in err.value.message


@pytest.mark.parametrize("reported, expected", [
    ("deepseek-flash", "deepseek-flash"),
    ("  ", None),
    ({"id": "unexpected"}, None),
    ("key:sk-test-only", None),
])
def test_extension_model_metadata_is_optional(tmp_path, monkeypatch, reported, expected):
    svc = _service(tmp_path)
    body = {"model": reported, "choices": [{"message": {"content": json.dumps(CLEAN)}}]}
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **kw: _FakeResponse(json.dumps(body).encode()))
    content, model = svc._call_llm("https://example.invalid", "sk-test-only", "alias", "s", "u", 10, 800)
    assert json.loads(content) == CLEAN
    assert model == expected


def test_extension_missing_key_fails_before_any_network_call(tmp_path, monkeypatch):
    monkeypatch.delenv("TIMESEEK_LLM_API_KEY", raising=False)
    svc = _service(tmp_path)
    monkeypatch.setattr(svc, "build", lambda *a, **k: (_ for _ in ()).throw(AssertionError("should not build")))
    with pytest.raises(AppError) as err:
        svc.extension("v1", 1)
    assert err.value.code == "EXTENSION_NOT_CONFIGURED" and err.value.status == 503
    assert "TIMESEEK_LLM_API_KEY" in err.value.message and ".env" in err.value.message


def test_extension_parser_rejects_self_correction_and_accepts_clean():
    parsed = PracticeService._parse_extension(json.dumps(CLEAN, ensure_ascii=False), POINTS)
    assert parsed is not None
    assert parsed["stem"] == CLEAN["question"] and parsed["answer"] == 1
    assert parsed["basis"] == POINTS[0] and parsed["basis_index"] == 0

    # A question mark or "不，..." inside an option means the model reasoned in the option.
    bad_option = dict(CLEAN)
    bad_option["options"] = list(CLEAN["options"])
    bad_option["options"][2] = "第7轮后停止，因为第7轮损失0.76低于0.75？不，未低于，故应从第2轮算起"
    assert PracticeService._parse_extension(json.dumps(bad_option, ensure_ascii=False), POINTS) is None

    inline = dict(CLEAN)
    inline["question"] = "哪种做法最合适？A. " + " B. ".join(CLEAN["options"])
    fixed = PracticeService._parse_extension(json.dumps(inline, ensure_ascii=False), POINTS)
    assert fixed is not None and fixed["stem"] == "哪种做法最合适？"

    # The cited basis must be one of the supplied knowledge points.
    wrong_basis = dict(CLEAN)
    wrong_basis["basis"] = "这是模型自己编的一句依据"
    assert PracticeService._parse_extension(json.dumps(wrong_basis, ensure_ascii=False), POINTS) is None


def test_counting_question_is_retried_without_caching_the_bad_answer(tmp_path, monkeypatch):
    monkeypatch.setenv("TIMESEEK_LLM_API_KEY", "test-only")
    svc = _service(tmp_path)
    basis = "耐心值 5：连续 5 轮没有改善就停下来"
    points = [basis, "保留验证表现最好的那个版本"]
    section = {"index": 3, "title": "早停", "knowledge_points": points}
    monkeypatch.setattr(svc, "build", lambda vid, rev: {
        "video": {"id": vid, "rev": "r1"}, "sections": [section],
    })
    invalid = {
        "question": "第 15、16、17 轮持平，第 18 轮上升，何时停训？",
        "options": ["第 23 轮停止", "第 20 轮停止", "第 22 轮停止", "第 21 轮停止"],
        "answer": 2, "explanation": "第 18 到 22 轮连续无改善。", "basis": basis,
    }
    valid = {
        "question": "耐心值为 5，连续 5 轮没有改善时应如何处理？",
        "options": ["继续等待", "停止训练", "清空验证集", "删除模型"],
        "answer": 1, "explanation": "已经达到停止条件。", "basis": basis,
    }
    replies = iter([invalid, valid])
    monkeypatch.setattr(svc, "_call_llm", lambda *args: (json.dumps(next(replies)), None))
    result = svc.extension("v1", 3)
    assert result["stem"] == valid["question"]
    assert svc.extension("v1", 3) == result


def test_extension_rejects_non_text_options():
    item = dict(CLEAN, options=[None, *CLEAN["options"][1:]])
    assert PracticeService._parse_extension(json.dumps(item), POINTS) is None
