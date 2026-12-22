"""Generate reproducible BidNexus demo inputs without external sources."""

import argparse
import json
import random
from datetime import date, timedelta
from pathlib import Path

DEFAULT_SEED = 20261222
VERSION = 1
FIRST_DAY = date(2027, 1, 4)
COLLECTED_AT = "2026-12-22T00:00:00Z"
UNVERIFIED = "UNVERIFIED"


def window(start_day: int, days: int) -> dict[str, str]:
    start = FIRST_DAY + timedelta(days=start_day)
    end = start + timedelta(days=days)
    return {"start": f"{start}T00:00:00+07:00", "end": f"{end}T00:00:00+07:00"}


def generate_company(index: int, rng: random.Random) -> dict:
    staff = rng.randint(5, 28)
    equipment = rng.randint(1, 9)
    company_id = f"SYN-C{index:02d}"
    granted = index % 5 != 0
    shared_fields = ["availability", "similar_contracts", "certificates"] if granted else []
    return {
        "id": company_id,
        "name": f"Doanh nghiệp giả lập {index:02d}",
        "verification_status": UNVERIFIED,
        "similar_contracts": rng.randint(0, 4),
        "certificates": ["site-safety-demo"] if rng.random() < 0.7 else [],
        "availability": [
            {"resource_key": "staff", "unit": "person", "amount": staff, "window": window(0, 28)},
            {
                "resource_key": "floor-scrubber",
                "unit": "equipment_unit",
                "amount": equipment,
                "window": window(0, 28),
            },
        ],
        "existing_contracts": [
            {
                "id": f"{company_id}-CONTRACT-1",
                "window": window(rng.randrange(0, 15, 7), rng.choice([7, 14])),
                "staff": rng.randint(1, min(5, staff)),
                "equipment_units": rng.randint(0, equipment),
            },
        ],
        "consent": {
            "recipient": "synthetic-demo-workspace",
            "purpose": "candidate-evaluation",
            "window": window(0, 28),
            "status": "GRANTED" if granted else "NOT_GRANTED",
            "shared_fields": shared_fields,
        },
    }


def generate_tender(index: int, rng: random.Random) -> dict:
    tender_id = f"SYN-T{index:02d}"
    staff = rng.randint(4, 16)
    equipment = rng.randint(1, 4)
    revenue_vnd = rng.randrange(200, 901, 25) * 1_000_000
    cost_vnd = revenue_vnd * rng.randrange(67, 96) // 100
    return {
        "id": tender_id,
        "title": f"Gói vệ sinh cơ sở giả lập {index:02d}",
        "verification_status": UNVERIFIED,
        "window": window(rng.randrange(0, 15, 7), rng.choice([7, 14])),
        "workload_m2": staff * rng.randint(220, 480),
        "resources": {"staff": staff, "floor_scrubber_equipment_units": equipment},
        "revenue_vnd": revenue_vnd,
        "cost_vnd": cost_vnd,
        "requirements": [
            {"key": "staff", "minimum": staff, "mandatory": True, "scope": "AGGREGATE"},
            {
                "key": "floor-scrubber",
                "minimum": equipment,
                "mandatory": True,
                "scope": "PER_WORK_SHARE",
                "work_share": "floor-care",
            },
            {"key": "similar_contracts", "minimum": 1, "mandatory": True, "scope": "AGGREGATE"},
            {
                "key": "certificate",
                "value": "site-safety-demo",
                "mandatory": index % 2 == 0,
                "scope": "PER_MEMBER",
            },
        ],
    }


def generate(seed: int) -> dict:
    rng = random.Random(seed)
    return {
        "schema_version": VERSION,
        "generator": {"path": "data/generate_synthetic.py", "version": VERSION},
        "provenance": {
            "source_type": "synthetic",
            "synthetic": True,
            "seed": seed,
            "document_version": VERSION,
            "collected_at": COLLECTED_AT,
            "usage_permission": "First-party synthetic training and demo inputs",
            "verification_status": UNVERIFIED,
        },
        "companies": [generate_company(index, rng) for index in range(1, 21)],
        "tenders": [generate_tender(index, rng) for index in range(1, 9)],
        "scenarios": [
            {"id": "cost-increase", "cost_deltas_vnd": {"SYN-T01": 70_000_000}},
            {"id": "staff-shortage", "staff_delta": -4},
            {"id": "equipment-shortage", "equipment_units_delta": -2},
            {"id": "workload-increase", "workload_multiplier_bps": 12_500},
            {"id": "partner-withdrawal", "withdrawn_company_ids": ["SYN-C02"]},
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument(
        "--output", type=Path, default=Path(__file__).parent / "synthetic" / "generated-demo.json"
    )
    args = parser.parse_args()
    result = json.dumps(generate(args.seed), ensure_ascii=False, indent=2) + "\n"
    args.output.write_text(result, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
