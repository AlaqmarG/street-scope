#!/usr/bin/env python
"""Train a YOLOv8 model on the road-condition dataset.

Notes:
- Uses provided train/val/test lists by default; validation runs when a val list exists.
- Generates cleaned absolute-path train/val/test lists plus data.yaml under yolov8_artifacts/.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}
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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="YOLOv8 training script for road-condition detection."
    )
    parser.add_argument(
        "--dataset-dir",
        default="dataset-final-hopefully/dataset-copy",
        help="Root folder that contains obj_train_data, obj_test_data, and obj.names.",
    )
    parser.add_argument(
        "--names-file",
        default="obj.names",
        help="Class names file relative to --dataset-dir.",
    )
    parser.add_argument(
        "--model",
        default="yolov8n.pt",
        help="Pretrained YOLOv8 checkpoint to fine-tune.",
    )
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--device", default="", help="e.g., 0 or cpu")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--patience", type=int, default=100, help="Early-stopping patience (epochs).")
    parser.add_argument(
        "--artifacts-dir",
        default="yolov8_artifacts",
        help="Where to write data.yaml and image lists.",
    )
    parser.add_argument(
        "--project-dir",
        default="yolov8_runs",
        help="Training outputs folder for Ultralytics.",
    )
    parser.add_argument("--run-name", default="exp")

    # Validation/test lists; defaults point to provided files. Validation ON by default.
    parser.add_argument(
        "--use-val",
        action="store_true",
        default=True,
        help="Enable validation (default: on when val.txt exists).",
    )
    parser.add_argument(
        "--train-list",
        default="train.txt",
        help="Text file listing training image paths (relative or absolute).",
    )
    parser.add_argument(
        "--val-list",
        default="val.txt",
        help="Text file listing validation image paths.",
    )
    parser.add_argument(
        "--test-list",
        default="test.txt",
        help="Text file listing test image paths (optional).",
    )

    # Simple augmentation knobs (Ultralytics uses sensible defaults as well).
    parser.add_argument("--degrees", type=float, default=5.0)
    parser.add_argument("--translate", type=float, default=0.1)
    parser.add_argument("--scale", type=float, default=0.5)
    parser.add_argument("--shear", type=float, default=0.0)
    parser.add_argument("--fliplr", type=float, default=0.5)
    parser.add_argument("--mosaic", type=float, default=1.0)
    parser.add_argument("--mixup", type=float, default=0.0)

    # Binary danger-score evaluation settings.
    parser.add_argument(
        "--danger-eval",
        action="store_true",
        default=True,
        help="Run binary (safe vs hazardous) evaluation on train/val/test lists after training.",
    )
    parser.add_argument(
        "--danger-conf",
        type=float,
        default=0.25,
        help="Confidence threshold for binary scoring inference.",
    )
    parser.add_argument(
        "--danger-iou",
        type=float,
        default=0.7,
        help="IoU threshold for binary scoring inference.",
    )
    parser.add_argument(
        "--danger-batch",
        type=int,
        default=16,
        help="Batch size for binary scoring inference.",
    )
    parser.add_argument(
        "--binary-eval",
        action="store_true",
        default=True,
        help="Run binary (hazard present vs safe) classification metrics on train/val/test.",
    )
    parser.add_argument(
        "--binary-conf",
        type=float,
        default=0.25,
        help="Confidence threshold for binary classification inference.",
    )
    parser.add_argument(
        "--binary-iou",
        type=float,
        default=0.7,
        help="IoU threshold for binary classification inference.",
    )
    parser.add_argument(
        "--binary-batch",
        type=int,
        default=16,
        help="Batch size for binary classification inference.",
    )

    return parser.parse_args()


def norm_path(path: Path) -> str:
    return path.resolve().as_posix()


def read_class_names(names_path: Path) -> list[str]:
    names = [line.strip() for line in names_path.read_text().splitlines() if line.strip()]
    if not names:
        raise ValueError(f"No class names found in {names_path}")
    return names


def resolve_image_path(path_str: str, dataset_dir: Path) -> Path:
    p = Path(path_str.strip())
    if p.is_absolute():
        return p
    candidate = dataset_dir / p
    if candidate.exists():
        return candidate
    s = str(p).replace("\\", "/")
    if s.startswith("data/"):
        candidate = dataset_dir / s.split("data/", 1)[1]
        if candidate.exists():
            return candidate
    if s.startswith("./"):
        candidate = dataset_dir / s[2:]
        if candidate.exists():
            return candidate
    return dataset_dir / p


def load_image_list(list_path: Path, dataset_dir: Path) -> list[Path]:
    if not list_path.exists():
        raise FileNotFoundError(f"List file not found: {list_path}")
    images = []
    for line in list_path.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        img_path = resolve_image_path(line, dataset_dir)
        if img_path.suffix.lower() not in IMAGE_EXTS:
            continue
        images.append(img_path)
    if not images:
        raise FileNotFoundError(f"No valid images found from list: {list_path}")
    missing = [p for p in images if not p.exists()]
    if missing:
        sample = "\n".join(str(p) for p in missing[:5])
        raise FileNotFoundError(
            f"Some listed images do not exist (first 5 shown):\n{sample}"
        )
    return images


def write_list(list_path: Path, images: list[Path]) -> None:
    list_path.write_text("\n".join(norm_path(p) for p in images) + "\n")


def classify_score(score: float) -> str:
    if score < 8:
        return "safe"
    if score < 20:
        return "minor_issues"
    return "major_issues"


def chunked(seq: list[Path], n: int) -> list[list[Path]]:
    return [seq[i : i + n] for i in range(0, len(seq), n)]


def load_gt_hazard(image_path: Path) -> bool:
    label_path = image_path.with_suffix(".txt")
    if not label_path.exists():
        return False
    lines = [ln.strip() for ln in label_path.read_text().splitlines() if ln.strip()]
    return len(lines) > 0


def danger_score_from_labels(label_path: Path) -> float:
    """Compute danger score from a YOLO label file (normalized coords)."""
    if not label_path.exists():
        return 0.0
    total = 0.0
    for ln in label_path.read_text().splitlines():
        parts = ln.strip().split()
        if len(parts) < 5:
            continue
        cls_id = int(parts[0])
        width = float(parts[3])
        height = float(parts[4])
        weight = CLASS_WEIGHTS.get(cls_id, 0.5)
        total += weight * width * height * AREA_SCALE
    return total


def run_danger_eval(
    model,
    image_paths: list[Path],
    output_csv: Path,
    imgsz: int,
    device: str | None,
    conf: float,
    iou: float,
    batch: int,
) -> dict:
    total = len(image_paths)
    safe = 0
    hazardous = 0
    rows = []

    for batch_paths in chunked(image_paths, batch):
        results = model.predict(
            source=[str(p) for p in batch_paths],
            imgsz=imgsz,
            device=device if device else None,
            conf=conf,
            iou=iou,
            verbose=False,
        )
        for res in results:
            h, w = res.orig_shape
            total_score = 0.0
            for box in res.boxes:
                cls_id = int(box.cls.item())
                weight = CLASS_WEIGHTS.get(cls_id, 0.5)
                xyxy = box.xyxy[0]
                width = (xyxy[2] - xyxy[0]).item() / w
                height = (xyxy[3] - xyxy[1]).item() / h
                total_score += weight * width * height * AREA_SCALE
            condition = classify_score(total_score)
            is_hazardous = condition != "safe"
            if is_hazardous:
                hazardous += 1
            else:
                safe += 1
            rows.append(
                (
                    Path(res.path).stem,
                    round(total_score, 3),
                    condition,
                    is_hazardous,
                )
            )

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", encoding="utf-8") as f:
        f.write("image_id,danger_score,condition,is_hazardous\n")
        for row in rows:
            f.write(f"{row[0]},{row[1]},{row[2]},{row[3]}\n")

    return {
        "total": total,
        "safe": safe,
        "hazardous": hazardous,
        "safe_pct": round((safe / total) * 100, 2) if total else 0.0,
        "hazardous_pct": round((hazardous / total) * 100, 2) if total else 0.0,
        "csv": output_csv,
    }


def run_binary_eval(
    model,
    image_paths: list[Path],
    output_csv: Path,
    imgsz: int,
    device: str | None,
    conf: float,
    iou: float,
    batch: int,
) -> dict:
    rows = []
    counts = {"tp": 0, "fp": 0, "tn": 0, "fn": 0}
    danger_threshold = 8.0
    for batch_paths in chunked(image_paths, batch):
        results = model.predict(
            source=[str(p) for p in batch_paths],
            imgsz=imgsz,
            device=device if device else None,
            conf=conf,
            iou=iou,
            verbose=False,
        )
        for res in results:
            # Predicted danger score from model boxes
            h, w = res.orig_shape
            pred_score = 0.0
            for box in res.boxes:
                cls_id = int(box.cls.item())
                weight = CLASS_WEIGHTS.get(cls_id, 0.5)
                xyxy = box.xyxy[0]
                width = (xyxy[2] - xyxy[0]).item() / w
                height = (xyxy[3] - xyxy[1]).item() / h
                pred_score += weight * width * height * AREA_SCALE
            pred_hazard = pred_score >= danger_threshold

            # Ground truth danger score from label file
            img_path = Path(res.path)
            gt_score = danger_score_from_labels(img_path.with_suffix(".txt"))
            gt_hazard = gt_score >= danger_threshold

            if pred_hazard and gt_hazard:
                counts["tp"] += 1
            elif pred_hazard and not gt_hazard:
                counts["fp"] += 1
            elif not pred_hazard and not gt_hazard:
                counts["tn"] += 1
            else:
                counts["fn"] += 1
            rows.append(
                (
                    Path(res.path).stem,
                    round(gt_score, 3),
                    gt_hazard,
                    round(pred_score, 3),
                    pred_hazard,
                )
            )

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", encoding="utf-8") as f:
        f.write("image_id,gt_danger_score,gt_hazard,pred_danger_score,pred_hazard\n")
        for row in rows:
            f.write(f"{row[0]},{row[1]},{row[2]},{row[3]},{row[4]}\n")

    tp = counts["tp"]
    fp = counts["fp"]
    tn = counts["tn"]
    fn = counts["fn"]
    total = tp + fp + tn + fn
    acc = (tp + tn) / total if total else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0

    return {
        "total": total,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "accuracy": round(acc, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "csv": output_csv,
    }


def write_data_yaml(
    yaml_path: Path,
    train_list: Path,
    names: list[str],
    val_list: Path | None = None,
    test_list: Path | None = None,
) -> None:
    lines = []
    lines.append(f"path: \"{norm_path(yaml_path.parent)}\"")
    lines.append(f"train: \"{norm_path(train_list)}\"")
    if val_list is not None:
        lines.append(f"val: \"{norm_path(val_list)}\"")
    if test_list is not None:
        lines.append(f"test: \"{norm_path(test_list)}\"")
    lines.append(f"nc: {len(names)}")
    lines.append("names:")
    for idx, name in enumerate(names):
        lines.append(f"  {idx}: {name}")
    yaml_path.write_text("\n".join(lines) + "\n")


def main() -> int:
    args = parse_args()

    dataset_dir = Path(args.dataset_dir).resolve()
    names_path = dataset_dir / args.names_file

    if not names_path.exists():
        print(f"Names file not found: {names_path}", file=sys.stderr)
        return 1

    names = read_class_names(names_path)

    artifacts_dir = Path(args.artifacts_dir).resolve()
    artifacts_dir.mkdir(parents=True, exist_ok=True)

    train_src = Path(args.train_list).resolve() if args.train_list else None
    if train_src is None or not train_src.exists():
        candidate = dataset_dir / args.train_list
        train_src = candidate if candidate.exists() else dataset_dir / "train.txt"
    train_images = load_image_list(train_src, dataset_dir)
    missing_labels = [p for p in train_images if not p.with_suffix(".txt").exists()]
    if missing_labels:
        sample = "\n".join(str(p) for p in missing_labels[:5])
        print(
            "Missing label files for some training images (first 5 shown):\n" + sample,
            file=sys.stderr,
        )
        return 1

    train_list = artifacts_dir / "train_images.txt"
    write_list(train_list, train_images)

    val_list_src = Path(args.val_list).resolve() if args.val_list else None
    if (val_list_src is None or not val_list_src.exists()) and args.val_list:
        candidate = dataset_dir / args.val_list
        if candidate.exists():
            val_list_src = candidate
    val_images = None
    if val_list_src and val_list_src.exists():
        val_images = load_image_list(val_list_src, dataset_dir)
    val_list_out = None
    if val_images:
        val_list_out = artifacts_dir / "val_images.txt"
        write_list(val_list_out, val_images)
    else:
        val_list_out = train_list  # placeholder to satisfy YOLO data schema

    test_list_src = Path(args.test_list).resolve() if args.test_list else None
    if test_list_src is None or not test_list_src.exists():
        candidate = dataset_dir / args.test_list
        test_list_src = candidate if candidate.exists() else dataset_dir / "test.txt"
    test_list_out = None
    if test_list_src and test_list_src.exists():
        test_images = load_image_list(test_list_src, dataset_dir)
        missing_test_labels = [p for p in test_images if not p.with_suffix(".txt").exists()]
        if missing_test_labels:
            sample = "\n".join(str(p) for p in missing_test_labels[:5])
            print(
                "Missing label files for some test images (first 5 shown):\n" + sample,
                file=sys.stderr,
            )
            return 1
        test_list_out = artifacts_dir / "test_images.txt"
        write_list(test_list_out, test_images)

    use_val = args.use_val and val_images is not None

    print(
        f"Dataset split sizes -> train: {len(train_images)}, "
        f"val: {len(val_images) if val_images else 0}, "
        f"test: {len(test_images) if test_list_out else 0}"
    )

    data_yaml = artifacts_dir / "data.yaml"
    write_data_yaml(
        data_yaml,
        train_list,
        names,
        val_list=val_list_out,
        test_list=test_list_out,
    )

    try:
        from ultralytics import YOLO
    except Exception as exc:
        print(
            "Ultralytics is not installed. Install with: pip install ultralytics",
            file=sys.stderr,
        )
        print(str(exc), file=sys.stderr)
        return 1

    train_args = {
        "data": str(data_yaml),
        "epochs": args.epochs,
        "imgsz": args.imgsz,
        "batch": args.batch,
        "project": norm_path(Path(args.project_dir)),
        "name": args.run_name,
        "seed": args.seed,
        "val": use_val,
        "patience": args.patience,
        "degrees": args.degrees,
        "translate": args.translate,
        "scale": args.scale,
        "shear": args.shear,
        "fliplr": args.fliplr,
        "mosaic": args.mosaic,
        "mixup": args.mixup,
        "exist_ok": True,
    }
    if args.device:
        train_args["device"] = args.device

    model = YOLO(args.model)
    model.train(**train_args)

    # Optional val run with plots (for confusion matrix/PR curves) if a val split exists.
    if val_images:
        model.val(data=str(data_yaml), split="val", plots=True, save_json=True)

    # Test evaluation with plots and json for full metrics.
    if test_list_out is not None:
        model.val(data=str(data_yaml), split="test", plots=True, save_json=True)

    if args.binary_eval:
        binary_summary = {}
        splits = [
            ("train", train_list),
            ("val", val_list_out if val_images is not None else None),
            ("test", test_list_out),
        ]
        for split_name, list_path in splits:
            if not list_path:
                continue
            split_images = [Path(p.strip()) for p in list_path.read_text().splitlines() if p.strip()]
            if not split_images:
                continue
            out_csv = artifacts_dir / f"{split_name}_binary_eval.csv"
            stats = run_binary_eval(
                model,
                split_images,
                out_csv,
                imgsz=args.imgsz,
                device=args.device if args.device else None,
                conf=args.binary_conf,
                iou=args.binary_iou,
                batch=args.binary_batch,
            )
            binary_summary[split_name] = stats

        if binary_summary:
            total_all = sum(v["total"] for v in binary_summary.values())
            tp_all = sum(v["tp"] for v in binary_summary.values())
            fp_all = sum(v["fp"] for v in binary_summary.values())
            tn_all = sum(v["tn"] for v in binary_summary.values())
            fn_all = sum(v["fn"] for v in binary_summary.values())
            acc = (tp_all + tn_all) / total_all if total_all else 0.0
            precision = tp_all / (tp_all + fp_all) if (tp_all + fp_all) else 0.0
            recall = tp_all / (tp_all + fn_all) if (tp_all + fn_all) else 0.0
            f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
            binary_summary["overall"] = {
                "total": total_all,
                "tp": tp_all,
                "fp": fp_all,
                "tn": tn_all,
                "fn": fn_all,
                "accuracy": round(acc, 4),
                "precision": round(precision, 4),
                "recall": round(recall, 4),
                "f1": round(f1, 4),
                "csv": None,
            }

        print("Binary hazard classification summary (safe vs hazardous):")
        for split_name, stats in binary_summary.items():
            print(
                f"{split_name}: total={stats['total']} "
                f"tp={stats['tp']} fp={stats['fp']} tn={stats['tn']} fn={stats['fn']} "
                f"acc={stats['accuracy']} prec={stats['precision']} "
                f"rec={stats['recall']} f1={stats['f1']} "
                f"csv={stats['csv']}"
            )

    if args.danger_eval:
        danger_summary = {}
        splits = [
            ("train", train_list),
            ("val", val_list_out if val_images is not None else None),
            ("test", test_list_out),
        ]
        for split_name, list_path in splits:
            if not list_path:
                continue
            split_images = [Path(p.strip()) for p in list_path.read_text().splitlines() if p.strip()]
            if not split_images:
                continue
            out_csv = artifacts_dir / f"{split_name}_danger_scores.csv"
            stats = run_danger_eval(
                model,
                split_images,
                out_csv,
                imgsz=args.imgsz,
                device=args.device if args.device else None,
                conf=args.danger_conf,
                iou=args.danger_iou,
                batch=args.danger_batch,
            )
            danger_summary[split_name] = stats

        # Compute overall percentages across all evaluated splits.
        total_all = sum(v["total"] for v in danger_summary.values())
        safe_all = sum(v["safe"] for v in danger_summary.values())
        hazardous_all = sum(v["hazardous"] for v in danger_summary.values())
        if total_all:
            danger_summary["overall"] = {
                "total": total_all,
                "safe": safe_all,
                "hazardous": hazardous_all,
                "safe_pct": round((safe_all / total_all) * 100, 2),
                "hazardous_pct": round((hazardous_all / total_all) * 100, 2),
                "csv": None,
            }

        print("Danger score (safe vs hazardous) summary:")
        for split_name, stats in danger_summary.items():
            print(
                f"{split_name}: total={stats['total']}, "
                f"safe={stats['safe']} ({stats['safe_pct']}%), "
                f"hazardous={stats['hazardous']} ({stats['hazardous_pct']}%), "
                f"csv={stats['csv']}"
            )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
