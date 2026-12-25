# Accepted implementation | Engineering evidence

## Detection

[Model metadata](evidence/model.json) was extracted on CPU by [model_info.py](model_info.py) after hash verification. The stored Ultralytics 8.4.137 checkpoint uses YOLO26n, scale n, with **2,505,750 stored parameters** counted before inference fusion. It contains Conv, C3k2, SPPF and C2PSA blocks, upsampling and concatenation, and a Detect head. The YAML, ordered modules and training arguments are preserved. Training requested 80 epochs at 640 px with batch 8 and optimizer auto. Both the checkpoint and [Phase I training extract](evidence/phase1.json) identify yolo26n.pt as the initializer.

| ID | Class | Field TP / FP / FN | Owner TP / FP / FN |
|---:|---|---|---|
| 0 | Cracks | 5 / 0 / 0 | 5 / 1 / 0 |
| 1 | Flakings | 4 / 0 / 1 | 4 / 1 / 1 |
| 2 | Shellings | 3 / 0 / 2 | 1 / 1 / 4 |
| 3 | Spallings | 1 / 2 / 4 | 1 / 1 / 4 |
| 4 | Squats | 5 / 3 / 0 | 3 / 0 / 2 |

Counts use [field targets](../m72/v726/field-targets.csv), [field events](../m72/v726/field-events.csv), [owner targets](../m72/v726/owner43-targets.csv) and [owner events](../m72/v726/owner43-events.csv). Each scene has five placements of each class. Incorrect classifications contribute an FP to the prediction and an FN to the ground-truth class. The mapping comes from the accepted model.

1. Two 640 × 480 images enter one predict call. The configured inference size is 384, with zero crop margin. Calibrated proposal floor 0.06, IoU argument 0.45 and end2end=False precede event filtering. The minimum confirmation evidence is 0.25, increased to 0.65 for Squats. See [settings](../m72/sim/approved.json), [predict call](../vision3.py), [live filter](../m7/live7.py) and [fusion](../fusion.py).
2. [Calibrated ROI](../roi65.py) projects a 72 mm head at nominal 205 mm distance. At focal length 320/tan(0.61) px, the horizontal bounds are approximately 239.60–400.40 px. A visible box passes with its centre inside, within 10% extra head width (15% for edge boxes), or at least 20% visible-box overlap. Invalid ROI state falls back to retention. Invalid visible rectangles raise an error.
3. [Localization](../tracking.py) rotates each camera offset and box-centre ray using the inertial angles. The world intersection is (x−zu/w, y−zv/w) at rail height zero for ray (u,v,w). This uses independent downward views. It does not estimate depth by stereo disparity.
4. [Fusion.update](../fusion.py) sorts proposals by confidence and gates tracks to the same side within 35 mm. Same-frame proposals within 12 mm of an already assigned raw position and box IoU above 0.18 are suppressed. Other associations minimize distance minus 0.004 times box IoU. Each class accumulates confidence. At two or more hits the current class must lead the vote. An unconfirmed gap over two frames resets votes and hits. The retention test uses lost + 1 = 46 frames. A confirmed track remains and emits only once. Track position averages associated intersections. An early wrong event can therefore persist.

## Railway and rover

[Accepted world](../m72/sim/worlds/field.wbt), [owner world](../m72/sim/worlds/owner43.wbt), [Scoutcorridor PROTO](../m72/sim/protos/Scoutcorridor.proto), [engineering record](../m7/ENGINEERING.md) and [dimension calculations](../docs/dimensions.json) distinguish nominal dimensions, collision shapes and rendered equipment.

| Item | Implemented or documented nominal value |
|---|---|
| Alignment | Straight 100 m, upright approximate 60E1 rails at ±873.951 mm. Gauge 1,676 mm at 14 mm below crown. |
| Rail and support | Height 172 mm, head 72 mm, web 16.5 mm, foot 150 mm. 166 transverse seats at 602.410 mm pitch, 2,750 mm length. Contact is approximated by a tangent box. |
| Rover | M7 engineering envelope approximately 886 × 1,880 × 419 mm before decorative overlays. Wheelbase 650 mm, wheel centres 1,747.902 mm apart. Body 32 kg plus four 4 kg wheel bodies. No measured physical mass. |
| Wheels and drive | 200 mm nominal diameter, 77 mm nominal tread, inward 15 mm flange. Each collision tread is an 80 mm wide cylinder with a 115 mm radius flange shape. Four hinge motors with position sensors, maximum 2.5 N·m and 10 rad/s per motor. Normal cruise uses 2 rad/s. |
| Sensors | Downward cameras at local (0, ±0.873951, 0.105) m, Y rotation π/2, horizontal FOV 1.22 rad, near plane 6 mm. Front and rear ranging at longitudinal ±0.45 m. Simulated GPS and inertial unit. |

## Timing, controls and safety

The world uses an **8 ms physics step**. [Controller](../m72/sim/controllers/inspect_rails/inspect_rails.py) steps every 16 ms and enables the camera pair at 128 ms. One pair every eight controller steps gives 7.8125 pairs per simulated second and 25.6 mm travel per pair at cruise. Initial Auto motion waits for tick modulo eight equal to one, at most 112 simulated ms, while commands and safety checks continue. The command magnitude ramps by 0.0192 m/s per step. [Timing evidence](../m72/v726/field-comparison.json).

[Drive](../m72/core.py) supports Idle, Auto, Manual, Paused, Complete and Latched. Speed selection is 0.03–0.20 m/s. Distance-based approach speed is limited by the setting and max(0.025, 3 × available distance). Motion stops at 9 mm remaining or less. The settled tolerance is 25 mm. A range under 0.65 m or nonfinite clearance stops travel. Invalid pose or sensor sampling stops the motors and fails the controller. Manual holds expire after 450 ms and must stop before reversing.

[Panel](../m72/panel.js), [server](../m72/server.py) and [loop](../m72/loop.py) use a visible-tab heartbeat every 250 wall ms, a 1.2 s lease timeout and a 400 ms freshness check for normal commands. Manual renewal is every 155 ms. Lost control pauses Auto and stops Manual. Reconnection requires operator action to resume. Emergency stop persists across sessions until an explicit stationary reset followed by a separate start. The dashboard button is a software control. The [status retry](../m72/stream72.py) is limited to inactive Idle with target zero and measured speed below 0.002 m/s. It preserves the timestamp.

## GPS, missions and reports

[Origin](../m72/origin.json) is 12.9716° N, 77.5946° E with heading 64° clockwise from north. For forward distance x and left offset y, north = x cos θ + y sin θ and east = x sin θ − y cos θ. [SimGPS](../m72/core.py) divides by the local WGS84 meridional and longitude metres per degree, then adds the origin. Projection inverts this rotation and rounds chainage to millimetres. Fault coordinates use the estimated defect position. Accuracy remains null. The separate GNSS interface rejects fixes older than two seconds and invalid status or accuracy. It has no verified physical connection.

A and B must project within 0.60–99.40 m and 0.25 m of the centreline, at least 0.25 m apart. Authorization requires the rover within 50 mm of A. Direction follows the sign of B−A. [Mission](../m72/mission.py) computes signed displacement x−A, remaining |B−x|, and clamped progress (x−A)/(B−A). Travel sums absolute encoder increments. Coverage unions clipped directed consecutive successful stereo intervals 128 ms apart, maximum step 30 mm. Pauses and manual motion break continuity. Simulated ETA uses the speed limit. Wall duration is separate.

[Flask](../m72/server.py) serves the [dashboard](../m72/index.html) at 127.0.0.1:5072. JSON files carry leases, commands, acknowledgements and status. [Atomic previews](../m72/stream72.py) select the newest matching session packet across two slots. The browser decodes JPEGs independently. Reports consolidate mission.json and records.json into CSV, JSON and ReportLab PDF with fault evidence, Maps links and history. See [accepted report](../m72/missions/field-20261223-110800-457/report.pdf) and [audit](../m72/v726/final.log).

## Software baseline

The [installation inventory](../m72/v725/GUIDE.md) identifies Windows, Webots R2025a, Python 3.13 and RTX 4050 Laptop GPU. [Simulation dependencies](../m7/simulation.txt) include Flask 3.1.3, ReportLab 5.1.3 and OpenCV 5.0.0.93. [CUDA inventory](../m7/cuda.txt) lists PyTorch 2.14.1+cu130, Ultralytics 8.4.137 and OpenCV 5.1.0.95. [Launcher](../m72/run.ps1) separates dashboard and controller environments. These are recorded pins, not a fresh installation test.

