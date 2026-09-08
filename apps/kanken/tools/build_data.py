import json
import sys
from pathlib import Path

from validate_data import validate_all

ROOT = Path(__file__).resolve().parents[1]


def build_idioms(idiom_rows, choice_rows):
    choices_by_id = {}
    for row in choice_rows:
        question_id = row["id"]
        position = int(row["position"])
        choices_by_id.setdefault(question_id, {})[position] = [
            row["answer"],
            row["distractor1"],
            row["distractor2"],
            row["distractor3"],
        ]

    idioms = []
    for row in idiom_rows:
        positions = choices_by_id.get(row["id"], {})
        idioms.append({
            "id": row["id"],
            "level": row["level"],
            "idiom": row["idiom"],
            "reading": row.get("reading", ""),
            "meaning": row["meaning"],
            "featured": row.get("featured", "false") == "true",
            "choicesByPosition": [positions[index] for index in range(4)] if row["id"] in choices_by_id else [],
        })
    return idioms


def write_javascript(path, variable, value):
    serialized = json.dumps(value, ensure_ascii=False, indent=4)
    path.write_text(f"window.{variable} = {serialized};\n", encoding="utf-8")


def build_kanji(kanji_rows):
    return [
        {
            "id": row["id"],
            "level": row["level"],
            "kanji": row["kanji"],
            "onYomi": row["on_yomi"],
            "kunYomi": row["kun_yomi"],
            "strokes": int(row["strokes"]),
            "radical": row["radical"],
        }
        for row in kanji_rows
    ]


def main():
    try:
        errors, idiom_rows, choice_rows, pair_rows, kanji_rows = validate_all()
    except (OSError, ValueError) as error:
        print(f"読み込みエラー: {error}")
        return 1
    if errors:
        print("データ検査に失敗したため生成を中止しました:")
        for error in errors:
            print(f"- {error}")
        return 1

    write_javascript(ROOT / "data.js", "kankenData", {"idioms": build_idioms(idiom_rows, choice_rows)})
    write_javascript(ROOT / "pairs.js", "kankenPairData", pair_rows)
    write_javascript(ROOT / "kanji.js", "kankenKanjiData", build_kanji(kanji_rows))
    print("data.js、pairs.js、kanji.js を生成しました")
    return 0


if __name__ == "__main__":
    sys.exit(main())
