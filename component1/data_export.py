"""CSV export for road condition dataset."""
import argparse
import csv
import json
import sys
from pathlib import Path

from src.config import PROBLEM_TYPES

CLASS_LABELS = {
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


def export_to_csv(capture_dir, output_csv_path=None):
    json_files = sorted(capture_dir.glob("*.json"))

    rows = []
    for json_file in json_files:
        with open(json_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        txt_path = json_file.with_suffix(".txt")
        class_counts = (
            _count_labels(txt_path)
            if txt_path.exists()
            else {label: 0 for label in CLASS_LABELS.values()}
        )
        problem_types_list = data.get("problem_types", []) or [
            label for label, count in class_counts.items() if count > 0
        ]

        row = {
            "image_file": data.get("image_file", ""),
            "timestamp_iso": data.get("timestamp_iso", ""),
            "timestamp_utc": data.get("timestamp_utc", ""),
            "latitude": data.get("latitude", ""),
            "longitude": data.get("longitude", ""),
            "direction_degrees": data.get("direction_degrees", ""),
            "direction_cardinal": data.get("direction_cardinal", ""),
            "direction_source": data.get("direction_source", ""),
            "road_condition": data.get("road_condition", ""),
            "road_condition_classification": data.get(
                "road_condition_classification", ""
            ),
            "danger_score": data.get("danger_score", ""),
            "problem_types": ", ".join(problem_types_list) if problem_types_list else "",
            "potholes": class_counts.get("pothole", 0),
            "cracks": class_counts.get("crack", 0),
            "flooding": class_counts.get("flooding", 0),
            "construction": class_counts.get("construction_zone", 0),
            "debris": class_counts.get("debris", 0),
        }

        for class_name in CLASS_LABELS.values():
            row[class_name] = class_counts.get(class_name, 0)

        rows.append(row)

    if output_csv_path is None:
        output_csv_path = capture_dir.parent / f"{capture_dir.name}_dataset.csv"

    fieldnames = _unique(
        [
            "image_file",
            "timestamp_iso",
            "timestamp_utc",
            "latitude",
            "longitude",
            "direction_degrees",
            "direction_cardinal",
            "direction_source",
            "road_condition",
            "road_condition_classification",
            "danger_score",
            "problem_types",
        ]
        + PROBLEM_TYPES
        + list(CLASS_LABELS.values())
    )

    with open(output_csv_path, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Exported {len(rows)} records to {output_csv_path}")
    return len(rows)


def _count_labels(txt_path):
    counts = {label: 0 for label in CLASS_LABELS.values()}
    with open(txt_path, "r", encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split()
            if not parts:
                continue
            class_id = int(parts[0])
            class_name = CLASS_LABELS.get(class_id)
            if class_name:
                counts[class_name] += 1
    return counts


def _unique(seq):
    seen = set()
    result = []
    for item in seq:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def main():
    parser = argparse.ArgumentParser(
        description="Export image metadata from JSON files to CSV"
    )
    parser.add_argument(
        "directory", type=str, help="Directory containing JSON metadata files"
    )
    parser.add_argument(
        "-o",
        "--output",
        type=str,
        default=None,
        help="Output CSV file path (default: {directory}_dataset.csv)",
    )
    args = parser.parse_args()

    capture_dir = Path(args.directory).resolve()
    output_path = Path(args.output).resolve() if args.output else None
    count = export_to_csv(capture_dir, output_path)
    print(f"Exported {count} records")
    sys.exit(0)


if __name__ == "__main__":
    main()
