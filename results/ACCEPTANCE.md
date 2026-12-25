# Milestone 7.2.6 | Final verification

**GO for supervised Webots demonstration and owner acceptance.** Both developmental detection benchmarks are restored. The field controller exit after report completion remains recorded as failed. The subsequent correction was limited to stationary Idle telemetry and passed a real sharing-conflict test and a short field shutdown test. No claim is made for unattended operation, deployed hardware, physical GNSS, independent accuracy or railway safety.

## Detection and route evidence

| Environment | 7.2.5 TP / FP / FN | 7.2.6 TP / FP / FN | Precision | Recall | F1 | Mean localization error |
|---|---|---|---:|---:|---:|---:|
| Milestone 3 | 17 / 5 / 8 | 18 / 5 / 7 | 78.3% | 72% | 75.0% | 10.00 mm |
| Owner reviewed | 14 / 4 / 11 | 14 / 4 / 11 | 77.8% | 56% | 65.1% | 9.55 mm |

Field 110800-457 and owner 111534-448 were preserved and audited without repeating either full run. Each drove at 0.20 m/s on the 100 m line from 0.650 to a requested 99.400 m. Travel was 98.739 m, positional progress 99.9914%, verified sampling coverage 99.9799% and settled error 8.50 mm against 25 mm. Neither had an unexplained stop in motion, a missing scheduled inference pair, a dashboard disconnect during inspection or a duplicate event. Each recorded 3,860 pairs. M7 recorded 3,862 because its final acquisition window included stopped frames. The controlled final deceleration and stop differ from the historical run. Coverage counts unique consecutive sampled intervals only.

The ledger audit checked the 23 field and 18 owner events against actual frame logs, records and M7. All identities, classes, sides, confidence values, first and confirmation frames, hit counts and delays matched. The maximum longitudinal difference was below 1e-9 m. Both PDFs, CSVs, JSON records, simulated GPS links, annotated images, histories and dashboard progress passed the saved artifact checks. See final.log, the two events and targets CSVs, the mission reports and availability.log.

## Sampling cause and target 18

Both systems enable the stereo devices at world initialization. Physics and control use 16 ms steps. Camera acquisition and inference use every eighth step, 128 ms. M7 applied its first 0.0192 m/s command on step one, increasing at 1.2 m/s² to 0.20 m/s. The later operator-controlled loop applied the same ramp on the arbitrary Start tick. Both 7.2.5 starts landed on camera ticks, capturing the stationary 0.650 m position immediately. M7 first captured at 0.658317 m after seven elapsed steps of motion. During cruise the old 7.2.5 frame at equal index was 112 ms or 22.4 mm behind. Its nearest reference sample was 3.2 mm away because spacing was 25.6 mm.

The controller now waits at zero commanded speed until the first phase-one step following authorization, at most seven ticks. It continues evaluating safety on every step. No startup inference is credited before launch. The pose, timestamp, image and proposal comparisons in the alignment CSVs show that all 3,828 cruise pairs per environment from 1 to 99 m matched both raw predictions and stereo hashes. No target locations enter the launch logic. Asynchronous browser previews do not schedule inference.

At field frame 2562 the earlier 7.2.5 run confirmed Spallings at 66.268075 m. Frames 2561 and 2562 contributed 0.3383 and 0.5195. The overlapping 0.4118 Shellings box lost the same-frame competition. Later evidence peaked at 0.9241 but the confirmed track could not emit again. After synchronization the first Spallings vote was 0.3950 and the second observation was Shellings at 0.7321. Its vote won on hit two at 66.277466 m, matching M7. World clock confirmation times were 327.936 s in M7, 342.016 s in 7.2.5 and 335.232 s in 7.2.6. The latter includes the dashboard wait. See target18.json for boxes, positions, confidences and association history. No temporal or threshold change was necessary. Cached replay covered all five classes.

## Publication, interruptions and shutdown

- A held Windows reader reproduced failed replacement even with the original retries. Paired previews now use a second atomic slot on permission failure. Readers select the newest valid timestamp for that session. Both-slot contention was tested, logged and recovered without propagating a preview exception. Concurrent reads, decode, missing inputs, staleness and recovery passed. Across the full runs 1,120 retained side images decoded, with zero sampled left or right warnings and no logged preview failure. The specific reader responsible for the historical failure is unknown.
- Field 110655-765 is excluded from benchmark scoring. The harness misread an acknowledgement separator and issued an emergency stop around 2 m into the route. The latch, reset and shutdown evidence remains preserved. No detector change followed.
- After field 110800-457 had completed and saved its report, status.json replacement exhausted its permission retries at zero target in inactive Idle. The controller exited with Failed and the harness timed out. See failed-status.json, field.log and the original done marker. A later explicit reset preceded the owner run, which exited cleanly.
- Only inactive Idle with zero target and measured speed below 0.002 m/s gets one additional publication batch with the original timestamp. Each batch retains 12 replacement attempts. A real Windows reader blocked the first batch on a disposable status.json on the same drive. Releasing it at the retry diagnostic allowed the second batch to succeed. A persistent conflict raised after two batches. Auto, Manual and Latched raised after one. No additional moving-state retry or watchdog extension was introduced.
- On resumption session 112232 had only reached Ready. No controller remained active. New short run field-20261223-170217-1401 travelled 0.641 m to within 8.82 mm of its 1.300 m destination. Edge verified 40 stationary samples. Idle to shutdown acceptance took 10.715 seconds. The controller exited successfully. The lock was injected separately from the live mission. The full field shutdown has not been repeated.

## Regression disposition

140 unittest cases passed with no unresolved unittest failures. The counts are 93 discovery, 7 spatial and viewer, 12 M7, 10 M7.1, 7 GPS, 6 targeted and 5 final checks. One separate archived script still fails its literal byte equality assertion at test722.py line 33. Both original and current failure logs are retained. The original test was not edited. Shutdown acknowledgement, GPS measurements and launch gating intentionally changed that source region. This is an obsolete source identity requirement. It remains a failed historical assertion. Compatibility was established separately using deployed-source identity, structural comparison, all eight start phases, unchanged lease and command block, emergency latch and watchdog checks, preview tests, and replay checks following the historical assertion. Previously completed manual and live watchdog tests were reused.

The first supplemental wrapper imported the older v724/build.py while loading the viewer, regenerating the older controller after live testing. Snapshot verification caught the change. The tested launch and status edits were restored, the viewer isolated, and the GPS checks loaded by explicit file path. A separate initial text check also needed line-ending normalization. The affected tests passed again with stable before/after file hashes. The historical 7.2 archive, all 160 original payloads, the recovery archive and 16 protected weights were verified. No data, geometry, dashboard, model or operational detection setting was changed.

## Owner handoff

Use the existing Phase II installation and the guide, screenshots and video in the preserved 7.2 review. This incremental package contains changed runtime files and evidence. It does not include the model or datasets. Review manifest.json before applying any overlay. Start with Webots and the previous dashboard stopped. Run from Phase II in PowerShell.

    powershell -NoProfile -ExecutionPolicy Bypass -File .\m72\run.ps1 -Scene field

Use owner43 for the alternate scene. Keep one visible operator tab at http://127.0.0.1:5072/. Check stationary Idle and both previews, validate the route, and explicitly Start. Confirm destination and select the matching report ID. Shut down from Diagnostics. Stop on telemetry loss, confirm stationary state and investigate before resuming. Do not clear a latch by deleting files. For rollback use the verified local v726/pre726.zip application files with processes stopped and preserve all evidence. No Milestone 8 work is authorized.

