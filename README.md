# parking-validation

When does an autopilot park dangerously, and would the tests notice?

This project tests how [Autoware](https://autoware.org), an open-source autopilot, parks a car
in a diagonal bay. The same scenarios run in two places:

1. **Simulator:** the stock Autoware simulator with the stock vehicle.
2. **Stand:** a real vehicle controller on an ESP32-S3. A second board pretends to be the motors,
   encoders and steering, so wires can break and power can fail without a car.

Comparing the two shows how far the cheap runs can be trusted.

The focus is the test system: scenarios, a judge, metrics and fault injection. The parking
itself is done by Autoware, which is the system under test.

## Status

**Stage 1 of 6: the judge and the scenarios.** The design is in
[docs/spec.md](docs/spec.md).

## Run

```sh
make test   # lint and all tests, no hardware needed; CI runs the same
```

## How it works

```mermaid
flowchart TD
    S["Scenario (YAML)<br/>bay, neighbouring cars, start, tolerances"] --> B["Map, start pose, goal,<br/>neighbouring cars"]
    B --> A["Autoware<br/>system under test"]
    A -->|speed and steering commands| F["Fault node<br/>delays, drops, distortions"]
    F --> T["Stock simulator"]
    F --> C["Vehicle controller<br/>ESP32-S3"]
    C <-->|motor, servo, encoder signals| P["Vehicle model<br/>second board"]
    T -->|position| A
    C -->|position from encoders| A
    T -->|true position| J[Judge]
    P -->|true position| J
    S --> J
    J --> R["Verdict, metrics, top-view picture"]
```

- **Scenarios** cover bays at 45°, 60° and 75° with 90° as the reference, narrow and wide bays,
  neighbouring cars parked straight or askew, and different start points.
- **The judge** checks the final position and angle, clearance and contact over the whole
  manoeuvre, speed, number of direction changes, time and steering smoothness.
- **The controller and the vehicle model are plain C libraries.** They run on the boards and also
  together on the computer, so CI needs no hardware.
- **Deliberate faults** check the tests themselves and the controller: wrong wheelbase, flipped
  steering sign, delayed commands, lost connection, a broken encoder wire, a restart
  mid-manoeuvre.

## Standards

Criteria are based on ISO 20900 and ISO 16787, and the search for dangerous scenarios follows
the idea of ISO 21448 (SOTIF). These standards do not define diagonal bays, so the bays here
are built from the perpendicular one. The project does not claim compliance with ISO.

## Limitations

- Neighbouring cars are given to Autoware as ready-made objects. Detecting them is not tested.
- The stand has no mechanics. Weight, slip and tyre grip exist only in the model.
- The results describe Autoware with its stock vehicle, not a particular real car.

## Roadmap

| Stage | Result |
| --- | --- |
| 1. Judge and scenarios | Decides from the vehicle's trace whether the parking succeeded |
| 2. Autoware trial | One parking run passes on the computer, planning time is measured |
| 3. Autoware parks in the simulator | Automatic run of all scenarios, with deliberate errors |
| 4. Controller and vehicle model | Two C libraries with tests, working together on the computer |
| 5. Stand of two boards | The same scenarios with a real controller, plus failures |
| 6. Search for dangerous scenarios | A map of the conditions under which parking becomes dangerous |

## License

[MIT](LICENSE)
