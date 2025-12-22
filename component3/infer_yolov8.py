#!/usr/bin/env python
"""Run YOLOv8 inference on images and save visualized predictions.

Usage examples:
  python infer_yolov8.py --weights yolov8_runs/exp/weights/best.pt \
      --source combined_dataset/combined_dataset/obj_train_data

  python infer_yolov8.py --weights yolov8n.pt --list yolov8_artifacts/train_images.txt
"""

from __future__ import annotations

import argparse
import sys
from glob import glob
from pathlib import Path
from typing import Iterable, List

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="YOLOv8 inference helper")
    parser.add_argument(
        "--weights",
        required=True,
        help="Path to YOLOv8 weights (e.g., best.pt or yolov8n.pt)",
    )
    parser.add_argument(
        "--source",
        default="combined_dataset/combined_dataset/obj_train_data",
        help="Image file, directory, or glob pattern to run inference on.",
    )
    parser.add_argument(
        "--list",
        default="",
        help="Optional text file with one image path per line; overrides --source.",
    )
    parser.add_argument(
        "--output",
        default="yolov8_predictions",
        help="Directory to store annotated images (and optional txt labels).",
    )
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--conf", type=float, default=0.25)
    parser.add_argument("--iou", type=float, default=0.7)
    parser.add_argument("--device", default="", help="e.g., 0 or cpu")
    parser.add_argument(
        "--save-txt",
        action="store_true",
        help="Also save YOLO-format prediction txt files.",
    )
    return parser.parse_args()


def valid_images(paths: Iterable[Path]) -> List[Path]:
    imgs = []
    for p in paths:
        if p.suffix.lower() in IMAGE_EXTS and p.is_file():
            imgs.append(p)
    return sorted(imgs)


def load_from_list(list_path: Path) -> List[Path]:
    lines = [ln.strip() for ln in list_path.read_text().splitlines() if ln.strip()]
    return valid_images(Path(ln) for ln in lines)


def load_from_source(source: str) -> List[Path]:
    p = Path(source)
    if any(char in source for char in "*?["):
        return valid_images(Path(x) for x in glob(source))
    if p.is_dir():
        return valid_images(p.iterdir())
    if p.is_file():
        return valid_images([p])
    raise FileNotFoundError(f"Source not found: {source}")


def main() -> int:
    args = parse_args()

    if args.list:
        list_path = Path(args.list).expanduser().resolve()
        if not list_path.exists():
            print(f"List file not found: {list_path}", file=sys.stderr)
            return 1
        images = load_from_list(list_path)
    else:
        images = load_from_source(args.source)

    if not images:
        print("No images found to run inference on.", file=sys.stderr)
        return 1

    output_dir = Path(args.output).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    labels_dir = output_dir / "labels"
    if args.save_txt:
        labels_dir.mkdir(parents=True, exist_ok=True)

    try:
        from ultralytics import YOLO
    except Exception as exc:  # pragma: no cover - import guard
        print("Ultralytics is not installed. Install with: pip install ultralytics", file=sys.stderr)
        print(str(exc), file=sys.stderr)
        return 1

    model = YOLO(args.weights)

    print(f"Running inference on {len(images)} images...")
    for img_path in images:
        results = model.predict(
            source=str(img_path),
            imgsz=args.imgsz,
            conf=args.conf,
            iou=args.iou,
            device=args.device if args.device else None,
            save=False,
            verbose=False,
        )
        result = results[0]
        out_img = output_dir / f"{img_path.stem}_pred.jpg"
        result.save(filename=str(out_img))
        if args.save_txt:
            out_txt = labels_dir / f"{img_path.stem}.txt"
            result.save_txt(str(out_txt), save_conf=True)

    print(f"Done. Annotated images saved to: {output_dir}")
    if args.save_txt:
        print(f"Prediction labels saved to: {labels_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
