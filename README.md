# Street Scope (Roadworks)

Course project that finds road defects in street-level photos and uses the results to weight a road network by safety, then plans routes over it. It was built for the Smart City AI Industry Project (COSC 3P71) at Brock University by four students.

It has four parts:

1. `component1`: a macOS capture script (PyObjC) that takes a webcam photo roughly every 20 m, tagged with GPS from an NMEA stream (for example GPS2IP on a phone).
2. `component2`: builds an OSMnx road graph, maps photos to edges, and gives each edge a safety score `S = 1 / (1 + D)`, where `D` is the mean danger score of the images on that edge. Edges with no images get 1.0. Output is Folium HTML maps.
3. `component3`: trains and runs a YOLOv8m model on 10 road-defect classes (pothole, crack and others, see `dataset/obj.names`). Danger scores in `dataset/*_dataset.csv` come from the hand-annotated labels, not from the model's predictions.
4. `component4`: a tkinter app that finds a route with Dijkstra or A*, using the safety weights. It runs the model on edge images at route time.

![Safety map](report/figures/safety_map.png)
![Routing app](report/figures/program_example.png)

## Running it

None of this was run when the README was rewritten, so treat the commands as untested. The scripts depend on paths from the original authors' machines.

- Component 1 needs macOS, Python 3.11+, a webcam and an NMEA stream:
  `pip install -r component1/requirements.txt`, then `python component1/capture_app.py --ip <nmea_ip> --port <nmea_port>`.
- Component 2: `generate_graph.py` and `generate_heatmap.py` hardcode `/Users/alaqmar/Documents/Roadworks/dataset/...` for the CSVs. Edit those paths to point at `dataset/obj_train_data_dataset.csv` and `dataset/obj_test_data_dataset.csv`, then run `python component2/generate_graph.py` (writes `safety_map.html`, `graph_data.txt`, `edge_images.txt`) and `python component2/generate_heatmap.py`. It downloads OSM data, so it needs internet.
- Component 3: `train_yolov8.py` defaults to a dataset directory that is not in the repo, so pass `--dataset-dir dataset`. Inference needs weights: `python component3/infer_yolov8.py --weights component3/yolov8_runs/exp/weights/best.pt --source dataset/obj_test_data`.
- Component 4: from the repo root, `python component4/main.py`. It loads the weights and images through relative paths. A screen recording is in `component4/demonstration.mkv`.

## Results

The detector is weak. The report gives validation mAP50 0.205 and test mAP50 0.212, with recall around 0.2 (`report/report.tex`, lines 222-225). Training `results.csv` peaks at mAP50 0.242 (epoch 95). The model was trained on 528 images and validated on 117, with 109 held out for testing (754 frames in total). All data is from one survey in the Niagara area on 2025-11-14.

## Limits

- Prototype quality. The parts are linked by copied files and hardcoded paths, so there is no single command that runs the whole pipeline.
- Given the accuracy above, the model is not reliable enough to find hazards on its own.
- No licence file is included.

## Authors

Connor Bernard, Alaqmar Gandhi, Braxton Holmes and Pamela Soltero, Department of Computer Science, Brock University.

Full write-up: [report/report.pdf](report/report.pdf).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) and [SECURITY.md](SECURITY.md).

## License

No licence file is included yet, so all rights are reserved by the authors for now.
