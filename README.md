# Abhishek Raghunath — PLC and Automation Projects

M.Sc. Mechatronics & Robotics, Hochschule Schmalkalden

Conveyor station logic with an E-Stop fault latch, written in CODESYS ST and
ported to Siemens TIA Portal SCL, tested in simulation on both platforms (SCL
before the reset fix), plus a Python monitoring pipeline that runs on mock data.
No physical hardware.

Full write-up: **[Smart Production Cell](projects/smart-production-cell/)**

## What It Does

- **E-Stop fault latch.** After E-Stop, `Motor_Run` stays off until a separate
  `ResetButton`; Reset is ignored while E-Stop is still pressed.
- **Item counter.** `R_TRIG` on `PartSensor` feeds a `CTU` counter: one count
  per part regardless of dwell time, back to 0 at 9999.
- **Temperature alarms.** High above 80.0 °C, low below 5.0 °C; either one
  clears the `SystemReady` status bit.
- **Two PLC platforms.** The same function block in CODESYS ST and in TIA Portal
  SCL for an S7-1200 CPU 1214C, with 6 porting issues documented.
- **Ladder Diagram version.** My first CODESYS version of this logic was in Ladder Diagram:
  [`ladder-v1-superseded/`](projects/smart-production-cell/codesys/ladder-v1-superseded/) (project file
  and 3 screenshots). I replaced it with the ST function block before the TIA port.
- **Python pipeline on mock data.** Generator → CSV log → polling loop →
  matplotlib dashboard → alarm summary, checked against 3 fixture CSVs.

## How It Was Verified

I wrote inputs in simulation and read the outputs, stepping single scans on
PLCSIM where timing mattered. The PLCSIM watch table exposed a missing
`#ItemCount := #ItemCounter.CV;` line in the TIA port that had compiled with
0 errors / 0 warnings.

**CODESYS simulation:** E-Stop pressed, Reset and Start held — `FaultLatch`
stays TRUE and `Motor_Run` stays FALSE.

![CODESYS: reset blocked while E-Stop is pressed](projects/smart-production-cell/codesys/screenshots/watch_estop_held_reset_blocked.png)

**PLCSIM V20 (trial since expired):** E-Stop released, `FaultActive` still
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
        CS["CODESYS ST<br/>CODESYS simulation"]
        TIA["TIA Portal SCL<br/>PLCSIM V20"]
    end
    OUT["Outputs<br/>Motor_Run, FaultActive, ItemCount,<br/>TempAlarmHigh/Low, SystemReady"]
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
    CS -.->|"OPC UA (next step)"| GEN
```

## How to Run

- **CODESYS:** open `projects/smart-production-cell/codesys/FB_SmartConveyor.project`
  in CODESYS V3, tick Online → Simulation, log in, start, and write the
  `_Sim` variables in `PLC_PRG`.
- **TIA Portal:** import `projects/smart-production-cell/tia-portal/FB_SmartConveyor.scl`
  as an external source into a TIA Portal V20 project with an S7-1200 CPU and
  run it on PLCSIM. Needs a TIA Portal licence.
- **Python:** open `projects/smart-production-cell/python-monitoring/ConveyorPipeline_MockData_CSVLogging.ipynb`
  in Jupyter; it needs `matplotlib`.

## Status and Next Step

PLC logic tested in simulation on two platforms (SCL before the reset fix);
Python pipeline runs on mock data; OPC UA not working yet.

**Next step:** OPC UA between the CODESYS Control Win server and a Python
`asyncua` client, reading and writing the conveyor variables. The first attempt
was rejected with `BadIdentityTokenInvalid`; Modbus TCP is the fallback. After
that, a pytest suite of 6–8 cases against the conveyor logic in simulation.

## Limitations

- Simulation only; no hardware.
- The TIA Portal and PLCSIM V20 trials have expired; the E-Stop reset and Start edge fixes in the SCL source have not been compiled.
- The Python pipeline reads mock data; no PLC link yet.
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
PLCSIM V20 · Python (matplotlib, csv) · Git
