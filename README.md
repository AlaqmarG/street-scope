<div align="center">

# 🚧 Roadworks
### Intelligent Road Safety Monitoring & Geospatial Analysis

[![Python](https://img.shields.io/badge/Python-3.9%2B-blue?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)

<p align="center">
  <em>Leveraging computer vision and geospatial intelligence to transform urban infrastructure monitoring.</em>
</p>

</div>

---

## 📖 About The Project

**Roadworks** is an AI-driven prototype designed to automate the assessment of road safety conditions. By integrating street-level imagery with advanced geospatial networks, it provides actionable insights for smart city infrastructure.

Developed for the **Smart City AI Industry Project (COSC 3P71)**, this system demonstrates the complete pipeline from raw data collection to intelligent, safety-aware navigation.

<div align="center">
  <img src="https://raw.githubusercontent.com/tandpfun/skill-icons/main/icons/Python-Dark.svg" width="50"/>
  <span style="font-size: 50px;">+</span>
  <img src="https://raw.githubusercontent.com/tandpfun/skill-icons/main/icons/OpenCV-Dark.svg" width="50"/>
</div>

---

## ✨ Key Features

| Feature | Description |
| :--- | :--- |
| 👁️ **Computer Vision** | Automated detection of road defects like potholes and cracks using deep learning models. |
| 🗺️ **Geospatial Mapping** | Seamless integration with **OpenStreetMap** (OSMnx) to construct accurate road networks. |
| 📊 **Safety Scoring** | Custom algorithms that weight graph edges based on visual danger scores ($S = \frac{1}{1+D}$). |
| 🚦 **Smart Navigation** | Directed graph construction enabling safety-prioritized route planning and analysis. |

---

## 🛠️ Built With

*   ![Python](https://img.shields.io/badge/python-3670A0?style=flat-square&logo=python&logoColor=ffdd54) **Python 3.x**
*   ![Pandas](https://img.shields.io/badge/pandas-%23150458.svg?style=flat-square&logo=pandas&logoColor=white) **Pandas**
*   ![NumPy](https://img.shields.io/badge/numpy-%23013243.svg?style=flat-square&logo=numpy&logoColor=white) **NumPy**
*   **OSMnx** & **NetworkX** (Graph Theory)
*   **Folium** (Interactive Visualizations)
*   **YOLO / CVAT** (Object Detection & Annotation)

---

## 🚀 Getting Started

Follow these steps to set up the project locally.

### Prerequisites

Ensure you have Python installed. The project relies on several key scientific libraries.

### Installation

1.  **Clone the repository**
    ```sh
    git clone https://github.com/yourusername/Roadworks.git
    cd Roadworks
    ```

2.  **Install Dependencies**
    ```sh
    pip install pandas osmnx networkx numpy folium matplotlib torch scipy tk matplotlib 
    ```

    You may also need to install packages like python3-pil.imagetk under Debian.

### Usage

1.  **Generate the Graph**
    Run the main script to process data and build the road network graph.
    ```sh
    python component2/generate_graph.py
    ```

2.  **View Visualizations**
    Open the generated HTML maps in your browser to explore the safety heatmaps and coverage density.

---

## 👥 Authors

*   **Connor Bernard**
*   **Alaqmar Gandhi**
*   **Braxton Holmes**
*   **Pamela Soltero**

Department of Computer Science, **Brock University**

---

## 📄 License & Acknowledgments

This project is part of COSC 3P71. Special thanks to the open-source community for tools like OSMnx and NetworkX that made this analysis possible.

[**View Full Report (PDF)**](report/writeup.pdf)
