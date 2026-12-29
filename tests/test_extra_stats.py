"""Check supplementary metrics against the frozen evaluator's [start, end) rule."""
import json

import pytest

from scripts.extra_stats import analyse, mrr3


def test_mrr3_skips_right_endpoint_and_keeps_original_rank():
    pred = {"intervals_ms": [[100, 200]], "hits": [{"anchor_ms": 200}]}
    assert mrr3(pred) == 0
    pred["hits"].extend([{"anchor_ms": 50}, {"anchor_ms": 100}])
    assert mrr3(pred) == 1 / 3
    pred["hits"].insert(0, {"anchor_ms": None})
    assert mrr3(pred) == 0  # The first matching anchor now ranks fourth.


def test_mrr3_accepts_start_of_adjacent_interval():
    pred = {"intervals_ms": [[100, 200], [200, 300]], "hits": [{"anchor_ms": 200}]}
    assert mrr3(pred) == 1


@pytest.mark.parametrize("intervals", [[[400, 500]], [[100, 200], [400, 500]]])
def test_misses_include_endpoints_and_use_nearest_interval(tmp_path, intervals):
    row = {
        "question_id": "edge", "mode": "keyword", "type": "exact",
        "intervals_ms": intervals, "hit1": False,
        "top_anchor_ms": 500, "hits": [{"anchor_ms": 500}],
    }
    path = tmp_path / "predictions.jsonl"
    path.write_text(json.dumps(row) + "\n", encoding="utf-8")
    misses = analyse(path)["modes"]["keyword"]["misses"]
    assert len(misses) == 1
    assert misses[0]["interval_ms"] == [400, 500]
    assert misses[0]["distance_ms"] == 0  # At the boundary, but not a hit.
