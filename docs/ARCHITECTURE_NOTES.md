# Architecture evidence

Each linked file is editable UTF-8 Mermaid source. The first nine describe implemented software, historical experiments or simulation. The tenth is a proposed hardware concept. Edges indicate information or control flow unless identified as power. The evaluation ledger has no connection back into inference.

| Diagram | Source files relative to Phase II |
|---|---|
| [Overall system](diagrams/01-system.mmd) | m72/run.ps1, m72/loop.py, m7/live7.py, m72/server.py, m72/v726/audit.py |
| [Historical AI development](diagrams/02-training.mmd) | comparison.json, m5/README.md, m6/v631/README.md, m6/v64/TRAINING.md, m6/v65/README.md |
| [Real-time inspection](diagrams/03-detection.mmd) | m72/loop.py, vision3.py, tracking.py, m7/live7.py, roi65.py |
| [Motion control](diagrams/04-control.mmd) | m72/core.py, m72/loop.py, m72/panel.js |
| [GPS and progress](diagrams/05-mission.mmd) | m72/origin.json, m72/core.py, m72/mission.py, m72/loop.py |
| [Safety state machine](diagrams/06-safety.mmd) | m72/core.py Drive, m72/loop.py, m72/PROGRESS.md |
| [Browser and controller communications](diagrams/07-communication.mmd) | m72/server.py, m72/core.py, m72/stream72.py, m72/panel.js |
| [Fault confirmation](diagrams/08-confirmation.mmd) | fusion.py, m7/live7.py, m72/core.py fault |
| [Dashboard and reports](diagrams/09-reporting.mmd) | m72/server.py export, m72/panel.js, m72/mission.py |
| [Proposed physical architecture only](diagrams/10-hardware.mmd) | m71/components.csv, m71/HARDWARE.md |

The state chart summarizes ordinary transitions. Startup with an outstanding latch restores Latched. Emergency takes priority and a failing sensor or controller exception takes the motor-zero exit path. See [loop.py](../m72/loop.py). [Drive](../m72/core.py) checks clearance and communication before returning velocity. The phase wait can suppress an otherwise permitted initial velocity.

The independent [scorer](../evaluate.py) orders detections by confidence and assigns each to the nearest unclaimed same-label, same-side placement within 0.10 m. Additional events near claimed targets count toward duplicate statistics. Localization error is the mean planar error in millimetres over correct matches. These rules are for reporting only. The diagrams omit implementation details such as file retries and error handling documented in [specifications](TECHNICAL_SPECIFICATIONS.md).

