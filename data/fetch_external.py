"""Tải các nguồn dữ liệu công khai đã chọn cho BidNexus, kèm checksum.

Chạy từ gốc repo:
    python data/fetch_external.py            # mọi nguồn, trừ nhóm --large
    python data/fetch_external.py --large    # thêm Paraguay DNCP (~236 MB)
    python data/fetch_external.py --only legal vibidlqa

File tải về nằm ngoài Git (xem .gitignore). Script ghi data/external/MANIFEST.json
với URL, kích thước, SHA-256 và ngày tải để tái lập. Đọc license từng nguồn trước khi
dùng để huấn luyện hoặc tái phân phối.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

DATA = Path(__file__).resolve().parent
HF = "https://huggingface.co/datasets"
CONGBAO = "https://congbaocdn.chinhphu.vn/CongBaoCP/VanBan/2025/8/45913"

# group, local path (relative to data/), url, license/terms, purpose
SOURCES: list[tuple[str, str, str, str, str]] = [
    # HSMT công khai dùng thử pipeline end-to-end (không phải E-HSMT theo TT79).
    ("tender", "tenders/raw/TNH-1658-2026/v1.pdf",
     "https://portal.tnh.com.vn/file/d3d628f3-5181-4859-a7c1-aa9fce61c758.pdf",
     "Tài liệu công khai của bên mời thầu; chỉ dùng nội bộ", "E2E: điều khoản, SLA, khối lượng"),
    # Văn bản pháp lý: căn cứ rule engine và bộ phát hiện điều khoản hạn chế cạnh tranh.
    ("legal", "external/legal/luat-dau-thau-22-2023.pdf",
     "https://phapluatviet.vn/wp-content/uploads/2025/01/LUAT-DAU-THAU-2023.pdf",
     "Văn bản QPPL (không thuộc đối tượng bảo hộ quyền tác giả); bản sao bên thứ ba",
     "Điều 16 khoản 6 điểm k, Điều 44 khoản 3"),
    ("legal", "external/legal/nd-214-2025.pdf",
     "https://cdn.thuvienphapluat.vn/phap-luat/2022-2/NTMH/04082025/nghi-dinh-214.pdf",
     "Văn bản QPPL; bản sao bên thứ ba", "Quy trình lựa chọn nhà thầu, kiến nghị"),
    *[
        ("legal", f"external/legal/tt-79-2025-part{i}.pdf", f"{CONGBAO}/{name}",
         "Văn bản QPPL; Công báo Chính phủ", "Mẫu E-HSMT, webform tiêu chí năng lực")
        for i, name in enumerate(
            [
                "58356-1-20251127-112879-2025-tt-btc.pdf",
                "58359-1-20251129-113079-2025-tt-btc.pdf",
                "58362-1-20251131-113279-2025-tt-btc.pdf",
                "58365-1-20251133-113479-2025-tt-btc.pdf",
                "58368-1-20251135-113679-2025-tt-btc.pdf",
            ],
            start=1,
        )
    ],
    ("legal", "external/legal/tt-168-2026.pdf",
     "https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/11/168-btc.signed.pdf",
     "Văn bản QPPL; cổng Chính phủ", "Sửa đổi mẫu hồ sơ, kiểm hiệu lực theo ngày"),
    # QA Luật Đấu thầu tiếng Việt: đánh giá trợ lý hỏi đáp (SmartBot/RAG).
    *[
        ("vibidlqa", f"external/vibidlqa/{split}.jsonl",
         f"{HF}/ntphuc149/ViBidLQA_v1/resolve/main/ViBidLQA_{split}.jsonl",
         "Apache-2.0 theo dataset card", "Eval QA pháp lý đấu thầu")
        for split in ("train", "val", "test")
    ],
    # Phân loại điều khoản năng lực / dấu hiệu hạn chế (tiếng Bồ Đào Nha): đối chiếu phương pháp.
    *[
        ("bidcorpus", f"external/bidcorpus-gold/{split}.parquet",
         f"{HF}/tcepi/bidCorpus/resolve/main/bidCorpus_gold/{split}-00000-of-00001.parquet",
         "Apache-2.0 theo dataset card", "Phương pháp phát hiện điều khoản hạn chế")
        for split in ("train", "validation", "test")
    ],
    # Dữ liệu bid-level có giá từng nhà thầu: kiểm phương pháp mô hình P(win). Không trộn với VN.
    ("large", "external/paraguay-dncp/2025.csv.tar.gz",
     "https://fastly.data.open-contracting.org/downloads/paraguay_dncp_records/4097/2025.csv.tar.gz",
     "Xem điều khoản DNCP tại data.open-contracting.org/en/publication/63",
     "Benchmark phương pháp P(win), không dùng làm số liệu Việt Nam"),
]


def fetch(url: str, target: Path) -> tuple[int, str]:
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(target.suffix + ".part")
    digest = hashlib.sha256()
    request = urllib.request.Request(url, headers={"User-Agent": "bidnexus-data-fetch/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response, partial.open("wb") as out:
        while chunk := response.read(1 << 20):
            digest.update(chunk)
            out.write(chunk)
    partial.replace(target)
    return target.stat().st_size, digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--large", action="store_true", help="thêm nguồn lớn (Paraguay DNCP)")
    parser.add_argument("--only", nargs="*", help="chỉ tải các nhóm này")
    parser.add_argument("--force", action="store_true", help="tải lại cả file đã có")
    args = parser.parse_args()

    manifest_path = DATA / "external" / "MANIFEST.json"
    manifest = json.loads(manifest_path.read_text("utf-8")) if manifest_path.exists() else {}
    failures = 0
    for group, rel, url, license_, purpose in SOURCES:
        if args.only and group not in args.only:
            continue
        if group == "large" and not (args.large or (args.only and "large" in args.only)):
            continue
        target = DATA / rel
        if target.exists() and not args.force and rel in manifest:
            print(f"skip  {rel}")
            continue
        try:
            size, sha = fetch(url, target)
        except Exception as exc:  # noqa: BLE001 - report and continue with other sources
            failures += 1
            print(f"FAIL  {rel}: {exc}", file=sys.stderr)
            continue
        manifest[rel] = {
            "group": group, "url": url, "bytes": size, "sha256": sha,
            "license": license_, "purpose": purpose,
            "downloaded_at": datetime.now(UTC).isoformat(timespec="seconds"),
        }
        print(f"ok    {rel}  {size / 1e6:.1f} MB")
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), "utf-8")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
