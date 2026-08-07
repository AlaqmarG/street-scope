<div align="center">

<img width="100%" src="https://capsule-render.vercel.app/api?type=waving&color=0:1a2b3c,50:2c3e50,100:e67e22&height=220&section=header&text=Roadworks&fontSize=70&fontColor=ffffff&animation=fadeIn&fontAlignY=38&desc=AI-Driven%20Road%20Safety%20Assessment%20%26%20Smart%20Routing&descAlignY=58&descSize=18" />

### From street imagery to safety-aware routing — an end-to-end smart city pipeline

[![Python](https://img.shields.io/badge/Python-3.9%2B-3670A0?style=for-the-badge&logo=python&logoColor=ffdd54)](https://www.python.org/)
[![YOLOv8](https://img.shields.io/badge/YOLOv8-Ultralytics-e67e22?style=for-the-badge&logo=yolo&logoColor=white)](https://github.com/ultralytics/ultralytics)
[![OSMnx](https://img.shields.io/badge/OSMnx-NetworkX-2c3e50?style=for-the-badge&logo=openstreetmap&logoColor=white)](https://osmnx.readthedocs.io/)
[![Brock University](https://img.shields.io/badge/COSC%203P71-Brock%20University-c0392b?style=for-the-badge)](https://brocku.ca/)

<img src="https://raw.githubusercontent.com/tandpfun/skill-icons/main/icons/Python-Dark.svg" width="48"/>
<img src="https://raw.githubusercontent.com/tandpfun/skill-icons/main/icons/OpenCV-Dark.svg" width="48"/>
<img src="https://raw.githubusercontent.com/tandpfun/skill-icons/main/icons/Pytorch-Dark.svg" width="48"/>
<img src="https://raw.githubusercontent.com/tandpfun/skill-icons/main/icons/Anaconda-Dark.svg" width="48"/>

</div>

<br/>

## About

**Roadworks** is an AI-driven prototype for automated road safety assessment. It fuses **computer vision** (pothole & crack detection) with **geospatial analysis** (OSMnx road networks, safety-scored routing) to turn raw street-level footage into a navigable, hazard-aware map of a city.

Built for the **Smart City AI Industry Project (COSC 3P71)** at Brock University, the system runs the full pipeline: capture the street → detect the damage → score the network → route around the danger.

```
📷 Capture  →  🧠 Detect  →  🗺️ Score  →  🚦 Route
 dash cam        YOLOv8      graph edges     safest path
 + GPS           defects     S = 1/(1+D)     between A & B
```

<div align="center">
  <img src="report/figures/webcam_setup.png" width="600" alt="Webcam & GPS capture rig"/>
  <br/><sub>The capture rig — webcam + NMEA GPS receiver mounted for street-level data collection</sub>
</div>

---

## ✨ Key Features

| Feature | Description |
| :--- | :--- |
| 👁️ **Computer Vision** | Fine-tuned YOLOv8 detecting 10 classes of road defects — potholes, cracks, and more — directly from street footage. |
| 🗺️ **Geospatial Mapping** | OSMnx-built directed road graph, with captured imagery mapped onto the edges it was taken from. |
| 📊 **Safety Scoring** | Each edge is scored from visual damage: $S = \dfrac{1}{1+D}$, turning detections into a routable danger metric. |
| 🚦 **Smart Navigation** | A routing engine that finds the *safest* path between two points, not just the shortest one. |

---

## 🔎 The Experience

**Coverage & damage, mapped.** Once imagery is collected and run through the detector, every road segment gets a safety score and the whole network can be visualized at once:

<div align="center">
  <img src="report/figures/safety_map.png" width="45%" alt="Safety-scored road network"/>
  <img src="report/figures/coverage_heatmap.png" width="45%" alt="Image coverage heatmap"/>
</div>

**Detection in action.** The YOLOv8 model draws bounding boxes around defects on raw dashcam frames, which feed straight into the danger scoring:

<div align="center">
  <img src="report/figures/prediction.jpg" width="600" alt="YOLOv8 defect detection"/>
</div>

**Safety-aware navigation.** The final product routes a driver between two points while actively steering around the worst-scored edges:

<div align="center">
  <img src="report/figures/program_example.png" width="600" alt="Navigation system in action"/>
</div>

---

## 🧩 The Pipeline

| # | Component | Role |
| :---: | :--- | :--- |
| 1 | **Data Collection** | macOS app pairing a webcam with an NMEA GPS stream to auto-capture geotagged street imagery every 20m. |
| 2 | **Geospatial Mapping** | Builds the OSMnx road graph, maps images to edges, and generates the safety map + coverage heatmap. |
| 3 | **AI Model** | YOLOv8 fine-tuned on a 10-class annotated road-defect dataset; powers all downstream danger scoring. |
| 4 | **Navigation Engine** | Weighted-graph routing GUI that finds the safest path between two points. |

Full setup and CLI usage for each stage live in [`component1`](component1), [`component2`](component2), [`component3`](component3), and [`component4`](component4).

---

## 🛠️ Built With

![Python](https://img.shields.io/badge/python-3670A0?style=flat-square&logo=python&logoColor=ffdd54)
![Ultralytics YOLOv8](https://img.shields.io/badge/YOLOv8-e67e22?style=flat-square&logo=yolo&logoColor=white)
![OpenCV](https://img.shields.io/badge/opencv-%23white.svg?style=flat-square&logo=opencv&logoColor=black)
![Pandas](https://img.shields.io/badge/pandas-%23150458.svg?style=flat-square&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/numpy-%23013243.svg?style=flat-square&logo=numpy&logoColor=white)
![Folium](https://img.shields.io/badge/folium-77B829?style=flat-square&logo=leaflet&logoColor=white)

OSMnx & NetworkX (graph theory) • CVAT (annotation) • pynmea2 (GPS/NMEA parsing)

---

## 👥 Authors

**Connor Bernard** · **Alaqmar Gandhi** · **Braxton Holmes** · **Pamela Soltero**

Department of Computer Science, Brock University

---

## 📄 License & Acknowledgments

Part of COSC 3P71. Thanks to the open-source community behind OSMnx, NetworkX, and Ultralytics.

[**View Full Report (PDF)**](report/writeup.pdf)

<div align="center">

<img width="100%" src="https://capsule-render.vercel.app/api?type=waving&color=0:e67e22,50:2c3e50,100:1a2b3c&height=120&section=footer" />

</div>
