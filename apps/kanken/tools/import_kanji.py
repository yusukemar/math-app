import csv
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "source" / "kanji.csv"
URLS = [f"https://minkan.co.jp/others/ke4/page{page}/" for page in range(1, 5)]


class TableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_row = False
        self.in_cell = False
        self.row = []
        self.cell = []
        self.rows = []

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.in_row = True
            self.row = []
        elif tag == "td" and self.in_row:
            self.in_cell = True
            self.cell = []

    def handle_endtag(self, tag):
        if tag == "td" and self.in_cell:
            self.row.append("".join(self.cell).strip())
            self.in_cell = False
        elif tag == "tr" and self.in_row:
            if self.row:
                self.rows.append(self.row)
            self.in_row = False

    def handle_data(self, data):
        if self.in_cell:
            self.cell.append(data)


def fetch_rows(url):
    request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(request) as response:
        parser = TableParser()
        parser.feed(response.read().decode("utf-8"))
    return [row for row in parser.rows if len(row) == 5 and len(row[0]) == 1]


def clean_reading(value):
    return re.sub(r"\s+", "", value)


def main():
    rows = []
    for url in URLS:
        rows.extend(fetch_rows(url))

    if len(rows) != 313 or len({row[0] for row in rows}) != 313:
        raise RuntimeError(f"4級漢字を313字取得できませんでした: {len(rows)}字")

    with OUTPUT.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["id", "level", "kanji", "on_yomi", "kun_yomi", "strokes", "radical"])
        for index, row in enumerate(rows, start=1):
            strokes = row[3].replace("画", "")
            writer.writerow([
                f"kanji-{index:03d}",
                "4級",
                row[0],
                clean_reading(row[1]),
                clean_reading(row[2]),
                strokes,
                row[4],
            ])
    print(f"source/kanji.csv を生成しました: {len(rows)}字")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(f"漢字データの取得に失敗しました: {error}")
        sys.exit(1)
