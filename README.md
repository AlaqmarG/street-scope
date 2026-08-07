<div align="center">
<img src=".github/assets/banner-dark.svg" width="100%" alt="Roadworks — AI-driven road safety assessment and smart routing"/>
</div>

<table width="100%">
<tr>
<td width="16%"><sub><strong>SITE</strong></sub><br/>St. Catharines, ON — downtown core</td>
<td width="16%"><sub><strong>METHOD</strong></sub><br/>Dashcam survey + CV + graph routing</td>
<td width="16%"><sub><strong>MODEL</strong></sub><br/>YOLOv8, 10 defect classes</td>
<td width="16%"><sub><strong>PROGRAM</strong></sub><br/>COSC 3P71, Brock University</td>
<td width="16%"><sub><strong>CREW</strong></sub><br/>4 surveyors</td>
<td width="20%"><sub><strong>STATUS</strong></sub><br/>Prototype, single-city pass</td>
</tr>
</table>

This is the field record for **Roadworks**: a street-level survey of St. Catharines run through an object detector, mapped onto the road graph, and turned into a routable safety score. Photo log first, method notes after.

---

## Photo log

Exhibits are ordered the way the pipeline actually ran — collection, then detection, then mapping, then routing.

<table>
<tr>
<td width="90"><code>EXHIBIT A</code></td>
<td><img src="report/figures/webcam_setup.png" width="480" alt="Capture rig mounted on windshield"/></td>
<td><strong>Capture rig.</strong> Webcam clamped to the windshield mount, wired to an NMEA GPS receiver. Auto-captures a geotagged frame every 20m of travel.</td>
</tr>
<tr>
<td><code>EXHIBIT B</code></td>
<td><img src="report/figures/area_selection.png" width="480" alt="Survey area boundary over St. Catharines"/></td>
<td><strong>Survey area.</strong> Downtown St. Catharines, boundary drawn for the OSMnx road-network pull that everything else gets mapped onto.</td>
</tr>
<tr>
<td><code>EXHIBIT C</code></td>
<td><img src="report/figures/prediction.jpg" width="480" alt="YOLOv8 detections on a dashcam frame"/></td>
<td><strong>Detection in the field.</strong> A raw frame near Welland Ave, run through the fine-tuned YOLOv8 model — <code>manhole_cover 0.71</code>, <code>crack 0.48</code>, <code>crack 0.33</code>, <code>sewage_drain 0.70</code>.</td>
</tr>
<tr>
<td><code>EXHIBIT D</code></td>
<td><img src="report/figures/training_metrics.png" width="480" alt="YOLOv8 training curves"/></td>
<td><strong>Model training.</strong> Box/class/DFL loss and precision/recall/mAP over the training run — the evidence the detector in Exhibit C is actually converging, not guessing.</td>
</tr>
<tr>
<td><code>EXHIBIT E</code></td>
<td><img src="report/figures/image_coverage_map.png" width="480" alt="Captured frames plotted on the road network, colored by severity"/></td>
<td><strong>Coverage by severity.</strong> Every captured frame plotted on the network, colored green/amber/red by the damage detected in it.</td>
</tr>
<tr>
<td><code>EXHIBIT F</code></td>
<td><img src="report/figures/coverage_heatmap.png" width="480" alt="Image coverage heatmap"/></td>
<td><strong>Coverage density.</strong> Same capture points, rendered as a heatmap — shows where the survey looked closely and where it didn't.</td>
</tr>
<tr>
<td><code>EXHIBIT G</code></td>
<td><img src="report/figures/safety_map.png" width="480" alt="Safety-scored road network"/></td>
<td><strong>Safety-scored network.</strong> Every edge colored by its computed score — dark green is clean, red is where the damage concentrated.</td>
</tr>
<tr>
<td><code>EXHIBIT H</code></td>
<td><img src="report/figures/program_example.png" width="480" alt="Routing GUI with Dijkstra event log"/></td>
<td><strong>Routing output.</strong> The navigation GUI searching node 5 → 99. Event log: rejects one path over a sewage drain, another over a road patch and manhole covers, before accepting a route that only costs ~0.9 minutes over the shortest path.</td>
</tr>
</table>

---

## Field notes

Roadworks fuses **computer vision** with **geospatial graph analysis** to turn ordinary dashcam footage into a hazard-aware street map. A car-mounted webcam and GPS receiver collect geotagged imagery; a fine-tuned YOLOv8 model scores each frame for road damage (potholes, cracks, and 8 other classes); those scores are mapped onto an OSMnx road graph edge-by-edge; and a routing engine searches that graph for the *safest* path between two points, not the shortest one.

Built for the **Smart City AI Industry Project (COSC 3P71)** at Brock University.

Each road edge is scored from the damage detected on it:

$$S = \frac{1}{1 + D}$$

where `D` is the aggregate defect count/severity for that edge. Lower damage → score closer to 1 (safe); heavier damage pulls the score toward 0.

---

## Route map — the pipeline

```mermaid
graph LR
    subgraph FIELD["🚗 field collection"]
        A[("Site Survey<br/>webcam + NMEA GPS<br/>capture every 20m")]
    end
    subgraph LAB["🖥️ lab processing"]
        B{{"Defect Detection<br/>YOLOv8 · 10 classes"}}
        C[["Network Mapping<br/>OSMnx graph +<br/>image-to-edge match"]]
        D[/"Safety Scoring<br/>S = 1 / (1 + D)"/]
    end
    subgraph DEPLOY["🧭 deployment"]
        E(("Route Engine<br/>safest-path search"))
    end

    A -->|geotagged frames| B
    B -->|bbox + confidence per frame| C
    C -->|damage count per edge| D
    D -->|weighted graph| E

    classDef stage fill:#182230,stroke:#f5a623,stroke-width:2px,color:#f2f6fa;
    classDef phase fill:none,stroke:#93a6b8,stroke-width:1px,stroke-dasharray:4 3,color:#93a6b8;
    class A,B,C,D,E stage;
    class FIELD,LAB,DEPLOY phase;
```

| # | Component | Role | Directory |
| :---: | :--- | :--- | :--- |
| 1 | Data Collection | macOS app pairing a webcam with an NMEA GPS stream to auto-capture geotagged street imagery every 20m. | [`component1`](component1) |
| 2 | Geospatial Mapping | Builds the OSMnx road graph, maps images to edges, generates the safety map and coverage heatmap. | [`component2`](component2) |
| 3 | AI Model | YOLOv8 fine-tuned on a 10-class annotated road-defect dataset; powers all downstream danger scoring. | [`component3`](component3) |
| 4 | Navigation Engine | Weighted-graph routing GUI that finds the safest path between two points. | [`component4`](component4) |

Full setup and CLI usage for each stage live in the directories linked above.

---

## Instruments

<div align="center">
<img src="https://raw.githubusercontent.com/tandpfun/skill-icons/main/icons/Python-Dark.svg" width="48"/>
<img src="https://raw.githubusercontent.com/tandpfun/skill-icons/main/icons/OpenCV-Dark.svg" width="48"/>
<img src="https://raw.githubusercontent.com/tandpfun/skill-icons/main/icons/PyTorch-Dark.svg" width="48"/>
<img src="https://raw.githubusercontent.com/tandpfun/skill-icons/main/icons/Anaconda-Dark.svg" width="48"/>
</div>

<div align="center">

![Python](https://img.shields.io/badge/python-3670A0?style=flat-square&logo=python&logoColor=ffdd54)
![Ultralytics YOLOv8](https://img.shields.io/badge/YOLOv8-e67e22?style=flat-square&logo=yolo&logoColor=white)
![OpenCV](https://img.shields.io/badge/opencv-%23white.svg?style=flat-square&logo=opencv&logoColor=black)
![Pandas](https://img.shields.io/badge/pandas-%23150458.svg?style=flat-square&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/numpy-%23013243.svg?style=flat-square&logo=numpy&logoColor=white)
![Folium](https://img.shields.io/badge/folium-77B829?style=flat-square&logo=leaflet&logoColor=white)

</div>

OSMnx & NetworkX (road-graph theory) · CVAT (annotation) · pynmea2 (GPS/NMEA parsing) · tkinter (routing GUI)

---

## Survey crew

**Connor Bernard** · **Alaqmar Gandhi** · **Braxton Holmes** · **Pamela Soltero**

Department of Computer Science, Brock University

---

## Report & acknowledgments

Part of COSC 3P71. Thanks to the open-source community behind OSMnx, NetworkX, and Ultralytics.

[**Read the full report (PDF)**](report/report.pdf)

<div align="center">
<img width="100%" src="https://capsule-render.vercel.app/api?type=waving&color=0:e67e22,50:2c3e50,100:1a2b3c&height=120&section=footer" />
</div>
