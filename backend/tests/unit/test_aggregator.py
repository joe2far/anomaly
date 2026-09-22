"""Aggregator: clustering, novelty boost, ranking."""

import pytest

from anomaly.db.models import Finding
from anomaly.pipeline.aggregator import cluster_findings, rank_findings


def _finding(id: str, lat: float, lng: float, **kw) -> Finding:
    defaults = dict(
        run_id="r1",
        tile_stack_id="t1",
        category="ringfort",
        confidence=0.7,
        description="x",
        reasoning="",
        best_evidence="hillshade",
        bbox_in_tile=[0, 0, 100, 100],
        bbox_itm=[600_000, 750_000, 600_100, 750_100],
        centroid_lat=lat,
        centroid_lng=lng,
    )
    defaults.update(kw)
    return Finding(id=id, **defaults)


def test_two_close_findings_share_cluster():
    a = _finding("a", 53.7740, -8.2920)
    b = _finding("b", 53.7741, -8.2921)  # < 20 m away
    cluster_of = cluster_findings([a, b], radius_m=20)
    assert cluster_of["a"] == cluster_of["b"]


def test_two_distant_findings_separate_clusters():
    a = _finding("a", 53.7740, -8.2920)
    b = _finding("b", 53.7790, -8.2900)  # ~500 m away
    cluster_of = cluster_findings([a, b], radius_m=20)
    assert cluster_of["a"] != cluster_of["b"]


def test_rank_orders_descending_by_score():
    a = _finding("a", 53.77, -8.29, confidence=0.4, category="other")
    b = _finding("b", 53.77, -8.30, confidence=0.9, category="ringfort")
    a.cluster_id = "ca"
    b.cluster_id = "cb"
    ordered = rank_findings([a, b])
    assert ordered[0].id == "b"
    assert ordered[-1].id == "a"


def test_novelty_boost_for_unmatched_findings():
    matched = _finding("m", 53.77, -8.29, smr_match_classid="X")
    novel = _finding("n", 53.77, -8.30)
    matched.cluster_id = "1"
    novel.cluster_id = "2"
    rank_findings([matched, novel])
    # same category/confidence; novel should win.
    assert novel.score > matched.score


def test_combined_evidence_gets_modal_bonus():
    one_layer = _finding("o", 53.77, -8.29, best_evidence="rgb")
    combined = _finding("c", 53.77, -8.30, best_evidence="combined")
    one_layer.cluster_id = "1"
    combined.cluster_id = "2"
    rank_findings([one_layer, combined])
    assert combined.score > one_layer.score
