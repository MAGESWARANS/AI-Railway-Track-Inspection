# Hardware status

The [16-line component register](../m71/components.csv) records proposed specifications, quantities, function, interface, supply target, mounting location and integration checks. [Hardware notes](../m71/HARDWARE.md) and [identification view](../m71/hardware.png) explain the representation. The accepted [PROTO](../m72/sim/protos/Scoutcorridor.proto) defines the actual simulated nodes.

| Role | Evidence-backed status |
|---|---|
| Motion and sensing | Four simulated rotational motors and encoders, two cameras, two range sensors, one inertial unit and one simulated GPS feed the controller. |
| Computing and control | A proposed Jetson Orin Nano and STM32 are represented visually. Python and the host GPU execute inference and control. Neither board is experimentally verified. |
| Power and communication | Two proposed drivers, battery, regulator/distribution, protection, wireless module and enclosure are visual placeholders. The dashboard uses local HTTP and file exchange. |
| Lighting and emergency stop | Four LED representations are non-emitting. The visible switch represents an intended physical device. The actual stop is a software latch. |

The [hardware diagram](diagrams/10-hardware.mmd) is conceptual. Exact parts, sizing, voltages, capacity, field calibration, thermal margins and mounting clearances require verification. The project records no procurement, assembly, electrical testing, independent physical emergency-stop circuit or railway authorization. Host GPU measurements in [training telemetry](../m6/v64/training-summary.csv) cannot predict embedded runtime.

