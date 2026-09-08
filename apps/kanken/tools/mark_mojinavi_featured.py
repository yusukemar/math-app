import csv
import html
import re
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "source" / "idioms.csv"
URLS = [("4級", "https://mojinavi.com/d/list-yoji-kanken-04"), ("5級", "https://mojinavi.com/d/list-yoji-kanken-05")]
REQUEST_INTERVAL_SECONDS = 2.0


def fetch(url):
    request = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; KankenHomeStudy/1.0)"})
    with urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", errors="replace")


def parse_idioms(content):
    pattern = re.compile(r'<ruby>\s*<a[^>]+href="[^"]+"[^>]*>\s*([^<]+)', re.IGNORECASE | re.DOTALL)
    return {html.unescape(match.group(1)).strip() for match in pattern.finditer(content)}


def main():
    listed_by_level = {}
    for index, (level, url) in enumerate(URLS):
        if index:
            time.sleep(REQUEST_INTERVAL_SECONDS)
        listed_by_level[level] = parse_idioms(fetch(url))

    with PATH.open("r", encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    fields = list(rows[0].keys()) if rows else ["id", "level", "idiom", "reading", "meaning", "source_url"]
    if "featured" not in fields:
        insert_at = fields.index("source_url") + 1 if "source_url" in fields else len(fields)
        fields.insert(insert_at, "featured")

    marked = 0
    for row in rows:
        levels = set(row.get("level", "").replace("・", " ").split())
        row["featured"] = "true" if any(row.get("idiom", "") in listed_by_level.get(level, set()) for level in levels) else "false"
        marked += row["featured"] == "true"

    with PATH.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows({field: row.get(field, "") for field in fields} for row in rows)

    counts = ", ".join(f"{level}:{len(values)}語" for level, values in listed_by_level.items())
    print(f"モジナビ一覧: {counts}")
    print(f"featured=true: {marked}/{len(rows)}語")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"フラグ付与に失敗しました: {error}")
        sys.exit(1)
