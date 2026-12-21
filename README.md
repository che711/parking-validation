# parking-validation

Can you trust a parking test that never touches the floor?

This project tests how [Autoware](https://autoware.org), an open-source autopilot, parks a
self-built model car in a diagonal bay. The same scenarios run in three places:

1. **Simulator:** a digital twin of the car.
2. **Stand:** the real car with its wheels in the air. Autoware sees the car driving, but it
   stays in place.
3. **Floor:** the real car on real markings, measured by an overhead camera.

Comparing the three shows how far the cheap runs can be trusted.

The focus is the test system: scenarios, a judge, metrics and fault injection. The parking
itself is done by Autoware, which is the system under test.

## Status

**Stage 1 of 9: the judge and the scenarios.** The design is in
[docs/spec.md](docs/spec.md).

## Run

```sh
make test   # lint and all tests, no hardware needed; CI runs the same
```

## How it works

```mermaid
flowchart TD
    S["Scenario (YAML)<br/>bay, neighbouring cars, start, tolerances"] --> B["Map, start pose, goal,<br/>neighbouring cars"]
    B --> A["Autoware on a Raspberry Pi 5<br/>system under test"]
    A -->|speed and steering commands| V[Vehicle interface]
    V --> T["Digital twin<br/>simulator"]
    V --> C["Real car, ESP32-S3<br/>stand or floor"]
    T --> O["Odometry<br/>wheel speed and steering angle"]
    C --> O
    O -->|position| A
    O -->|trace| J[Judge]
    K["Overhead camera<br/>floor only"] -->|independent measurement| J
    S --> J
    J --> R["Verdict, metrics, top-view picture"]
```

- **Scenarios** cover bays at 45°, 60° and 75° with 90° as the reference, narrow and wide bays,
  neighbouring cars parked straight or askew, and different start points.
- **The judge** checks the final position and angle, clearance and contact over the whole
  manoeuvre, speed, number of direction changes, time and steering smoothness.
- **The twin and the real car share the same control code**, a plain C library that is also
  built into the ESP32 firmware.
- **Deliberate faults** check the tests themselves and the car: wrong wheelbase, flipped steering
  sign, delayed commands, lost connection, a disconnected encoder.

## Scale and standards

The car is about 1:20 or 1:13; the final choice is an open question in the spec. Lengths and
speeds are divided by the scale, time and angles stay the same.

Criteria are based on ISO 20900 and ISO 16787, and the search for dangerous scenarios follows
the idea of ISO 21448 (SOTIF). These standards do not define diagonal bays, so the bays here
are built from the perpendicular one. The project does not claim compliance with ISO.

## Limitations

- Neighbouring cars are given to Autoware as ready-made objects. Detecting them is not tested.
- On the stand the wheels carry no load. Weight, slip and inertia show up only on the floor.
- The results describe a small model car, not a full-size vehicle.

## Roadmap

| Stage | Result |
| --- | --- |
| 1. Judge and scenarios | Decides from the car's trace whether the parking succeeded |
| 2. Autoware trial on the Pi 5 | The parking part runs on the Pi, planning time is measured |
| 3. Car logic and twin | Firmware library with tests and a model of the car |
| 4. Autoware parks the twin | Nightly run of all scenarios in the simulator |
| 5. Car | Built and drives on commands from the Pi |
| 6. Car datasheet | Steering, motors, delays and backlash are measured |
| 7. Stand and floor | Comparison of simulator, stand and floor |
| 8. Bay detection by camera | The camera finds the bay and gives Autoware the goal |
| 9. Search for dangerous scenarios | A map of the conditions under which parking becomes dangerous |

## License

[MIT](LICENSE)
