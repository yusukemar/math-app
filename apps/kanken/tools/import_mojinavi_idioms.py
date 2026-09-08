import csv
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "source" / "idioms.csv"
URLS = [("4級", "https://mojinavi.com/d/list-yoji-kanken-04"), ("5級", "https://mojinavi.com/d/list-yoji-kanken-05")]


class TableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_row = False
        self.in_cell = False
        self.in_ruby = False
        self.in_rt = False
        self.cell = []
        self.row = []
        self.rows = []
        self.reading = []

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.in_row = True
            self.row = []
        elif tag == "td" and self.in_row:
            self.in_cell = True
            self.cell = []
            self.reading = []
        elif tag == "ruby" and self.in_cell:
            self.in_ruby = True
        elif tag == "rt" and self.in_ruby:
            self.in_rt = True

    def handle_endtag(self, tag):
        if tag == "rt":
            self.in_rt = False
        elif tag == "ruby":
            self.in_ruby = False
        elif tag == "td" and self.in_cell:
            name = "".join(self.cell).strip()
            reading = "".join(self.reading).strip()
            if name:
                self.row.append((name, reading))
            self.in_cell = False
        elif tag == "tr" and self.in_row:
            self.rows.extend(self.row)
            self.in_row = False

    def handle_data(self, data):
        if not self.in_cell:
            return
        if self.in_rt:
            self.reading.append(data)
        else:
            self.cell.append(data)


def fetch(url):
    request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(request) as response:
        parser = TableParser()
        parser.feed(response.read().decode("utf-8"))
    return parser.rows


def main():
    source = {}
    for level, url in URLS:
        for idiom, reading in fetch(url):
            source.setdefault(idiom, (level, reading))

    with OUTPUT.open("r", encoding="utf-8-sig", newline="") as file:
        existing = list(csv.DictReader(file))

    by_idiom = {row["idiom"]: row for row in existing}
    next_id = max([int(re.search(r"(\d+)$", row["id"]).group(1)) for row in existing] or [0]) + 1
    for idiom, (level, reading) in source.items():
        if idiom in by_idiom:
            by_idiom[idiom]["reading"] = reading
            continue
        row = {"id": f"idiom-{next_id:03d}", "level": level, "idiom": idiom, "reading": reading, "meaning": ""}
        by_idiom[idiom] = row
        next_id += 1

    fields = ["id", "level", "idiom", "reading", "meaning"]
    with OUTPUT.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows({field: row.get(field, "") for field in fields} for row in by_idiom.values())
    print(f"source/idioms.csv を更新しました: {len(by_idiom)}語")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"四字熟語の取得に失敗しました: {error}")
        sys.exit(1)
