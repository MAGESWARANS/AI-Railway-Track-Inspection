# AI-Powered Railway Track Inspection

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![YOLO](https://img.shields.io/badge/YOLO-Object%20Detection-blue)
![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-green)
![Webots](https://img.shields.io/badge/Webots-R2025a-orange)
![Flask](https://img.shields.io/badge/Flask-Backend-black)
![Status](https://img.shields.io/badge/Status-Simulation%20Prototype-blue)

## Project Overview

An AI-powered railway track inspection prototype integrating
computer vision, autonomous rover simulation, real-time monitoring,
mission control and automated inspection reporting.

The system uses a trained YOLO object detection model to identify
five types of visible railway surface defects in a controlled
Webots simulation environment.

The accepted development baseline is Milestone 7.2.6.

## Project Demonstration

![Railway Inspection Environment](media/overview.png)

## Key Features

- Five-class railway surface defect detection
- Autonomous rover navigation on a 100-metre railway track
- Real-time stereo camera monitoring
- Spatial and temporal fault confirmation
- Duplicate detection suppression
- Automatic and manual rover control
- Emergency stop and communication watchdog
- Simulated GPS-based defect localization
- Interactive browser-based inspection dashboard
- Automated PDF, CSV and JSON reports
- Regression testing and controlled performance evaluation

## Defect Classes

| Class ID | Defect |
| --- | --- |
| 0 | Cracks |
| 1 | Flakings |
| 2 | Shellings |
| 3 | Spallings |
| 4 | Squats |

## System Architecture

```mermaid
flowchart TD
    A[Webots Railway Environment] --> B[Stereo Cameras]
    B --> C[Image Processing and ROI]
    C --> D[YOLO Object Detection]
    D --> E[Spatial and Temporal Confirmation]
    E --> F[Confirmed Fault Events]
    G[Simulated GPS] --> F
    F --> H[Inspection Records]
    H --> I[PDF CSV JSON Reports]
    H --> J[Flask Dashboard]
    J --> K[Mission Controller]
    K --> L[Motion and Safety Logic]
    L --> A
```

## Technology Stack

| Category | Technologies |
| --- | --- |
| Programming | Python, JavaScript |
| Artificial Intelligence | Ultralytics YOLO, PyTorch |
| Computer Vision | OpenCV, NumPy |
| Robotics Simulation | Webots R2025a |
| Backend | Flask |
| Frontend | HTML, CSS, JavaScript |
| Reporting | ReportLab, CSV, JSON |
| Testing | Python unittest, regression testing |
| Development | VS Code, PowerShell |
| AI-Assisted Development | ChatGPT, OpenAI Codex |

## Inspection Dashboard

![Inspection Dashboard](media/dashboard-complete.png)

The dashboard provides camera previews, mission planning,
rover controls, inspection progress, fault records,
emergency-stop functionality and report access.

## Performance Evaluation

The following results were obtained from controlled development
simulation benchmarks.

| Metric | Development Benchmark | Owner-Reviewed Benchmark |
| --- | ---: | ---: |
| True Positives | 18 | 14 |
| False Positives | 5 | 4 |
| False Negatives | 7 | 11 |
| Precision | 78.3% | 77.8% |
| Recall | 72.0% | 56.0% |
| F1-score | 75.0% | 65.1% |
| Mean Localization Error | 10.00 mm | 9.55 mm |
| Duplicate Events | 0 | 0 |
| Destination Error | 8.50 mm | 8.50 mm |

![Performance Evaluation](media/performance.png)

## Software Engineering and Testing

- 140 unittest cases passed in the final development verification.
- One separate historical source-identity assertion remains failed.
- Controlled comparisons were used to evaluate model performance.
- Regression checks were used to identify unintended changes.
- Communication loss and emergency-stop behaviour were tested.
- The final prototype was accepted for supervised simulation demonstration.

## AI-Assisted Development

ChatGPT and OpenAI Codex were used to assist with software
architecture, implementation, debugging, documentation,
test development and iterative improvements.

Human oversight included dataset annotation review, engineering
decisions, performance evaluation, milestone acceptance and
verification of the final prototype.

## Demonstration Videos

- [Inspection System Demo](media/demo.mp4)
- [Autonomous Mission Demo](media/mission-demo.mp4)

## Technical Documentation

- [System Architecture](docs/ARCHITECTURE_NOTES.md)
- [Technical Specifications](docs/TECHNICAL_SPECIFICATIONS.md)
- [Development History](docs/DEVELOPMENT_HISTORY.md)
- [Hardware Status](docs/HARDWARE_STATUS.md)
- [Limitations](docs/LIMITATIONS.md)
- [Final Acceptance Report](results/ACCEPTANCE.md)
- [Performance Results](results/RESULTS_MASTER.csv)

## Repository Structure

```text
AI-Railway-Track-Inspection/
|-- docs/
|   `-- diagrams/
|-- media/
|-- results/
|-- m7/
|-- m72/
|-- tracking.py
|-- fusion.py
|-- vision3.py
|-- roi65.py
|-- requirements.txt
|-- .gitignore
`-- README.md
```

## Repository Scope

This repository is a technical portfolio showcasing selected
source code, architecture, documentation, demonstrations
and experimental results.

It is not a standalone executable distribution.

Model weights, training datasets, simulation assets and
private runtime configuration are not included.
Some historical documentation references files retained
in the original development workspace.

## Limitations

- Evaluation is limited to development simulation environments.
- Dataset and evaluation-source overlap limits independent validation.
- Physical rover deployment has not been completed.
- GPS coordinates are simulated.
- Detection performance varies across defect classes.
- The system is not certified for railway safety applications.
- A full field shutdown was not repeated after the final correction.

## Future Improvements

- Independent real-world railway defect dataset evaluation
- Improved detection of underperforming defect classes
- Physical autonomous rover implementation
- Edge AI deployment
- Real GNSS integration
- Environmental robustness testing

## Author

Mageswaran S.

B.E. Electronics and Communication Engineering
(Advanced Communication Technology)

Final Year Engineering Project | 2026-2027

Interests: Artificial Intelligence, Computer Vision,
Embedded Systems, Robotics and Software Development.

## Disclaimer

This project is an academic engineering prototype intended
for research, education and supervised simulation demonstration.
It must not be used as a certified railway safety inspection system.
