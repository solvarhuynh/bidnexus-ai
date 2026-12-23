"""Paraguay DNCP benchmark for the win-probability model (method validation only).

Data: OCDS flattened CSVs for 2025 from data/external/paraguay-dncp/2025.csv.tar.gz.
Only the small members this script needs are extracted into
data/external/paraguay-dncp/2025/ (streamed, no full extraction).

Why reverse auctions: in ``bids_details.csv`` almost no bid carries an amount, so the
only per-tenderer prices are the electronic reverse auctions (``auctions_stages_bids``).
Stage ``I`` (Propuesta) is the sealed initial offer every bidder submits before the
auction opens: it is the analogue of a Vietnamese sealed bid price. The label is
whether that bidder holds the auction's winning bid.

Package budget: the auction must be linked to its lot estimate (``tender_lots``).
Linkage used, in order:
  1. ``single_lot``: the tender has exactly one auction and one lot.
  2. ``uuid_match``: the auction id and exactly one lot id of the same tender share the
     UUID time_low (first 8 hex) and node (last 12 hex) fields.
  3. ``award_match``: exactly one lot was awarded to the auction's winner for the auction's
     winning amount (sum of quantity x unit price over the lot's award items), and no other
     auction of the tender claims that lot.
Auctions without an unambiguous link are dropped and counted. Rule 3 reads the outcome only to
find which lot budget belongs to the auction; the winner and winning amount never become
features. It does restrict the sample to auctions that ended in a recorded award.

Limit of the benchmark: the label is decided after further live rounds, so the sealed first
offer predicts it less well than a sealed bid would in a one-envelope Vietnamese tender.

Run from repo root:
    uv run --locked --all-packages python ai/eval/paraguay_win.py
"""

import argparse
import csv
import json
import math
import platform
import sys
import tarfile
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
from bidnexus_ai.win_model import (
    UNKNOWN,
    BidFeatures,
    TenderEvent,
    WinModel,
    buyer_history,
    check_feature_names,
    evaluate,
    load_vn_bids,
    roc_auc,
    vn_coverage,
)

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / "data/external/paraguay-dncp/2025.csv.tar.gz"
CSV_DIR = ROOT / "data/external/paraguay-dncp/2025"
VN_BIDS = ROOT / "data/market/bids.csv"
OUT = ROOT / "artifacts/eval/paraguay_win.json"
NEEDED = (
    "main.csv",
    "tender_lots.csv",
    "auctions.csv",
    "auctions_stages_bids.csv",
    "auctions_stages_bids_tenderers.csv",
    "auctions_winningBids.csv",
    "awards_suppliers.csv",
    "awards_items.csv",
)
MIN_RATIO, MAX_RATIO = 0.2, 2.0
TRAIN_FRACTION = 0.7
L2 = 1.0
AWARD_TOLERANCE = 0.001  # relative gap allowed between winning bid and awarded lot total

def ensure_csvs(archive: Path, csv_dir: Path) -> None:
    missing = [n for n in NEEDED if not (csv_dir / n).exists()]
    if not missing:
        return
    if not archive.exists():
        raise SystemExit(f"missing {archive}; run python data/fetch_external.py first")
    csv_dir.mkdir(parents=True, exist_ok=True)
    wanted = {f"2025/{n}": n for n in missing}
    with tarfile.open(archive, "r:gz") as tar:
        for member in tar:
            name = wanted.pop(member.name, None)
            if name and member.isfile():
                source = tar.extractfile(member)
                assert source is not None
                (csv_dir / name).write_bytes(source.read())
            if not wanted:
                break
    if wanted:
        raise SystemExit(f"archive lacks members: {sorted(wanted)}")

def rows(csv_dir: Path, name: str):
    with open(csv_dir / name, encoding="utf-8", newline="") as handle:
        yield from csv.DictReader(handle)

def parse_time(value: str) -> datetime | None:
    value = (value or "").strip()
    return datetime.fromisoformat(value) if value else None

def positive_int(value: str) -> int | None:
    value = (value or "").strip()
    if not value:
        return None
    number = float(value)
    return int(number) if number > 0 and math.isfinite(number) else None

def number(value: str) -> float:
    try:
        return float(value or 0)
    except ValueError:
        return 0.0


def link_by_award(
    csv_dir: Path,
    auctions: list[dict],
    winners: dict[str, set[str]],
    win_amount: dict[str, float],
) -> dict[str, str]:
    """Map auction id to lot id when winner and amount identify exactly one awarded lot."""
    mains = {a["main_id"] for a in auctions}
    suppliers: dict[tuple[str, str], set[str]] = defaultdict(set)
    for row in rows(csv_dir, "awards_suppliers.csv"):
        if row["main_id"] in mains:
            suppliers[row["main_id"], row["awards_id"]].add(row["id"])
    totals: dict[tuple[str, str, str], float] = defaultdict(float)
    for row in rows(csv_dir, "awards_items.csv"):
        if row["main_id"] in mains and row["relatedLot"]:
            amount = number(row["quantity"]) * number(row["unit_value_amount"])
            totals[row["main_id"], row["awards_id"], row["relatedLot"]] += amount
    awarded_lots: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
    for (main_id, award_id, lot_id), total in totals.items():
        awarded_lots[main_id].append((award_id, lot_id, total))

    links: dict[str, str] = {}
    claims: Counter = Counter()
    for a in auctions:
        amount = win_amount.get(a["id"], 0.0)
        winner = winners.get(a["id"], set())
        if amount <= 0 or len(winner) != 1:
            continue
        found = {
            lot_id
            for award_id, lot_id, total in awarded_lots[a["main_id"]]
            if abs(total - amount) <= AWARD_TOLERANCE * amount
            and winner <= suppliers[a["main_id"], award_id]
        }
        if len(found) == 1:
            links[a["id"]] = found.pop()
            claims[a["main_id"], links[a["id"]]] += 1
    main_of = {a["id"]: a["main_id"] for a in auctions}
    return {aid: lot for aid, lot in links.items() if claims[main_of[aid], lot] == 1}


def build_dataset(csv_dir: Path) -> tuple[list[dict], dict]:
    stats: Counter = Counter()
    main = {r["id"]: r for r in rows(csv_dir, "main.csv")}
    lots_by_main: dict[str, list[dict]] = defaultdict(list)
    for lot in rows(csv_dir, "tender_lots.csv"):
        lots_by_main[lot["main_id"]].append(lot)
    auctions = list(rows(csv_dir, "auctions.csv"))
    per_main = Counter(a["main_id"] for a in auctions)
    stats["auctions_total"] = len(auctions)
    stats["tenders_with_auctions"] = len(per_main)

    bid_tenderer = {
        r["auctions_stages_bids_id"]: r["id"]
        for r in rows(csv_dir, "auctions_stages_bids_tenderers.csv")
    }
    stage_bids = list(rows(csv_dir, "auctions_stages_bids.csv"))
    bid_by_id = {b["id"]: b for b in stage_bids}
    initial: dict[str, list[dict]] = defaultdict(list)
    for bid in stage_bids:
        if bid["auctions_stages_id"] == "I":
            initial[bid["auctions_id"]].append(bid)

    winners: dict[str, set[str]] = defaultdict(set)
    win_amount: dict[str, float] = {}
    unresolved_winner: set[str] = set()
    for win in rows(csv_dir, "auctions_winningBids.csv"):
        tenderer = bid_tenderer.get(win["id"]) if win["id"] in bid_by_id else None
        if tenderer is None:
            unresolved_winner.add(win["auctions_id"])
        else:
            winners[win["auctions_id"]].add(tenderer)
            win_amount[win["auctions_id"]] = number(win["value_amount"])
    awarded = defaultdict(set)
    for sup in rows(csv_dir, "awards_suppliers.csv"):
        awarded[sup["main_id"]].add(sup["id"])

    # buyer history over ALL auctions (also unlinked ones): bidder count is public once
    # the auction closes; it is used only for strictly later submission deadlines.
    events = []
    for a in auctions:
        record = main.get(a["main_id"])
        cutoff = parse_time(record["tender_tenderPeriod_endDate"]) if record else None
        closed = parse_time(a["period_endDate"])
        if record is None or cutoff is None or closed is None:
            continue
        events.append(
            TenderEvent(
                tender_id=a["id"],
                buyer_id=record["buyer_id"] or record["tender_procuringEntity_id"] or UNKNOWN,
                cutoff=cutoff,
                known_at=closed,
                n_bidders=len(initial[a["id"]]),
            )
        )
    history = buyer_history(events)

    award_links = link_by_award(csv_dir, auctions, winners, win_amount)
    dataset = []
    for a in auctions:
        aid, mid = a["id"], a["main_id"]
        record = main.get(mid)
        if record is None:
            stats["drop_no_tender_record"] += 1
            continue
        lots = lots_by_main.get(mid, [])
        if per_main[mid] == 1 and len(lots) == 1:
            lot, link = lots[0], "single_lot"
        else:
            match = [
                lot
                for lot in lots
                if len(aid) == 36 and lot["id"][:8] == aid[:8] and lot["id"][-12:] == aid[-12:]
            ]
            if len(match) == 1:
                lot, link = match[0], "uuid_match"
            else:
                match = [lot for lot in lots if lot["id"] == award_links.get(aid)]
                if len(match) != 1:
                    stats["drop_no_unambiguous_lot"] += 1
                    continue
                lot, link = match[0], "award_match"
        budget = positive_int(lot["value_amount"])
        if budget is None or lot["value_currency"] != "PYG":
            stats["drop_no_budget"] += 1
            continue
        bids = initial.get(aid, [])
        if not bids:
            stats["drop_no_initial_bids"] += 1
            continue
        if aid in unresolved_winner or len(winners.get(aid, ())) != 1:
            stats["drop_winner_not_unique"] += 1
            continue
        winner = next(iter(winners[aid]))
        bidders = {bid_tenderer[b["id"]] for b in bids}
        if winner not in bidders:
            stats["drop_winner_without_initial_bid"] += 1
            continue
        cutoff = parse_time(record["tender_tenderPeriod_endDate"])
        if cutoff is None:
            stats["drop_no_deadline"] += 1
            continue
        prior_count, prior_mean = history.get(aid, (0, None))
        stats[f"linked_{link}"] += 1
        stats["winner_in_awards_suppliers"] += winner in awarded.get(mid, ())
        for bid in bids:
            amount = positive_int(bid["value_amount"])
            ratio = amount / budget if amount else None
            if ratio is None or not MIN_RATIO <= ratio <= MAX_RATIO:
                stats["drop_bid_ratio_out_of_range"] += 1
                continue
            dataset.append(
                {
                    "tender_id": mid,
                    "auction_id": aid,
                    "cutoff": cutoff,
                    "link": link,
                    "won": bid_tenderer[bid["id"]] == winner,
                    "features": BidFeatures(
                        price_ratio=ratio,
                        procurement_method=record["tender_procurementMethodDetails"] or UNKNOWN,
                        sector=record["tender_mainProcurementCategory"] or UNKNOWN,
                        region=UNKNOWN,  # no buyer region in main.csv
                        budget=budget,
                        buyer_prior_tenders=prior_count,
                        buyer_prior_mean_bidders=prior_mean,
                    ),
                }
            )
    return dataset, dict(stats)

def time_split(dataset: list[dict]) -> tuple[list[dict], list[dict], str]:
    """Whole tenders go to one side; earlier submission deadlines train, later test."""
    deadline = {}
    for row in dataset:
        key = row["tender_id"]
        deadline[key] = min(row["cutoff"], deadline.get(key, row["cutoff"]))
    ordered = sorted(deadline, key=lambda t: (deadline[t], t))
    n_train = int(len(ordered) * TRAIN_FRACTION)
    train_ids = set(ordered[:n_train])
    boundary = deadline[ordered[n_train]].isoformat()
    train = [r for r in dataset if r["tender_id"] in train_ids]
    test = [r for r in dataset if r["tender_id"] not in train_ids]
    return train, test, boundary

def within_auction_hit_rate(rows_: list[dict], scores: np.ndarray) -> dict:
    """Share of auctions where the top-scored bidder is the winner (tie: first)."""
    groups: dict[str, list[int]] = defaultdict(list)
    for i, row in enumerate(rows_):
        groups[row["auction_id"]].append(i)
    multi = [idx for idx in groups.values() if len(idx) > 1]
    hits = sum(rows_[max(idx, key=lambda i: scores[i])]["won"] for idx in multi)
    return {"auctions_with_2plus_bidders": len(multi), "hit_rate": round(hits / len(multi), 6)}

def summarise(rows_: list[dict]) -> dict:
    return {
        "rows": len(rows_),
        "tenders": len({r["tender_id"] for r in rows_}),
        "auctions": len({r["auction_id"] for r in rows_}),
        "win_rate": round(sum(r["won"] for r in rows_) / len(rows_), 6),
        "by_link": dict(Counter(r["link"] for r in rows_)),
    }

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--csv-dir", type=Path, default=CSV_DIR)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()

    ensure_csvs(args.archive, args.csv_dir)
    dataset, stats = build_dataset(args.csv_dir)
    train, test, boundary = time_split(dataset)
    check_feature_names(BidFeatures.model_fields)

    y_train = np.array([r["won"] for r in train], dtype=float)
    y_test = np.array([r["won"] for r in test], dtype=float)
    x_train = [r["features"] for r in train]
    x_test = [r["features"] for r in test]

    full = WinModel.fit(x_train, y_train, l2=L2)
    price_only = WinModel.fit(
        [BidFeatures(price_ratio=f.price_ratio, budget=f.budget) for f in x_train],
        y_train,
        l2=L2,
    )
    p_full = full.predict_proba(x_test)
    p_price = price_only.predict_proba(
        [BidFeatures(price_ratio=f.price_ratio, budget=f.budget) for f in x_test]
    )
    p_base = np.full(len(test), y_train.mean())
    neg_ratio = -np.array([f.price_ratio for f in x_test])

    example = x_test[0]
    curve = full.win_curve(example, [0.70, 0.80, 0.85, 0.90, 0.95, 1.00, 1.05])
    vn_rows, vn_award = load_vn_bids(VN_BIDS) if VN_BIDS.exists() else ([], {})

    result = {
        "task": "win_probability",
        "dataset": "Paraguay DNCP OCDS 2025, electronic reverse auctions, stage I offers",
        "source_archive": str(args.archive.relative_to(ROOT)).replace("\\", "/"),
        "purpose": "method validation only; not a Vietnam market estimate",
        "environment": f"python {platform.python_version()} numpy {np.__version__}",
        "config": {
            "model": "L2 logistic regression, Newton/IRLS",
            "l2": L2,
            "price_ratio_range": [MIN_RATIO, MAX_RATIO],
            "split": f"time-based by submission deadline, first {TRAIN_FRACTION:.0%} tenders "
            "train, rest test, grouped by tender",
            "seed": None,
            "features": full.encoder.feature_names,
        },
        "linkage_and_filters": stats,
        "split_boundary_deadline": boundary,
        "train": summarise(train),
        "test": summarise(test),
        "test_metrics": {
            "full_model": evaluate(y_test, p_full).model_dump(),
            "price_only_model": evaluate(y_test, p_price).model_dump(),
            "base_rate_baseline": evaluate(y_test, p_base).model_dump(),
            "raw_neg_price_ratio_auc": round(roc_auc(y_test, neg_ratio) or float("nan"), 6),
        },
        "within_auction_top1": {
            "full_model": within_auction_hit_rate(test, p_full),
            "lowest_initial_offer": within_auction_hit_rate(test, neg_ratio),
        },
        "coefficients_full_model": full.coefficients(),
        "price_ratio_weight_sign": "negative" if full.price_ratio_weight < 0 else "non-negative",
        "example_curve": {
            "features": example.model_dump(),
            "points": [p.model_dump() for p in curve],
        },
        "vietnam_coverage": vn_coverage(vn_rows, vn_award).model_dump() if vn_rows else None,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str), "utf-8")

    tm = result["test_metrics"]
    print(f"rows train={len(train)} test={len(test)} boundary={boundary}")
    for key in ("full_model", "price_only_model", "base_rate_baseline"):
        print(f"{key}: auc={tm[key]['roc_auc']} brier={tm[key]['brier']}")
    print(f"wrote {args.out}")

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    main()
