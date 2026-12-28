# Abhishek Raghunath — PLC and Automation Projects

M.Sc. Mechatronics & Robotics, Hochschule Schmalkalden

Conveyor station control with an E-Stop fault latch, written in CODESYS ST and
ported to Siemens TIA Portal SCL for an S7-1200. A Python `asyncua` client reads
four PLC variables from the CODESYS Control Win soft PLC over OPC UA and writes
the Start input. Verified in simulation on both platforms (SCL before its last
two fixes), no physical hardware. A separate Python monitoring pipeline runs on
mock data.

Full write-up: **[Smart Production Cell](projects/smart-production-cell/)**

## What It Does

- **E-Stop fault latch.** After E-Stop, `Motor_Run` stays off until a separate
  `ResetButton`; Reset is ignored while E-Stop is still pressed.
- **Item counter.** `R_TRIG` on `PartSensor` feeds a `CTU` counter: one count
  per part regardless of dwell time, back to 0 at 9999.
- **Temperature alarms.** High above 80.0 °C, low below 5.0 °C; either one
  clears the `SystemReady` status bit.
- **OPC UA interface.**
  [`read_conveyor.py`](projects/smart-production-cell/opcua-link/read_conveyor.py)
  reads `Motor_Run`, `FaultActive`, `ItemCount` and `SystemReady`;
  [`press_start.py`](projects/smart-production-cell/opcua-link/press_start.py)
  writes `StartButton_Sim` and reads `Motor_Run` back. `Conveyor1` is exposed
  read only: a client can request a start, the PLC logic decides `Motor_Run`.
- **Two PLC platforms.** The same function block in CODESYS ST and in TIA Portal
  SCL for an S7-1200 CPU 1214C, with 6 porting issues documented.
- **Ladder Diagram version.** The logic started in Ladder Diagram:
  [`ladder-v1-superseded/`](projects/smart-production-cell/codesys/ladder-v1-superseded/) (project file
  and 3 screenshots). I replaced it with the ST function block before the TIA port.
- **Python pipeline on mock data.** Generator → CSV log → polling loop →
  matplotlib dashboard → alarm summary, checked against 3 fixture CSVs.

## How It Was Verified

I wrote inputs in simulation and read the outputs, stepping single scans on
PLCSIM where timing mattered. The PLCSIM watch table exposed a missing
`#ItemCount := #ItemCounter.CV;` line in the TIA port that had compiled with
0 errors / 0 warnings.

**OPC UA on the CODESYS Control Win soft PLC:** `press_start.py` holds
`StartButton_Sim` TRUE for 0.5 s and the PLC logic starts the motor. CODESYS
online view on the left, script output from the same run on the right.

![OPC UA test: CODESYS online with Motor_Run TRUE, and the Python read, write and read output](projects/smart-production-cell/codesys/screenshots/opcua_start_codesys_and_python.png)

**CODESYS simulation:** E-Stop pressed, Reset and Start held — `FaultLatch`
stays TRUE and `Motor_Run` stays FALSE.

![CODESYS: reset blocked while E-Stop is pressed](projects/smart-production-cell/codesys/screenshots/watch_estop_held_reset_blocked.png)

**PLCSIM V20:** E-Stop released, `FaultActive` still
TRUE until Reset.

![PLCSIM: fault stays latched after E-Stop release](projects/smart-production-cell/tia-portal/screenshots/FB_SmartConveyor%5BFB1%5D_WatchTable_FaultLatched_AfterRelease.png)

**PLCSIM V20:** with `CountResetLimit` set to 5 for the test, the counter rolls
over and the next part counts 1.

![PLCSIM: counter restarts after rollover](projects/smart-production-cell/tia-portal/screenshots/FB_SmartConveyor%5BFB1%5D_WatchTable_Counter_Rollover_Restart.png)

## Architecture

```mermaid
flowchart LR
    IN["Inputs<br/>EStopButton, StartButton, StopButton,<br/>ResetButton, PartSensor, Temperature"]
    subgraph PLC["FB_SmartConveyor (simulation)"]
        CS["CODESYS ST<br/>CODESYS simulation, Control Win soft PLC"]
        TIA["TIA Portal SCL<br/>PLCSIM V20"]
    end
    OUT["Outputs<br/>Motor_Run, FaultActive, ItemCount,<br/>TempAlarmHigh/Low, SystemReady"]
    UA["opcua-link<br/>Python asyncua client"]
    subgraph PY["Python monitoring (mock data)"]
        GEN["next_reading()<br/>mock generator"]
        LOG["log_reading()<br/>CSV log"]
        DASH["Dashboard +<br/>alarm summary"]
    end
    IN --> CS
    IN --> TIA
    CS --> OUT
    TIA --> OUT
    GEN --> LOG --> DASH
    CS -->|"OPC UA read: 4 outputs"| UA
    UA -->|"OPC UA write: StartButton_Sim"| CS
```

## How to Run

- **CODESYS:** open `projects/smart-production-cell/codesys/FB_SmartConveyor.project`
  in CODESYS V3, tick Online → Simulation, log in, start, and write the
  `_Sim` variables in `PLC_PRG`.
- **OPC UA:** needs CODESYS Control Win running and `asyncua` 3.0.1; steps in the
  [Smart Production Cell README](projects/smart-production-cell/README.md#opc-ua-interface).
- **TIA Portal:** import `projects/smart-production-cell/tia-portal/FB_SmartConveyor.scl`
  as an external source into a TIA Portal V20 project with an S7-1200 CPU and
  run it on PLCSIM. Needs a TIA Portal licence.
- **Python:** open `projects/smart-production-cell/python-monitoring/ConveyorPipeline_MockData_CSVLogging.ipynb`
  in Jupyter; it needs `matplotlib`.

## Status and Next Step

PLC logic verified in simulation on two platforms (SCL before its last two
fixes). OPC UA read and write verified on the CODESYS soft PLC. The Python monitoring
pipeline runs on mock data.

**Next step:** a pytest suite of 6–8 cases against the conveyor logic in
simulation.

## Limitations

- Simulation only; no hardware.
- The TIA Portal and PLCSIM V20 trials have expired; the E-Stop reset and Start edge fixes in the SCL source have not been compiled.
- OPC UA runs on one laptop with anonymous login and no encryption.
- The Python monitoring pipeline reads mock data; the OPC UA scripts are separate from it.
- PLCSIM V20 Standard does not offer an OPC UA server; I did not verify beyond that.
- Temperature alarms do not stop the motor.

## Repository Structure

```
plc-projects/
├── projects/
│   └── smart-production-cell/   PLC logic (CODESYS, TIA Portal), Python monitoring, screenshots
└── plc-examples/                7 CODESYS programs: motor on/off, timers/counters, analog sensors,
                                 pick-and-place sequencing, safety circuits, conveyor FB, edge detection
```

## Stack

CODESYS V3 (Structured Text) · Siemens TIA Portal V20 (SCL) · S7-1200 CPU 1214C ·
PLCSIM V20 · OPC UA · Python (asyncua, matplotlib, csv) · Git
