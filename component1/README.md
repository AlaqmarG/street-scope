# Road Condition Data Collector

macOS app for collecting road condition data with GPS and camera.

## Setup

```bash
pip install -r requirements.txt
```

## Scripts

**`capture_app.py`** - Main capture app (auto-captures every 20m)
```bash
python code/capture_app.py --ip <nmea_ip> --port <nmea_port>
```

**`compute_danger_scores.py`** - Compute danger scores from YOLO labels
```bash
python code/compute_danger_scores.py <directory>
```

**Export to CSV** - Export metadata to CSV
```bash
python code/data_export.py <directory>
```

**Dataset:** https://drive.google.com/file/d/1gQL5eJw3Y28ixbXJKIVDw-mW7gNcOMT-/view?usp=sharing

## Requirements

- Python 3.11+
- macOS
- Dependencies in `requirements.txt`