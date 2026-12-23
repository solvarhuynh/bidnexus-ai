"""Win-probability model P(win | own price ratio, pre-submission features).

Numpy-only, deterministic L2-regularised logistic regression fitted by Newton/IRLS,
plus the metrics used to judge it (ROC AUC, Brier, log loss, calibration table).

Leakage rule: a feature must be knowable *before* the bid is submitted. The own
price ratio (own bid / package budget), procurement method, sector, region, budget
size and the buyer's history from strictly earlier tenders are allowed. The realised
number of bidders, the winning price, ranks and the result itself are not.
"""

import csv
import math
from bisect import bisect_left
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Annotated

import numpy as np
from bidnexus_contracts.models import Contract, Nonempty
from pydantic import Field, NonNegativeInt, PositiveInt, field_validator

ProbabilityBps = Annotated[int, Field(strict=True, ge=0, le=10_000)]
PriceRatio = Annotated[float, Field(gt=0, le=10)]

OTHER = "__other__"
UNKNOWN = "__unknown__"

# Names that describe the outcome or the realised competition. Rejected as features.
FORBIDDEN_FEATURES = frozenset(
    {
        "so_nha_thau_tham_du",
        "number_of_bidders",
        "n_bidders",
        "num_bidders",
        "number_of_tenderers",
        "tender_numberoftenderers",
        "gia_trung_vnd",
        "winning_price",
        "winning_bid",
        "award_value",
        "gia_du_thau_theo_kqlcnt_vnd",
        "gia_sau_giam_vnd",
        "hop_le",
        "trung",
        "won",
        "win",
        "label",
        "result",
        "rank",
        "bid_rank",
    }
)
FORBIDDEN_FRAGMENTS = ("winning", "winner", "award", "numberoftenderers", "nha_thau_tham_du")

class LeakageError(ValueError):
    """A feature name refers to information only known after submission."""

def check_feature_names(names: Iterable[str]) -> None:
    """Raise LeakageError if any feature name is outcome or realised-competition data."""
    bad = []
    for name in names:
        key = name.strip().lower().replace(" ", "_").replace("-", "_")
        squashed = key.replace("_", "")
        leaky = any(part.replace("_", "") in squashed for part in FORBIDDEN_FRAGMENTS)
        if key in FORBIDDEN_FEATURES or leaky:
            bad.append(name)
    if bad:
        raise LeakageError(f"post-submission features are not allowed: {sorted(bad)}")

class BidFeatures(Contract):
    """One bidder on one package, described only by pre-submission information."""

    price_ratio: PriceRatio
    procurement_method: Nonempty = UNKNOWN
    sector: Nonempty = UNKNOWN
    region: Nonempty = UNKNOWN
    budget: PositiveInt
    buyer_prior_tenders: NonNegativeInt = 0
    buyer_prior_mean_bidders: Annotated[float, Field(ge=0)] | None = None
    extra: dict[str, float] = Field(default_factory=dict)

    @field_validator("extra")
    @classmethod
    def reject_leaky_extra(cls, value: dict[str, float]) -> dict[str, float]:
        check_feature_names(value)
        return value

class WinCurvePoint(Contract):
    price_ratio: PriceRatio
    win_probability_bps: ProbabilityBps

class CalibrationBin(Contract):
    lower: float
    upper: float
    count: NonNegativeInt
    mean_predicted: float | None
    observed_rate: float | None

class BinaryMetrics(Contract):
    rows: NonNegativeInt
    positives: NonNegativeInt
    roc_auc: float | None
    brier: float
    log_loss: float
    calibration: list[CalibrationBin]

# --------------------------------------------------------------------------- history

@dataclass(frozen=True)
class TenderEvent:
    """A past tender as seen by later tenders of the same buyer.

    ``cutoff`` is when bids for this tender are submitted; ``known_at`` is when its
    bidder count became public. History for a tender only uses events whose
    ``known_at`` is strictly before its own ``cutoff``.
    """

    tender_id: str
    buyer_id: str
    cutoff: datetime | date
    known_at: datetime | date
    n_bidders: int

def buyer_history(events: Sequence[TenderEvent]) -> dict[str, tuple[int, float | None]]:
    """Map tender_id to (prior tender count, mean bidders) of the same buyer, strictly earlier."""
    by_buyer: dict[str, list[TenderEvent]] = defaultdict(list)
    for event in events:
        by_buyer[event.buyer_id].append(event)
    out: dict[str, tuple[int, float | None]] = {}
    for items in by_buyer.values():
        known = sorted(items, key=lambda e: e.known_at)
        known_times = [e.known_at for e in known]
        prefix = [0]
        for e in known:
            prefix.append(prefix[-1] + e.n_bidders)
        for event in items:
            k = bisect_left(known_times, event.cutoff)  # events known strictly before cutoff
            out[event.tender_id] = (k, prefix[k] / k if k else None)
    return out

# --------------------------------------------------------------------------- features

class FeatureEncoder:
    """Standardised numeric features plus one-hot categoricals, fitted on training rows."""

    CATEGORICAL = ("procurement_method", "sector", "region")

    def __init__(self, min_category_count: int = 5) -> None:
        self.min_category_count = min_category_count
        self.levels: dict[str, list[str]] = {}
        self.extra_names: list[str] = []
        self.mean: np.ndarray | None = None
        self.std: np.ndarray | None = None
        self.prior_bidders_fill = 0.0

    def _numeric(self, rows: Sequence[BidFeatures]) -> np.ndarray:
        cols = []
        for r in rows:
            has_hist = r.buyer_prior_mean_bidders is not None
            mean_bidders = r.buyer_prior_mean_bidders if has_hist else self.prior_bidders_fill
            cols.append(
                [
                    r.price_ratio,
                    math.log10(r.budget),
                    math.log1p(r.buyer_prior_tenders),
                    mean_bidders,
                    1.0 if has_hist else 0.0,
                    *(r.extra.get(name, 0.0) for name in self.extra_names),
                ]
            )
        return np.asarray(cols, dtype=float).reshape(len(rows), 5 + len(self.extra_names))

    @property
    def numeric_names(self) -> list[str]:
        return [
            "price_ratio",
            "log10_budget",
            "log1p_buyer_prior_tenders",
            "buyer_prior_mean_bidders",
            "buyer_has_history",
            *self.extra_names,
        ]

    @property
    def feature_names(self) -> list[str]:
        names = list(self.numeric_names)
        for field in self.CATEGORICAL:
            names += [f"{field}={level}" for level in self.levels[field]]
        return names

    def fit(self, rows: Sequence[BidFeatures]) -> "FeatureEncoder":
        if not rows:
            raise ValueError("cannot fit an encoder on zero rows")
        self.extra_names = sorted({name for r in rows for name in r.extra})
        check_feature_names(self.extra_names)
        known = [r.buyer_prior_mean_bidders for r in rows if r.buyer_prior_mean_bidders is not None]
        self.prior_bidders_fill = float(np.mean(known)) if known else 0.0
        for field in self.CATEGORICAL:
            counts = Counter(getattr(r, field) for r in rows)
            kept = sorted(v for v, c in counts.items() if c >= self.min_category_count)
            self.levels[field] = [*kept, OTHER]
        numeric = self._numeric(rows)
        self.mean = numeric.mean(axis=0)
        std = numeric.std(axis=0)
        self.std = np.where(std > 1e-12, std, 1.0)
        return self

    def transform(self, rows: Sequence[BidFeatures]) -> np.ndarray:
        if self.mean is None or self.std is None:
            raise ValueError("encoder is not fitted")
        parts = [(self._numeric(rows) - self.mean) / self.std]
        for field in self.CATEGORICAL:
            levels = self.levels[field]
            index = {v: i for i, v in enumerate(levels)}
            block = np.zeros((len(rows), len(levels)))
            for i, r in enumerate(rows):
                block[i, index.get(getattr(r, field), len(levels) - 1)] = 1.0
            parts.append(block)
        return np.hstack(parts)

# --------------------------------------------------------------------------- model

def _sigmoid(z: np.ndarray) -> np.ndarray:
    return 0.5 * (1.0 + np.tanh(0.5 * z))

def fit_logistic(
    x: np.ndarray, y: np.ndarray, l2: float = 1.0, max_iter: int = 100, tol: float = 1e-9
) -> tuple[float, np.ndarray]:
    """Newton/IRLS for L2-penalised logistic regression. The intercept is not penalised.

    Minimises ``sum(logloss) + l2/2 * ||w||^2``. Returns (intercept, weights).
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if x.ndim != 2 or y.shape != (x.shape[0],):
        raise ValueError("x must be (n, d) and y must be (n,)")
    if not np.isin(y, (0.0, 1.0)).all():
        raise ValueError("labels must be 0/1")
    n, d = x.shape
    design = np.hstack([np.ones((n, 1)), x])
    penalty = np.full(d + 1, float(l2))
    penalty[0] = 0.0
    if y.min() == y.max():
        penalty[0] = 1e-6  # keep the system solvable when only one class is present
    beta = np.zeros(d + 1)
    for _ in range(max_iter):
        p = _sigmoid(design @ beta)
        grad = design.T @ (p - y) + penalty * beta
        weights = p * (1.0 - p)
        hessian = (design * weights[:, None]).T @ design + np.diag(penalty)
        step = np.linalg.solve(hessian + 1e-10 * np.eye(d + 1), grad)
        beta = beta - step
        if float(np.max(np.abs(step))) < tol:
            break
    return float(beta[0]), beta[1:]

@dataclass
class WinModel:
    encoder: FeatureEncoder
    intercept: float
    weights: np.ndarray
    l2: float

    @classmethod
    def fit(
        cls,
        rows: Sequence[BidFeatures],
        labels: Sequence[bool | int],
        l2: float = 1.0,
        min_category_count: int = 5,
    ) -> "WinModel":
        if len(rows) != len(labels):
            raise ValueError("rows and labels differ in length")
        encoder = FeatureEncoder(min_category_count).fit(rows)
        intercept, weights = fit_logistic(
            encoder.transform(rows), np.asarray(labels, dtype=float), l2=l2
        )
        return cls(encoder, intercept, weights, l2)

    def predict_proba(self, rows: Sequence[BidFeatures]) -> np.ndarray:
        if not rows:
            return np.zeros(0)
        return _sigmoid(self.intercept + self.encoder.transform(rows) @ self.weights)

    def win_curve(self, features: BidFeatures, ratios: Sequence[float]) -> list[WinCurvePoint]:
        """P(win) for the same package and bidder at each candidate price ratio."""
        rows = [features.model_copy(update={"price_ratio": float(r)}) for r in ratios]
        probs = self.predict_proba(rows)
        return [
            WinCurvePoint(price_ratio=float(r), win_probability_bps=to_bps(p))
            for r, p in zip(ratios, probs, strict=True)
        ]

    def coefficients(self) -> dict[str, float]:
        """Weights on the standardised design (numeric) and one-hot columns."""
        names = ["intercept", *self.encoder.feature_names]
        values = [self.intercept, *self.weights.tolist()]
        return {n: round(float(v), 6) for n, v in zip(names, values, strict=True)}

    @property
    def price_ratio_weight(self) -> float:
        return float(self.weights[0])

def to_bps(p: float) -> int:
    return int(min(10_000, max(0, round(float(p) * 10_000))))

# --------------------------------------------------------------------------- metrics

def roc_auc(y_true: Sequence[int | bool], scores: Sequence[float]) -> float | None:
    """Mann-Whitney AUC with average ranks for ties. None if only one class is present."""
    y = np.asarray(y_true, dtype=float)
    s = np.asarray(scores, dtype=float)
    n_pos = int(y.sum())
    n_neg = len(y) - n_pos
    if n_pos == 0 or n_neg == 0:
        return None
    order = np.argsort(s, kind="mergesort")
    sorted_s = s[order]
    ranks = np.empty(len(s))
    i = 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and sorted_s[j + 1] == sorted_s[i]:
            j += 1
        ranks[order[i : j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return float((ranks[y == 1].sum() - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg))

def brier_score(y_true: Sequence[int | bool], probs: Sequence[float]) -> float:
    y = np.asarray(y_true, dtype=float)
    p = np.asarray(probs, dtype=float)
    return float(np.mean((p - y) ** 2))

def log_loss(y_true: Sequence[int | bool], probs: Sequence[float], eps: float = 1e-12) -> float:
    y = np.asarray(y_true, dtype=float)
    p = np.clip(np.asarray(probs, dtype=float), eps, 1 - eps)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))

def calibration_table(
    y_true: Sequence[int | bool], probs: Sequence[float], n_bins: int = 10
) -> list[CalibrationBin]:
    """Equal-width bins on [0, 1]; the last bin includes 1.0."""
    y = np.asarray(y_true, dtype=float)
    p = np.asarray(probs, dtype=float)
    idx = np.minimum((p * n_bins).astype(int), n_bins - 1)
    table = []
    for b in range(n_bins):
        mask = idx == b
        count = int(mask.sum())
        table.append(
            CalibrationBin(
                lower=b / n_bins,
                upper=(b + 1) / n_bins,
                count=count,
                mean_predicted=round(float(p[mask].mean()), 6) if count else None,
                observed_rate=round(float(y[mask].mean()), 6) if count else None,
            )
        )
    return table

def evaluate(
    y_true: Sequence[int | bool], probs: Sequence[float], n_bins: int = 10
) -> BinaryMetrics:
    y = np.asarray(y_true, dtype=float)
    auc = roc_auc(y, probs)
    return BinaryMetrics(
        rows=len(y),
        positives=int(y.sum()),
        roc_auc=None if auc is None else round(auc, 6),
        brier=round(brier_score(y, probs), 6),
        log_loss=round(log_loss(y, probs), 6),
        calibration=calibration_table(y, probs, n_bins),
    )

# --------------------------------------------------------------------------- Vietnam data

class VnBidRow(Contract):
    """One row of data/market/bids.csv (one bidder on one package)."""

    ma_tbmt: Nonempty
    ngay_mo_thau: date
    tinh: str | None = None
    buyer: str | None = None
    linh_vuc: str | None = None
    nganh: str | None = None
    hinh_thuc: str | None = None
    phuong_thuc: str | None = None
    gia_goi_thau_vnd: PositiveInt | None = None
    ma_so_thue_nha_thau: Nonempty
    gia_du_thau_vnd: PositiveInt | None = None
    trung: bool | None = None
    so_nha_thau_tham_du: NonNegativeInt | None = None
    nguon_mo_thau: str | None = None

class VnCoverage(Contract):
    rows: NonNegativeInt
    packages: NonNegativeInt
    rows_with_bid_price: NonNegativeInt
    rows_with_result: NonNegativeInt
    winners: NonNegativeInt
    winners_with_price_from_award: NonNegativeInt
    packages_with_all_bid_prices: NonNegativeInt
    can_fit_price_model: bool
    reason: str

def _blank(value: str | None) -> str | None:
    value = (value or "").strip()
    return value or None

def _int_or_none(value: str | None) -> int | None:
    value = _blank(value)
    return None if value is None else int(value)

def _bool_or_none(value: str | None) -> bool | None:
    value = _blank(value)
    if value is None:
        return None
    lowered = value.lower()
    if lowered not in ("true", "false"):
        raise ValueError(f"expected true/false, got {value!r}")
    return lowered == "true"

def load_vn_bids(path: str | Path) -> tuple[list[VnBidRow], dict[str, int]]:
    """Read bids.csv (UTF-8 with BOM). Tax IDs stay strings so leading zeros survive.

    Returns the rows plus ``{ma_tbmt: winning price from KQLCNT}`` for audit only; the
    winning price is never a feature.
    """
    rows: list[VnBidRow] = []
    award_price: dict[str, int] = {}
    with open(path, encoding="utf-8-sig", newline="") as handle:
        for raw in csv.DictReader(handle):
            rows.append(
                VnBidRow(
                    ma_tbmt=raw["ma_tbmt"],
                    ngay_mo_thau=date.fromisoformat(raw["ngay_mo_thau"]),
                    tinh=_blank(raw.get("tinh")),
                    buyer=_blank(raw.get("ben_moi_thau")) or _blank(raw.get("chu_dau_tu")),
                    linh_vuc=_blank(raw.get("linh_vuc")),
                    nganh=_blank(raw.get("nganh")),
                    hinh_thuc=_blank(raw.get("hinh_thuc")),
                    phuong_thuc=_blank(raw.get("phuong_thuc")),
                    gia_goi_thau_vnd=_int_or_none(raw.get("gia_goi_thau_vnd")),
                    ma_so_thue_nha_thau=raw["ma_so_thue_nha_thau"].strip(),
                    gia_du_thau_vnd=_int_or_none(raw.get("gia_du_thau_vnd")),
                    trung=_bool_or_none(raw.get("trung")),
                    so_nha_thau_tham_du=_int_or_none(raw.get("so_nha_thau_tham_du")),
                    nguon_mo_thau=_blank(raw.get("nguon_mo_thau")),
                )
            )
            won_price = _int_or_none(raw.get("gia_du_thau_theo_kqlcnt_vnd"))
            if won_price is not None:
                award_price[raw["ma_tbmt"]] = won_price
    return rows, award_price

def vn_coverage(rows: Sequence[VnBidRow], award_price: Mapping[str, int]) -> VnCoverage:
    packages: dict[str, list[VnBidRow]] = defaultdict(list)
    for row in rows:
        packages[row.ma_tbmt].append(row)
    with_price = sum(1 for r in rows if r.gia_du_thau_vnd is not None)
    complete = sum(
        1
        for items in packages.values()
        if all(r.gia_du_thau_vnd is not None and r.gia_goi_thau_vnd for r in items)
    )
    losers = [r for r in rows if r.trung is False]
    losers_priced = sum(1 for r in losers if r.gia_du_thau_vnd is not None)
    can_fit = complete >= 30 and losers_priced > 0
    if can_fit:
        reason = f"{complete} packages have every bid price; enough to fit P(win | price)."
    else:
        reason = (
            f"Only {with_price}/{len(rows)} rows have gia_du_thau_vnd and "
            f"{losers_priced}/{len(losers)} losing bids have a price; "
            f"{complete} packages have every bid price (need >= 30). P(win | price) "
            "cannot be fitted on Vietnam data yet: collect bid prices of every bidder "
            "from the bid-opening minutes (bien ban mo thau)."
        )
    return VnCoverage(
        rows=len(rows),
        packages=len(packages),
        rows_with_bid_price=with_price,
        rows_with_result=sum(1 for r in rows if r.trung is not None),
        winners=sum(1 for r in rows if r.trung),
        winners_with_price_from_award=sum(1 for p in packages if p in award_price),
        packages_with_all_bid_prices=complete,
        can_fit_price_model=can_fit,
        reason=reason,
    )

def vn_training_rows(rows: Sequence[VnBidRow]) -> tuple[list[BidFeatures], list[bool]]:
    """Features and labels for rows with own bid price, budget and result.

    Buyer history counts earlier packages of the same buyer whose bid opening date is
    strictly before this package's opening date.
    """
    packages: dict[str, VnBidRow] = {}
    for row in rows:
        packages.setdefault(row.ma_tbmt, row)
    events = [
        TenderEvent(
            tender_id=p.ma_tbmt,
            buyer_id=p.buyer or UNKNOWN,
            cutoff=p.ngay_mo_thau,
            known_at=p.ngay_mo_thau,
            n_bidders=p.so_nha_thau_tham_du or 0,
        )
        for p in packages.values()
        if p.so_nha_thau_tham_du is not None
    ]
    history = buyer_history(events)
    features: list[BidFeatures] = []
    labels: list[bool] = []
    for row in rows:
        if row.gia_du_thau_vnd is None or not row.gia_goi_thau_vnd or row.trung is None:
            continue
        prior_count, prior_mean = history.get(row.ma_tbmt, (0, None))
        features.append(
            BidFeatures(
                price_ratio=row.gia_du_thau_vnd / row.gia_goi_thau_vnd,
                procurement_method=row.hinh_thuc or UNKNOWN,
                sector=row.nganh or row.linh_vuc or UNKNOWN,
                region=row.tinh or UNKNOWN,
                budget=row.gia_goi_thau_vnd,
                buyer_prior_tenders=prior_count,
                buyer_prior_mean_bidders=prior_mean,
            )
        )
        labels.append(row.trung)
    return features, labels
