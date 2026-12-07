# Corrugator HMI — Training Station v0.1

An original industrial HMI simulator in Python and Streamlit, inspired by a generic single-facer corrugating process. Uses synthetic physics and explicitly virtual signals. This is not an OEM HMI, safety PLC, or production control system. No hardware is connected.

## Run locally (Windows, Linux or macOS)

Requirements: Python 3.11 or 3.12, a web browser, and internet access for initial dependency installation.

1. Extract this ZIP.
2. Open a terminal in the extracted `HMI_Simulator` folder.
3. Create an isolated Python environment:

   ```
   python -m venv .venv
   ```

4. Activate it:

   Windows PowerShell: ` .\.venv\Scripts\Activate.ps1 `

   Linux/macOS: ` source .venv/bin/activate `

   Alternatively use the environment's Python executable directly below if activation is restricted.

5. Install the dependencies and launch:

   ```
   python -m pip install -r requirements.txt
   python -m streamlit run app.py
   ```

   Open the Local URL displayed by Streamlit (normally http://localhost:8501).
   Press Ctrl+C in the terminal to stop the server.

## Use the HMI

- **START / STOP:** start and decelerate the virtual machine.
- **Setpoints:** choose B flute (250 m/min cap), C flute (200), or double wall (140, illustrative line-level recipe cap), change speed, simulated roll temperature, steam and starch gap.
- **Process overview:** graphical process synoptic, live metrics, start permissives, simulated paper flow and marker output.
- **Live trends:** speed, temperature, steam, load and tank trends. Download the 600-sample ring buffer to CSV.
- **Alarm console:** active causes, latched trips, acknowledgment and CSV event journal.
- **Virtual PLC I/O:** monitor example digital and analog tags.
- **Fault training:** inject a paper jam, drive overload, low steam or sensor failure. Clear the injected cause, reset the latch, then manually restart. Acknowledgment alone does not clear a trip.
- **E-STOP:** latch the simulated trip. Release it, reset and manually restart.
- **Paused training:** turn off Live simulation and advance in single-second steps.
- **New simulation session:** resets the model, history and setpoints.

## Training scenario

1. Press START with the default settings and watch the speed ramp to its setpoint.
2. Raise the speed and compare actual speed with the demanded speed on the live trends.
3. Go to Fault training, inject Paper jam, and view the active alarm and virtual I/O.
4. Acknowledge all alarms. Confirm the trip remains latched and the start command is rejected.
5. Remove injected faults, reset the trip, and manually start again.
6. Let the simulated board accumulate 50 m: a virtual yellow starter-point marker is detected and the simulated output pulses for 1.5 seconds.

## Architecture

```
Operator controls / training faults
              |
          Streamlit HMI
              |
       Simulation state machine
              |
 Synthetic process dynamics / I/O
              |
 Alarm journal + historian + graphics
```

- `app.py`: HMI presentation, user controls, simulated telemetry refresh.
- `simulator.py`: testable state machine, permissives, alarm latching, simplified process dynamics, and history.
- `test_simulator.py`: six model tests (including subtests for each injected trip).
- `test_app.py`: simulated HMI interaction walkthrough using Streamlit AppTest.
- `.streamlit/config.toml`: original dark HMI theme.

Run the tests:

```
python -m unittest -v test_simulator
python test_app.py
```

## Assumptions and limitations

All values and thresholds other than the user's example recipe speed limits are illustrative, not manufacturer specifications or validated safe operating limits. The double-wall selection illustrates a line recipe limit rather than physically modelling the entire corrugator. Temperature, steam pressure, acceleration, load, starch consumption and marker timing are simplified equations, not measured machine behaviour. Virtual addresses are examples only. The marker detector is simulated; there is no camera, actual OpenCV processing or servo actuation. Live refresh is best-effort while the app session is open; simulator time pauses when the session is inactive. Data is held in session memory; export before resetting or closing.

This project is not suitable for real machinery, commissioning, process control or safety validation.
