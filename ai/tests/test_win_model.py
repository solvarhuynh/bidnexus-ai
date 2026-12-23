import importlib.util
from datetime import date
from pathlib import Path

import numpy as np
import pytest
from bidnexus_ai.win_model import (
    BidFeatures,
    LeakageError,
    TenderEvent,
    WinModel,
    brier_score,
    buyer_history,
    check_feature_names,
    evaluate,
    load_vn_bids,
    roc_auc,
    vn_coverage,
    vn_training_rows,
)
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[2]


def simulated(rows: int = 3000, seed: int = 1) -> tuple[list[BidFeatures], np.ndarray]:
    """Bids whose true win probability falls from about 73% to 27% as the ratio rises."""
    rng = np.random.default_rng(seed)
    ratios = rng.uniform(0.6, 1.0, rows)
    truth = 1 / (1 + np.exp(5 * (ratios - 0.8)))
    labels = (rng.random(rows) < truth).astype(int)
    return [BidFeatures(price_ratio=float(r), budget=1_000_000_000) for r in ratios], labels


def test_win_curve_recovers_known_probabilities() -> None:
    features, labels = simulated()
    model = WinModel.fit(features, labels)
    curve = model.win_curve(features[0], [0.6, 0.7, 0.8, 0.9, 1.0])
    values = [point.win_probability_bps for point in curve]
    assert values == sorted(values, reverse=True)
    expected = [10_000 / (1 + np.exp(5 * (r - 0.8))) for r in (0.6, 0.7, 0.8, 0.9, 1.0)]
    assert values == pytest.approx(expected, abs=500)


def test_model_beats_base_rate_on_held_out_rows() -> None:
    features, labels = simulated()
    model = WinModel.fit(features[:2000], labels[:2000])
    held_out = labels[2000:]
    metrics = evaluate(held_out, model.predict_proba(features[2000:]))
    base = brier_score(held_out, np.full(len(held_out), labels[:2000].mean()))
    assert metrics.roc_auc is not None and metrics.roc_auc > 0.6
    assert metrics.brier < base
    assert sum(item.count for item in metrics.calibration) == len(held_out)


def test_fit_is_deterministic_and_unseen_categories_are_scored() -> None:
    features, labels = simulated(300)
    first, second = WinModel.fit(features, labels), WinModel.fit(features, labels)
    assert first.coefficients() == second.coefficients()
    unseen = features[0].model_copy(update={"region": "Tinh chua gap"})
    assert 0 < first.predict_proba([unseen])[0] < 1


@pytest.mark.parametrize(
    "name", ["so_nha_thau_tham_du", "gia_trung_vnd", "Winning Price", "award-value", "trung"]
)
def test_post_submission_features_are_rejected(name: str) -> None:
    with pytest.raises(LeakageError):
        check_feature_names([name])
    with pytest.raises(ValidationError):
        BidFeatures(price_ratio=0.9, budget=1, extra={name: 1.0})


def test_buyer_history_uses_only_strictly_earlier_tenders() -> None:
    def event(name: str, day: int, bidders: int, buyer: str = "B") -> TenderEvent:
        when = date(2026, 1, day)
        return TenderEvent(name, buyer, when, when, bidders)

    history = buyer_history(
        [event("t1", 1, 2), event("t2", 5, 4), event("t3", 5, 6), event("x", 1, 9, "other")]
    )
    # t2 and t3 share a date, so neither may see the other.
    assert history == {"t1": (0, None), "t2": (1, 2.0), "t3": (1, 2.0), "x": (0, None)}


def test_auc_handles_ties_and_single_class() -> None:
    assert roc_auc([0, 0, 1, 1], [0.1, 0.4, 0.35, 0.8]) == 0.75
    assert roc_auc([0, 1], [0.5, 0.5]) == 0.5
    assert roc_auc([1, 1], [0.1, 0.2]) is None


def test_vietnam_sample_loads_but_refuses_to_fit_without_losing_prices() -> None:
    rows, award_price = load_vn_bids(ROOT / "data/market/bids.csv")
    coverage = vn_coverage(rows, award_price)
    assert coverage.winners == coverage.packages == len(award_price)
    assert all(row.ma_so_thue_nha_thau.isdigit() for row in rows)
    if coverage.packages_with_all_bid_prices < 30:
        assert not coverage.can_fit_price_model
        assert "bien ban mo thau" in coverage.reason
    # The award price of a winner must never leak in as that bidder's own bid price.
    priced = sum(row.gia_du_thau_vnd is not None for row in rows)
    assert len(vn_training_rows(rows)[0]) == priced


def test_paraguay_award_link_needs_one_unclaimed_lot(tmp_path: Path) -> None:
    path = ROOT / "ai/eval/paraguay_win.py"
    spec = importlib.util.spec_from_file_location("paraguay_win", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    (tmp_path / "awards_suppliers.csv").write_text(
        "id,main_id,awards_id\nS1,m,w1\nS2,m,w2\n", encoding="utf-8"
    )
    (tmp_path / "awards_items.csv").write_text(
        "main_id,awards_id,relatedLot,quantity,unit_value_amount\n"
        "m,w1,L1,2,50\nm,w1,L2,1,300\nm,w2,L3,1,300\nm,w2,L4,1,70\nm,w2,L5,1,70\n",
        encoding="utf-8",
    )
    auctions = [{"id": name, "main_id": "m"} for name in ("a1", "a2", "a3", "a4", "a5")]
    winners = {"a1": {"S1"}, "a2": {"S2"}, "a3": {"S2"}, "a4": {"S1"}, "a5": {"S1"}}
    amounts = {"a1": 100.0, "a2": 300.0, "a3": 70.0, "a4": 300.0, "a5": 300.0}
    links = module.link_by_award(tmp_path, auctions, winners, amounts)
    # a3 matches two lots; a4 and a5 claim the same lot. None of the three may be guessed.
    assert links == {"a1": "L1", "a2": "L3"}
