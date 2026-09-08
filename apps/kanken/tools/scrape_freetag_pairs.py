import csv
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "source" / "pairs.csv"
REQUEST_INTERVAL_SECONDS = 2.0
USER_AGENT = "Mozilla/5.0 (compatible; KankenHomeStudy/1.0)"
CATEGORIES = [
    ("4級", "対義語", "https://freetag.jp/kanken_4l_tai_{page}.xml"),
    ("4級", "類義語", "https://freetag.jp/kanken_4l_rui_{page}.xml"),
    ("5級", "対義語", "https://freetag.jp/kanken_5l_tai_{page}.xml"),
    ("5級", "類義語", "https://freetag.jp/kanken_5l_rui_{page}.xml"),
]


def fetch(url):
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=30) as response:
        return response.read()


def parse_page(content):
    root = ET.fromstring(content)
    pairs = []
    for item in root:
        question = (item.findtext("cntnt1") or "").strip()
        answer = (item.findtext("cntnt2") or "").strip()
        if not question or question == "-" or answer == "-" or " - " not in question:
            continue
        left, _ = question.split(" - ", 1)
        left = left.strip()
        if not left or "-" in left or "-" in answer:
            continue
        pairs.append((left, answer))
    return pairs


def main():
    rows = []
    seen = set()
    request_count = 0
    for level, kind, template in CATEGORIES:
        for page in range(1, 11):
            if request_count:
                time.sleep(REQUEST_INTERVAL_SECONDS)
            url = template.format(page=page)
            pairs = parse_page(fetch(url))
            request_count += 1
            for left, right in pairs:
                key = (level, kind, left, right)
                if key in seen:
                    continue
                seen.add(key)
                rows.append({
                    "id": f"pair-{len(rows) + 1:04d}",
                    "level": level,
                    "type": kind,
                    "a": left,
                    "b": right,
                    "source_url": url,
                })
            print(f"{level} {kind} page{page}: {len(pairs)}問")

    with OUTPUT.open("w", encoding="utf-8", newline="") as file:
        fields = ["id", "level", "type", "a", "b", "source_url"]
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"pairs.csvを再作成しました: {len(rows)}組")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("中断しました")
        sys.exit(130)
    except Exception as error:
        print(f"対義語・類義語の取得に失敗しました: {error}")
        sys.exit(1)
