import csv
import hashlib
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "source"
IDIOMS_PATH = SOURCE / "idioms.csv"
KANJI_PATH = SOURCE / "kanji.csv"
OVERRIDES_PATH = SOURCE / "idiom_choice_overrides.csv"
OUTPUT_PATH = SOURCE / "idiom_choices.csv"
FIELDS = ["id", "position", "answer", "distractor1", "distractor2", "distractor3"]


def read_csv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def stable_seed(question_id, position):
    digest = hashlib.sha256(f"{question_id}:{position}".encode("utf-8")).hexdigest()
    return int(digest[:16], 16)


def reading_tokens(row):
    values = f"{row.get('on_yomi', '')}・{row.get('kun_yomi', '')}"
    return {token for token in values.replace("・", " ").split() if token}


def load_kanji():
    rows = read_csv(KANJI_PATH)
    by_character = {row["kanji"]: row for row in rows}
    by_reading = {}
    for row in rows:
        for token in reading_tokens(row):
            by_reading.setdefault(token, set()).add(row["kanji"])
    return by_character, by_reading


def load_overrides():
    if not OVERRIDES_PATH.exists():
        return {}
    return {
        (row["id"], int(row["position"])): [
            row["answer"], row["distractor1"], row["distractor2"], row["distractor3"]
        ]
        for row in read_csv(OVERRIDES_PATH)
    }


def candidate_score(answer, candidate, idiom_characters, by_character, by_reading):
    if candidate == answer or candidate in idiom_characters:
        return -1
    answer_row = by_character.get(answer, {})
    candidate_row = by_character.get(candidate, {})
    score = 0
    answer_readings = reading_tokens(answer_row)
    candidate_readings = reading_tokens(candidate_row)
    score += 50 * len(answer_readings & candidate_readings)
    if answer_row.get("radical") and answer_row.get("radical") == candidate_row.get("radical"):
        score += 8
    if answer_row.get("strokes") and answer_row.get("strokes") == candidate_row.get("strokes"):
        score += 3
    for reading in answer_readings:
        if candidate in by_reading.get(reading, set()):
            score += 20
    return score


def make_choices(question, position, by_character, by_reading, character_pool):
    answer = list(question["idiom"])[position]
    idiom_characters = set(question["idiom"])
    ranked = []
    for candidate in character_pool:
        score = candidate_score(answer, candidate, idiom_characters, by_character, by_reading)
        if score >= 0:
            ranked.append((score, candidate))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    top_score = ranked[0][0] if ranked else 0
    top = [candidate for score, candidate in ranked if score == top_score]
    randomizer = random.Random(stable_seed(question["id"], position))
    randomizer.shuffle(top)
    selected = top[:3]
    if len(selected) < 3:
        remaining = [candidate for _, candidate in ranked if candidate not in selected]
        randomizer.shuffle(remaining)
        selected.extend(remaining[:3 - len(selected)])
    if len(selected) < 3:
        raise ValueError(f"誤答候補が3字ありません: {question['id']} position={position}")
    return [answer, *selected]


def main():
    idiom_rows = read_csv(IDIOMS_PATH)
    by_character, by_reading = load_kanji()
    character_pool = sorted({character for row in idiom_rows for character in row["idiom"]} | set(by_character))
    overrides = load_overrides()
    output = []
    overridden = 0

    for question in idiom_rows:
        for position, answer in enumerate(question["idiom"]):
            key = (question["id"], position)
            choices = overrides.get(key) or make_choices(question, position, by_character, by_reading, character_pool)
            if choices[0] != answer or len(choices) != 4 or len(set(choices)) != 4:
                raise ValueError(f"選択肢が不正です: {question['id']} position={position}")
            if key in overrides:
                overridden += 1
            output.append(dict(zip(FIELDS, [question["id"], position, *choices])))

    with OUTPUT_PATH.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(output)
    print(f"idiom_choices.csvを生成しました: {len(idiom_rows)}語 / {len(output)}行")
    print(f"手動上書き: {overridden}行")


if __name__ == "__main__":
    main()
