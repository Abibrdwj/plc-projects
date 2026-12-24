# Smart Production Cell — PLC Logic and Python Monitoring

**Abhishek Raghunath** | M.Sc. Mechatronics & Robotics, Hochschule Schmalkalden
github.com/Abibrdwj/plc-projects

Conveyor station block (`FB_SmartConveyor`: E-Stop fault latch, edge-triggered
item counter, two temperature alarms) that I wrote in CODESYS Structured Text,
ported to Siemens TIA Portal SCL for an S7-1200, and tested on PLCSIM V20 by
forcing inputs from a watch table. A Python pipeline logs, plots and summarises
mock sensor data. Simulation only: CODESYS simulation and PLCSIM V20 (trial
licence, since expired). No physical hardware. OPC UA is not working yet.

## Repository Map

```
smart-production-cell/
├── codesys/                  CODESYS ST implementation (FB_SmartConveyor)
│   ├── ladder-v1-superseded/ Earlier Ladder Diagram version, replaced by the ST block
│   ├── opcua-attempt/        Python asyncua client scripts (not connecting yet)
│   └── screenshots/          Declarations, logic, device tree, E-Stop reset test, Start edge test
├── tia-portal/               TIA Portal SCL port for S7-1200 (FB_SmartConveyor.scl)
│   └── screenshots/          Code (before the reset and Start fixes), interface, OB1 call, 8 PLCSIM watch tables
└── python-monitoring/        Mock-data monitoring pipeline (notebook)
    └── fixtures/             3 CSV fixtures for checking dashboard and summary
```

## What It Does

- **E-Stop fault latch.** E-Stop sets `FaultLatch`, which drops `Motor_Run`.
  The latch stays set after E-Stop is released until `ResetButton` is pressed;
  Reset has no effect while E-Stop is still pressed, and `StartButton` has no
  effect while the latch is set. The motor starts only on a new Start press
  (rising edge through `StartTrig`).
- **Item counter.** `R_TRIG` on `PartSensor` feeds `CTU_INT`, so one part gives
  one count however long it blocks the sensor. `ItemCount` returns to 0 at
  `CountResetLimit` (9999).
- **Temperature alarms.** `TempAlarmHigh` above 80.0 °C, `TempAlarmLow` below
  5.0 °C. They clear `SystemReady` but do not stop the motor.
- **`SystemReady`** = no fault latch and no temperature alarm: one bit for an
  HMI to poll.
- **Two platforms.** The same block in CODESYS ST and in TIA Portal SCL.
- **Python pipeline on mock data.** Generator, CSV logger, timed polling loop,
  matplotlib dashboard and alarm summary. `next_reading()` is the only function
  that produces data, so an OPC UA read can replace it without changing the
  logging, dashboard or summary.

An earlier Ladder Diagram version is in `codesys/ladder-v1-superseded/`. I
replaced it with the ST function block before porting to SCL.

## Status at a Glance

| Layer | State |
|---|---|
| CODESYS ST — FB_SmartConveyor | Rebuild all: 0 errors / 0 warnings. Fault latch sequence tested in simulation, including Reset with E-Stop held and Start held through Reset |
| TIA Portal SCL — FB1 port | Tested on PLCSIM V20 (trial since expired): fault latch sequence, counter rollover, both temperature alarms. 0 errors / 0 warnings. 2 bugs found and fixed. E-Stop reset and Start edge fixes applied to the source after the trial; not compiled |
| Python monitoring pipeline | Runs on mock data; dashboard and summary checked against 3 fixture CSVs |
| OPC UA (CODESYS) | Not working: Python client rejected with `BadIdentityTokenInvalid` |
| OPC UA (TIA) | PLCSIM V20 Standard does not offer an OPC UA server; I did not verify beyond that. |

## PLCSIM V20 Verification (Aug 2026, trial since expired)

I tested `FB_SmartConveyor` on S7-PLCSIM V20 (standard) by forcing inputs in a
watch table and stepping single scans. Screenshots of 8 watch-table states are
in `tia-portal/screenshots/`.

**Fault latch sequence.** E-Stop forced → `FaultActive` TRUE → E-Stop released
→ `FaultActive` stays TRUE → `ResetButton` forced → `FaultActive` FALSE →
`StartButton` forced → `Motor_Run` TRUE. Each step matched my hand trace of the
code.

**Counter rollover.** I set `CountResetLimit` to 5 for the test (9999 in the
block) and stepped single scans. CV reached 5 (Boundary screenshot), the reset
fired on the next scan, and the next part counted 1 (Restart screenshot).

**Temperature alarm boundaries.** `TempAlarmHigh` at 85.0 °C and `TempAlarmLow`
at 3.0 °C against the 80.0 / 5.0 °C limits, each tested on its own.

## Bugs Found in the TIA Port

- **`FaultActive` assigned to itself.** The first SCL version had
  `#FaultActive := #FaultActive;`, so the output never showed the latch. I found
  it reading the code before the PLCSIM run and changed it to
  `#FaultActive := #FaultLatch;`.
- **Counter output never assigned.** In the PLCSIM watch table,
  `#ItemCounter.CV` counted up on each `PartSensor` pulse while `ItemCount`
  stayed at 0. The line `#ItemCount := #ItemCounter.CV;` was missing after the
  `CTU_INT` call. Adding it fixed the output.

Both versions compiled with 0 errors / 0 warnings. The compiler caught neither
bug; a code read-through caught the first and the watch table caught the
second.

## E-Stop Reset Fix (Both Platforms, Tested in CODESYS Simulation)

The first reset condition, `IF FaultLatch AND ResetButton THEN`, ran after the
E-Stop set in the same scan. With E-Stop pressed and Reset held, the latch was
set and cleared again every scan, so `FaultActive` read FALSE and `StartButton`
could run the motor. The PLCSIM run never hit this, because it reset only after
releasing E-Stop; I found it in a code review. I changed the condition to
`IF FaultLatch AND ResetButton AND EStopButton THEN` in both sources
(`EStopButton` is normally closed: TRUE = released).

Test in CODESYS simulation, writing the `_Sim` inputs in `PLC_PRG`:

| Step | Inputs | `FaultActive` | `Motor_Run` |
|---|---|---|---|
| 1 | Start state, E-Stop released | FALSE | FALSE |
| 2 | E-Stop pressed | TRUE | FALSE |
| 3 | E-Stop still pressed, Reset and Start held | TRUE | FALSE |
| 4 | Reset, Start and E-Stop released | TRUE | FALSE |
| 5 | Reset pulse | FALSE | FALSE |
| 6 | Start pulse | FALSE | TRUE |

Step 3 is the case the old condition got wrong: by trace of the old code it
gives `FaultActive` FALSE and `Motor_Run` TRUE. I did not run the old version
in simulation. Screenshot of step 3:

![Step 3: FaultLatch stays TRUE with E-Stop pressed and Reset held](codesys/screenshots/watch_estop_held_reset_blocked.png)

The SCL source has the same change, but the TIA Portal trial had expired, so
it has not been compiled or run on PLCSIM.

## Start Edge Trigger (Both Platforms, Tested in CODESYS Simulation)

`StartButton` was level-triggered: with Start held while Reset cleared the
latch, `IF StartButton AND NOT FaultLatch` set `Motor_Run` in that same scan, so
Reset effectively restarted the motor. I added an `R_TRIG` instance `StartTrig`
on `StartButton`, called every scan before the motor logic, and changed the
condition to `IF StartTrig.Q AND NOT FaultLatch THEN` in both sources.

Test in CODESYS simulation:

| Step | Inputs | `FaultActive` | `Motor_Run` |
|---|---|---|---|
| 1 | Start state, E-Stop released | FALSE | FALSE |
| 2 | E-Stop pressed | TRUE | FALSE |
| 3 | E-Stop released, Start held | TRUE | FALSE |
| 4 | Start still held, Reset pressed | FALSE | FALSE |
| 5 | Reset and Start released | FALSE | FALSE |
| 6 | New Start press, then release | FALSE | TRUE |

In step 4 `StartTrig.Q` stays FALSE because Start was already TRUE before the
latch cleared. Screenshot of step 4:

![Step 4: Motor_Run stays FALSE with Start held through Reset](codesys/screenshots/watch_start_held_through_reset.png)

In the same change I made the CODESYS counter assignment explicit:
`ItemCount := WORD_TO_INT(ItemCounter.CV);`. The Standard-library `CTU` outputs
CV as WORD and `ItemCount` is INT, which raised warning C0196 (implicit
WORD-to-INT conversion). CV never exceeds 9999, so the conversion cannot change
sign. After the change, Clean all + Rebuild all reports 0 errors / 0 warnings.
The SCL source has the Start change only (`CTU_INT` already outputs INT); it
has not been compiled.

## OPC UA: Not Working Yet

**First attempt — CODESYS.** My Python `asyncua` client was rejected by the
CODESYS OPC UA server with `BadIdentityTokenInvalid`. I did not isolate whether
the cause was the security policy, the token type or certificate trust. I then
moved to the TIA Portal port to try OPC UA there. Scripts:
`codesys/opcua-attempt/`.

**Second attempt — TIA / PLCSIM.** PLCSIM V20 Standard does not offer an OPC UA
server; I did not verify beyond that.

**Next step.** CODESYS Control Win OPC UA server with anonymous access enabled,
or a login as a device user. Modbus TCP if OPC UA still fails.

## Engineering Decisions

**`R_TRIG` on the item sensor.** A plain contact on `PartSensor` would add one
count per scan while a part blocks the sensor. `R_TRIG` gives one pulse per
FALSE→TRUE transition, so dwell time does not matter.

**Fault latch with a separate reset input.** With a direct E-Stop interlock and
`StartButton` held, the motor would restart the moment E-Stop is released.
`FaultLatch` stays set until `ResetButton`, and `Motor_Run` then still needs
`StartButton`. Keeping Reset and Start on two inputs gives the operator a
deliberate step between clearing the fault and running the motor; `StartTrig`
makes that step a new Start press, so a Start held through Reset does nothing.
The reset
condition includes `EStopButton`, so Reset does nothing while E-Stop is still
pressed. ISO 13849 reasoning applied in the E-Stop latch (simulation).

**Counter limit set in the block.** `ItemCount` returns to 0 when it reaches
`CountResetLimit` (9999). Without that reset, `CTU_INT` would stop counting at
32767.

**`SystemReady` composite bit.** `SystemReady := NOT FaultLatch AND NOT
TempAlarmHigh AND NOT TempAlarmLow` — an HMI polls one bit instead of three.

**Temperature alarms do not stop the motor (open design question).**
`TempAlarmHigh` and `TempAlarmLow` clear `SystemReady`, but nothing routes them
into `Motor_Run`. I noticed this during PLCSIM testing on 28 Aug 2026. For
product or ambient temperature an alarm may be enough, and an abrupt stop
mid-cycle can cause its own problems; for motor winding temperature it should
trip the motor. The sensor role is not defined in this project, so I left it
open. To make it a trip, set `FaultLatch` on `TempAlarmHigh` the same way E-Stop
does, so it needs the same `ResetButton` acknowledgement.

## Platform Port: CODESYS ST → TIA Portal SCL

I wrote the block in CODESYS first, then re-implemented it in TIA Portal SCL
and downloaded it to a simulated S7-1200 CPU 1214C (firmware V4.7) on PLCSIM
V20.

| Issue hit during the port | Resolution |
|---|---|
| TIA's counter instruction is typed by variant | Used `CTU_INT` (not generic CTU) to match `ItemCount`'s INT type |
| `CTU_INT` requires an explicit PV parameter | Wired `PV := CountResetLimit` so both platforms roll over at the same value |
| Reset parameter naming differs across platforms | TIA's `CTU_INT` uses `R`; CODESYS uses `RESET` |
| `R_TRIG` instance placed in Temp instead of Static | Temp clears every scan; edge detection needs the previous value, so moved to Static |
| `ItemCount` not assigned from `ItemCounter.CV` | CV counted in the PLCSIM watch table while `ItemCount` stayed 0; added `#ItemCount := #ItemCounter.CV;` |
| `FaultActive` assigned to itself | Output never showed the latch; found reading the code, changed to `#FaultActive := #FaultLatch;` |

## Python Monitoring Pipeline

| Component | What it does |
|---|---|
| `next_reading()` | Mock sensor data generator |
| `log_reading()` | CSV logger with wall-clock timestamps |
| `run_pipeline()` | Timed polling loop (`time.sleep()`-paced) tying generation and logging together |
| Dashboard | Matplotlib temperature trend against log timestamp, with HIGH/LOW sustained-alarm markers |
| Summary panel | Alarm counts, longest alarm streaks, uptime % — returned as a structured result |

The dashboard and summary panel are checked against three fixture CSVs in
`python-monitoring/fixtures/` (`dashboard_verify.csv`, `pipeline_test.csv`,
`test_alarm.csv`), including hand-built logs with known alarm crossings.

## Roadmap

- **Done — CODESYS ST block.** 0 errors / 0 warnings.
- **Done — TIA Portal SCL port.** Tested on PLCSIM V20 (trial since expired; SCL before the reset fix), 0 errors / 0 warnings.
- **Done — Python monitoring pipeline (mock data).** Generation → logging → polling → dashboard → alarm summary.
- **Next step — CODESYS OPC UA.** CODESYS Control Win OPC UA server + Python `asyncua` client reading and writing conveyor variables. First pass hit `BadIdentityTokenInvalid`; the fix to try is anonymous access or a device-user login. Fallback: Modbus TCP.
- **Then — pytest suite.** 6–8 test cases against the conveyor logic in simulation: E-Stop mid-run, start while latched, reset with E-Stop still pressed, one count per rising edge, 9999 rollover, temperature thresholds. Plus a short test report.
- **Later — multi-machine handling.** Several simulated machines feeding the same logging and alarm layer.
- **Later — reliability hardening.** Reconnect after disconnect, malformed-read handling, locked-file handling.

## Limitations

- Simulation only, no hardware. The TIA Portal and PLCSIM V20 trials have expired, so the TIA tests cannot be re-run as they are.
- The E-Stop reset and Start edge fixes in the SCL source have not been compiled or run on PLCSIM, and the TIA code-body screenshot shows the code before both fixes.
- No OPC UA or Modbus link: the Python pipeline reads mock data only.
- Temperature alarms do not stop the motor.
- No sensor wire-break detection.

## Stack

CODESYS V3 (IEC 61131-3, Structured Text) · Siemens TIA Portal V20 (SCL) ·
S7-1200 CPU 1214C · PLCSIM V20 · Python (matplotlib, csv) · Git

`asyncua` (client written against CODESYS; not connecting yet)
