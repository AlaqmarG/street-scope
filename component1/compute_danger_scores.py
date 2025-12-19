#!/usr/bin/env python3
"""Compute danger scores for YOLO-labeled road images."""

import argparse
import json
from pathlib import Path

CLASS_WEIGHTS = {
    0: 1.00,
    1: 0.35,
    2: 1.10,
    3: 0.90,
    4: 0.70,
    5: 0.60,
    6: 0.45,
    7: 0.40,
    8: 0.30,
    9: 0.25,
}

AREA_SCALE = 1000.0


def load_boxes(txt_path):
    with txt_path.open("r", encoding="utf-8") as f:
        for raw in f:
            if not raw.strip():
                continue
            class_id_str, _x, _y, width_str, height_str = raw.split()
            class_id = int(class_id_str)
            width = float(width_str)
            height = float(height_str)

            area = width * height
            weight = CLASS_WEIGHTS.get(class_id, 0.50)
            score = weight * area * AREA_SCALE
            yield class_id, score


def classify_score(score):
    if score < 8:
        return "safe"
    if score < 20:
        return "minor_issues"
    return "major_issues"


def process_folder(folder):
    results = []
    for txt_path in sorted(folder.glob("*.txt")):
        base = txt_path.stem
        json_path = folder / f"{base}.json"

        total_score = sum(score for _, score in load_boxes(txt_path))
        condition = classify_score(total_score)

        with json_path.open("r", encoding="utf-8") as f:
            data = json.load(f)

        data["danger_score"] = round(total_score, 3)
        data["road_condition_classification"] = condition

        with json_path.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            f.write("\n")

        results.append((base, data["danger_score"], condition))
    return results


def parse_args():
    parser = argparse.ArgumentParser(description="Compute danger scores for YOLO-labeled images.")
    parser.add_argument("folder", type=Path, 
                       help="Directory containing matching *.txt and *.json files")
    return parser.parse_args()


def main():
    args = parse_args()
    folder = args.folder

    results = process_folder(folder)
    print(sorted(results, key=lambda x: x[1], reverse=True))
    print(f"Updated {len(results)} JSON files in {folder}")


if __name__ == "__main__":
    main()
