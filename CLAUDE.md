# parking-validation — context

Portfolio project. Goal: show ADAS-style test engineering (requirements → scenarios →
metrics → reports, SIL → HIL), not a clever parking algorithm.

## Decisions
- Autopilot: ArduPilot Rover (still learning it, may change). Talk to it only over MAVLink
  (pymavlink), keep our code MIT; ArduPilot itself is GPLv3.
- Start in SITL; no car yet. Hardware later: 1:10 RC car + flight controller + Raspberry Pi
  + overhead camera with ArUco as the judge.
- Test bench and parking algorithm (system under test) are separate; tests must work for any
  implementation and on any backend (SITL / real car).
- Judge is independent of the vehicle: SITL true pose, later the overhead camera.
- Requirements from ISO 20900 / ISO 16787, scaled, with IDs traced to tests.
- Ideas to reuse from ../fixture-mcp-esp32: strict tool contract, safety limits on the
  executing side (e-stop, timeouts, speed limits, stop on link loss), JSONL run journal,
  same tests on sim and hardware, fault injection. Later: ESP32 there becomes a
  fault-injection box in the sensor line.

## Known pitfalls
- ArduPilot has no parking mode: parking = companion script sending Guided commands
  (reverse supported) or a Lua script.
- Basic Rover SITL likely does not simulate obstacles for rangefinders; start with
  parking on a known map, add perception (Gazebo) later.
- Indoors there is no GPS: position must come from outside, which must not be the same
  source as the judge.

## Next step
Stage 1: run Rover SITL, connect with MAVProxy/QGroundControl, pymavlink script that
switches to Guided and drives forward/backward.

