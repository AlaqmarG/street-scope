# AZXORA IT Industry Project (COSC 3P71)

**Authors:**
- Connor Bernard
- Alaqmar Gandhi
- Braxton Holmes
- Pamela Soltero

**Department of Computer Science, Brock University**

## Abstract
This report presents an intelligent road safety monitoring prototype developed for the "Smart City AI Industry Project" (COSC 3P71). By integrating computer vision with geospatial mapping, the system analyzes localized street imagery to assess road conditions. A directed graph of the road network was constructed, weighting edges by safety scores to enable intelligent, safety-aware navigation. The system demonstrates the practical application of AI in urban infrastructure management.

## Introduction
This report details the implementation of the "Smart City AI Industry Project" for COSC 3P71 (Introduction to Artificial Intelligence). The project simulates a real-world scenario where artificial intelligence is applied to urban infrastructure challenges—specifically, the automated monitoring of road safety. By integrating computer vision, machine learning, and geospatial graph algorithms, a prototype system was developed to analyze visual data and facilitate intelligent decisions regarding road quality.

The core objective was to build a comprehensive solution that mirrors the full AI development pipeline: from raw data collection and annotation to model deployment and route optimization. A custom data capture platform was deployed in downtown St. Catharines to create a localized dataset supporting this analysis. The following sections describe the methodology applied for geospatial mapping and its integration into the broader goal of creating an adaptive navigation system for smart cities.

## Data Collection and Annotation

### Area Selection
The data collection area covers downtown St. Catharines, Ontario. The capture zone was defined using Google Earth and has a total area of approximately 1.23 km². The region contains a dense street network with a mix of residential roads, commercial streets, multi-lane segments, frequent intersections, crosswalks, and noticeable surface defects.

### Custom Data Collection Platform
Data was collected from a Toyota RAV4 using a forward-facing Logitech MX Brio 705 webcam mounted on the inside of the windshield. A laptop in the vehicle provided power, ran the capture application, and stored the captured images and per-image metadata.

### Data Annotation Strategy
All annotations were produced manually using CVAT. Labels were assigned using a fixed set of defect classes (pothole, crack, construction_zone, etc.). Annotations were exported in YOLO text format. A scalar `danger_score` was derived from these labels to quantify road safety.

## Geospatial Mapping and Graph Construction

### Objective and Technologies
The objective of this component was to create a digital map representation of the surveyed area that integrates the collected image data with a road network graph. Technologies used:
*   **OSMnx**: For downloading and constructing the road network graph from OpenStreetMap data, a method widely adopted for analyzing complex street networks [1].
*   **NetworkX**: For graph manipulation and algorithms.
*   **Folium**: For interactive map visualization.
*   **Pandas**: For data processing.

### Graph Construction and Filtering
The road network was initially downloaded using `OSMnx` centered on the dataset's mean coordinates. This automated approach aligns with methodologies described by Boeing [1], who notes that algorithmic construction from OSM data provides a consistent and topologically robust foundation for quantitative network analysis.

To align the graph with the specific surveyed area, a "Minimal Strong Connectivity" pruning strategy was implemented to reduce the graph to approximately 586 edges while maintaining valid paths between surveyed locations.

### Safety Score Integration
Each edge in the graph was assigned a safety score based on the `danger_score` of the images mapped to it. This integration strategy draws upon the findings of Maeda et al. [2], whose work confirms that "road damage can be detected efficiently and at low cost by installing smartphones on public vehicles" [2, p. 1127], validating the decision to use consumer-grade imaging hardware.

The raw danger score $D$ is normalized to a safety score $S \in [0, 1]$ where $S \approx 1$ is safe.
$$ S = \frac{1}{1 + D} $$

## Deliverables
The system generates two primary interactive visualizations:
1.  **Coverage Density Map**: A high-level view of the surveyed region.
2.  **Safety Graph**: An interactive visualization where road segments are color-coded by safety score (Green: Safe, Red: Dangerous).

## Conclusion
This project successfully demonstrated a working prototype of an intelligent road safety monitoring system. By restricting the scope to the downtown St. Catharines core, the integration of geospatial data with computer vision outputs was rigorously tested.

The implementation of the geospatial mapping module met the key learning objectives: hands-on experience with mapping technologies (OpenStreetMap, Folium), construction of a directed road network graph, and devising a custom weighting function balancing physical distance with safety scores.

## References
[1] G. Boeing, "OSMnx: New methods for acquiring, constructing, analyzing, and visualizing complex street networks," *Computers, Environment and Urban Systems*, vol. 65, pp. 126–139, 2017.

[2] H. Maeda, Y. Sekimoto, T. Seto, T. Kashiyama, and H. Omata, "Road damage detection and classification using deep neural networks with smartphone images," *Computer-Aided Civil and Infrastructure Engineering*, vol. 33, no. 12, pp. 1127–1141, 2018.

---
**View the full report PDF here:** [report/writeup.pdf](report/writeup.pdf)
