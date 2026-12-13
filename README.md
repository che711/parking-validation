# parking-validation

Scenario-based validation of autonomous parking: ArduPilot Rover in simulation (SIL),
then a 1:10 RC car (HIL).

The focus is the test side, not the parking algorithm: requirements, scenarios, an independent
judge of the result, metrics, and reports. The parking algorithm is the system under test and is
kept separate, so the same tests can check any implementation.

## Approach

```mermaid
flowchart LR
    S[Scenarios<br/>YAML] --> T
    T["Test bench (pytest)<br/>scenario setup, safety limits,<br/>journal, metrics"] -->|MAVLink| A
    P[Parking algorithm<br/>system under test] -->|Guided commands| A
    A["ArduPilot Rover<br/>SITL or 1:10 car"] --> G
    G["Ground truth<br/>SITL true pose / overhead camera"] --> T
    T --> R[(Allure report<br/>run journal)]
```

- **Requirements** are derived from ISO 20900 (partially automated parking systems) and
  ISO 16787 (assisted parking systems), scaled to the model car. Each has an ID and is traced to tests.
- **Scenarios** describe the parking slot, obstacles and start pose: parallel and perpendicular parking.
- **Judge**: the result is measured independently of the vehicle, from the simulator's true pose
  and later from an overhead camera with an ArUco marker.
- **Metrics**: position and heading error in the slot, minimum clearance to obstacles,
  number of manoeuvres, time, contact.
- **Same tests in SIL and HIL**: the backend changes, the tests do not.

## Status

Stage 1: getting started with ArduPilot Rover SITL.

## Roadmap

1. ArduPilot Rover SITL, driving the rover over MAVLink in Guided mode
2. Requirements and scenarios from ISO 20900 / ISO 16787
3. Test bench on SITL: judge, metrics, journal, Allure report, CI
4. Reference parking algorithm (system under test)
5. Robustness: sensor noise, latency, position drift, parameter sweeps
6. 1:10 RC car with ArduPilot and an overhead camera judge (HIL)
7. ESP32 fault-injection box in the sensor line

## License

MIT
