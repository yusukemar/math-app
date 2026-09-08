import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "source"


def read_csv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def load_source():
    return (
        read_csv(SOURCE / "idioms.csv"),
        read_csv(SOURCE / "idiom_choices.csv"),
        read_csv(SOURCE / "pairs.csv"),
        read_csv(SOURCE / "kanji.csv"),
    )


def validate_idioms(idiom_rows, choice_rows):
    errors = []
    idiom_ids = [row.get("id", "") for row in idiom_rows]

    if len(idiom_ids) != len(set(idiom_ids)):
        errors.append("idioms.csv: idが重複しています")

    choices_by_id = {}
    for row in choice_rows:
        question_id = row.get("id", "")
        try:
            position = int(row.get("position", ""))
        except ValueError:
            errors.append(f"idiom_choices.csv: positionが不正です ({question_id})")
            continue
        choices_by_id.setdefault(question_id, {})[position] = [
            row.get("answer", ""),
            row.get("distractor1", ""),
            row.get("distractor2", ""),
            row.get("distractor3", ""),
        ]

    for row in idiom_rows:
        question_id = row.get("id", "")
        idiom = row.get("idiom", "")
        if not question_id or not row.get("level") or not idiom:
            errors.append(f"idioms.csv: 必須項目が空です ({question_id or 'idなし'})")
        if row.get("featured", "") not in ("true", "false"):
            errors.append(f"idioms.csv: featuredはtrueまたはfalseにしてください ({question_id})")
        characters = list(idiom)
        if len(characters) != 4:
            errors.append(f"idioms.csv: 四字熟語が4文字ではありません ({question_id})")

        positions = choices_by_id.get(question_id, {})
        if not positions:
            continue
        if set(positions) != {0, 1, 2, 3}:
            errors.append(f"idiom_choices.csv: 0から3までの4位置が必要です ({question_id})")
            continue
        for position, choices in positions.items():
            if any(not choice for choice in choices):
                errors.append(f"idiom_choices.csv: 空の選択肢があります ({question_id}, {position})")
            if len(set(choices)) != 4:
                errors.append(f"idiom_choices.csv: 選択肢が重複しています ({question_id}, {position})")
            if position < len(characters) and choices[0] != characters[position]:
                errors.append(f"idiom_choices.csv: 正解が四字熟語と一致しません ({question_id}, {position})")

    unknown_choice_ids = set(choices_by_id) - set(idiom_ids)
    for question_id in sorted(unknown_choice_ids):
        errors.append(f"idiom_choices.csv: 存在しないidです ({question_id})")
    return errors


def validate_pairs(pair_rows):
    errors = []
    pair_ids = [row.get("id", "") for row in pair_rows]
    if len(pair_ids) != len(set(pair_ids)):
        errors.append("pairs.csv: idが重複しています")
    for row in pair_rows:
        question_id = row.get("id", "")
        if not all(row.get(key) for key in ("id", "level", "type", "a", "b")):
            errors.append(f"pairs.csv: 必須項目が空です ({question_id or 'idなし'})")
        if row.get("type") not in ("対義語", "類義語"):
            errors.append(f"pairs.csv: typeが不正です ({question_id})")
        if row.get("a") == row.get("b"):
            errors.append(f"pairs.csv: aとbが同じです ({question_id})")
    return errors


def validate_kanji(kanji_rows):
    errors = []
    kanji_ids = [row.get("id", "") for row in kanji_rows]
    characters = [row.get("kanji", "") for row in kanji_rows]
    if len(kanji_ids) != len(set(kanji_ids)):
        errors.append("kanji.csv: idが重複しています")
    if len(characters) != len(set(characters)):
        errors.append("kanji.csv: 漢字が重複しています")
    for row in kanji_rows:
        question_id = row.get("id", "")
        if not all(row.get(key) for key in ("id", "level", "kanji", "strokes", "radical")):
            errors.append(f"kanji.csv: 必須項目が空です ({question_id or 'idなし'})")
        if len(row.get("kanji", "")) != 1:
            errors.append(f"kanji.csv: 漢字が1文字ではありません ({question_id})")
        try:
            if int(row.get("strokes", "")) <= 0:
                errors.append(f"kanji.csv: 総画数が不正です ({question_id})")
        except ValueError:
            errors.append(f"kanji.csv: 総画数が数値ではありません ({question_id})")
    if len(kanji_rows) != 313:
        errors.append(f"kanji.csv: 4級漢字は313字必要です ({len(kanji_rows)}字)")
    return errors


def validate_all():
    idiom_rows, choice_rows, pair_rows, kanji_rows = load_source()
    errors = validate_idioms(idiom_rows, choice_rows)
    errors.extend(validate_pairs(pair_rows))
    errors.extend(validate_kanji(kanji_rows))
    return errors, idiom_rows, choice_rows, pair_rows, kanji_rows


def main():
    try:
        errors, _, _, _, _ = validate_all()
    except (OSError, csv.Error) as error:
        print(f"読み込みエラー: {error}")
        return 1
    if errors:
        print("データ検査に失敗しました:")
        for error in errors:
            print(f"- {error}")
        return 1
    print("データ検査に成功しました")
    return 0


if __name__ == "__main__":
    sys.exit(main())
