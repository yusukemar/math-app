import csv
import html
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "source"
IDIOMS_OUTPUT = SOURCE / "idioms.csv"
CHOICES_OUTPUT = SOURCE / "idiom_choices.csv"
REQUEST_INTERVAL_SECONDS = 2.0
USER_AGENT = "Mozilla/5.0 (compatible; KankenHomeStudy/1.0)"
LIST_PAGES = [("4級", "https://yoji.jitenon.jp/cat/kyu4"), ("5級", "https://yoji.jitenon.jp/cat/kyu5")]


class RequestLimiter:
    def __init__(self, interval):
        self.interval = interval
        self.last_request = 0.0

    def wait(self):
        elapsed = time.monotonic() - self.last_request
        if elapsed < self.interval:
            time.sleep(self.interval - elapsed)

    def mark(self):
        self.last_request = time.monotonic()


class ListParser:
    ENTRY_PATTERN = re.compile(
        r'<a\s+href="([^"]+)"[^>]*>\s*<h3>\s*'
        r'<span\s+class="word">([^<]+)</span>\s*'
        r'<span\s+class="yomi">（([^）]+)）</span>',
        re.IGNORECASE | re.DOTALL,
    )

    @classmethod
    def parse(cls, content, base_url):
        entries = []
        for match in cls.ENTRY_PATTERN.finditer(content):
            entries.append({
                "idiom": html.unescape(match.group(2)).strip(),
                "reading": html.unescape(match.group(3)).strip(),
                "url": urljoin(base_url, html.unescape(match.group(1)).strip()),
            })
        return entries


def fetch(url, limiter):
    limiter.wait()
    request = Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urlopen(request, timeout=30) as response:
            content = response.read().decode("utf-8", errors="replace")
    finally:
        limiter.mark()
    return content


def first_sentence_from_detail(content):
    match = re.search(r'<meta\s+name="description"\s+content="([^"]+)"', content, re.IGNORECASE)
    if not match:
        match = re.search(r'<meta\s+content="([^"]+)"\s+name="description"', content, re.IGNORECASE)
    if not match:
        return ""
    description = html.unescape(match.group(1)).replace("\n", " ")
    meaning = re.search(r"とは、([^。]*。)", description)
    return meaning.group(1).strip() if meaning else ""


def collect_entries(limiter):
    entries_by_idiom = {}
    for level, list_url in LIST_PAGES:
        content = fetch(list_url, limiter)
        entries = ListParser.parse(content, list_url)
        if not entries:
            raise RuntimeError(f"一覧からデータを取得できませんでした: {list_url}")
        for entry in entries:
            record = entries_by_idiom.setdefault(entry["idiom"], {
                "idiom": entry["idiom"],
                "reading": entry["reading"],
                "levels": [],
                "url": entry["url"],
            })
            if level not in record["levels"]:
                record["levels"].append(level)
            if not record["reading"]:
                record["reading"] = entry["reading"]
            if record["url"] == "":
                record["url"] = entry["url"]
    return list(entries_by_idiom.values())


def scrape_meanings(entries, limiter):
    for index, entry in enumerate(entries, start=1):
        content = fetch(entry["url"], limiter)
        entry["meaning"] = first_sentence_from_detail(content)
        if not entry["meaning"]:
            print(f"警告: 意味を抽出できませんでした ({entry['idiom']}, {entry['url']})")
        if index % 25 == 0 or index == len(entries):
            print(f"個別ページ取得: {index}/{len(entries)}")


def write_sources(entries):
    with IDIOMS_OUTPUT.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["id", "level", "idiom", "reading", "meaning", "source_url"])
        writer.writeheader()
        for index, entry in enumerate(entries, start=1):
            writer.writerow({
                "id": f"idiom-{index:03d}",
                "level": "・".join(entry["levels"]),
                "idiom": entry["idiom"],
                "reading": entry["reading"],
                "meaning": entry.get("meaning", ""),
                "source_url": entry["url"],
            })

    with CHOICES_OUTPUT.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["id", "position", "answer", "distractor1", "distractor2", "distractor3"])


def main():
    limiter = RequestLimiter(REQUEST_INTERVAL_SECONDS)
    entries = collect_entries(limiter)
    print(f"一覧取得: {len(entries)}語（重複除外後）")
    scrape_meanings(entries, limiter)
    write_sources(entries)
    print(f"source/idioms.csv を再作成しました: {len(entries)}語")
    print("source/idiom_choices.csv はヘッダーのみで初期化しました")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("中断しました")
        sys.exit(130)
    except Exception as error:
        print(f"取得に失敗しました: {error}")
        sys.exit(1)
