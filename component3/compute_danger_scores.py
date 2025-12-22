#!/usr/bin/env python
"""Compute danger scores for YOLO-labeled images and output safe/hazardous classification."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

CLASS_LABELS: Dict[int, str] = {
    0: "pothole",
    1: "crack",
    2: "flooding",
    3: "construction_zone",
    4: "debris",
    5: "uneven_surface",
    6: "speed_bump",
    7: "road_patch",
    8: "manhole_cover",
    9: "sewage_drain",
}

CLASS_WEIGHTS: Dict[int, float] = {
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


def load_boxes(txt_path: Path) -> Iterable[Tuple[int, float]]:
    with txt_path.open("r", encoding="utf-8") as f:
        for raw in f:
            if not raw.strip():
                continue
            parts = raw.split()
            if len(parts) < 5:
                continue
            class_id_str, _x, _y, width_str, height_str = parts[:5]
            class_id = int(class_id_str)
            width = float(width_str)
            height = float(height_str)
            area = width * height
            weight = CLASS_WEIGHTS.get(class_id, 0.50)
            score = weight * area * AREA_SCALE
            yield class_id, score


def classify_score(score: float) -> str:
    if score < 8:
        return "safe"
    if score < 20:
        return "minor_issues"
    return "major_issues"


def process_folder(folder: Path) -> List[Tuple[str, float, str, bool]]:
    results: List[Tuple[str, float, str, bool]] = []
    for txt_path in sorted(folder.glob("*.txt")):
        base = txt_path.stem
        json_path = folder / f"{base}.json"

        total_score = sum(score for _, score in load_boxes(txt_path))
        condition = classify_score(total_score)
        is_hazardous = condition != "safe"

        if json_path.exists():
            with json_path.open("r", encoding="utf-8") as f:
                data = json.load(f)
            data["danger_score"] = round(total_score, 3)
            data["road_condition_classification"] = condition
            data["is_hazardous"] = is_hazardous
            with json_path.open("w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
                f.write("\n")

        results.append((base, round(total_score, 3), condition, is_hazardous))
    return results


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compute danger scores for YOLO-labeled images and classify safe/hazardous."
    )
    parser.add_argument(
        "folder",
        type=Path,
        help="Directory containing YOLO *.txt label files (and optional matching *.json).",
    )
    parser.add_argument(
        "--output-csv",
        type=Path,
        default=None,
        help="Optional path to write a CSV summary (base,score,condition,is_hazardous).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    folder: Path = args.folder
    if not folder.exists() or not folder.is_dir():
        raise SystemExit(f"Folder not found: {folder}")

    results = process_folder(folder)

    if args.output_csv:
        with args.output_csv.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["image_id", "danger_score", "condition", "is_hazardous"])
            writer.writerows(results)

    print(f"Updated {len(results)} files in {folder}")
    print("Top 5 by score:")
    for base, score, condition, is_hazardous in sorted(results, key=lambda x: x[1], reverse=True)[:5]:
        print(f"{base}: score={score}, condition={condition}, hazardous={is_hazardous}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
