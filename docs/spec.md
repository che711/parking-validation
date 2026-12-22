# Specification: testing Autoware diagonal parking

Updated: 22 December 2026

This is the project's only document. Decisions, the plan and the current step are recorded here; no other documents are created.

## Current step

**Stage 1. Parking judge and scenarios.** No hardware needed.

First task: move the vehicle config from the 1:13 car to the stock Autoware vehicle (see "Vehicle"). `config/car.yaml` gets the sizes from that table, the `scale` field and the scaling code are removed, and the expected values in `tests/` follow the "Vehicle" and "Numbers" sections.

## Goal

Build a test system that checks how Autoware, an open-source autopilot, parks a car in a diagonal bay. The outcome is a test architect's portfolio: code on GitHub, figures from real runs, and a write-up in Russian.

The main results:

1. **A map of dangerous conditions:** at which bay angle, bay width, delay and neighbour position Autoware parks dangerously or cannot park at all.
2. **Proof that the tests work:** the share of deliberately introduced errors that the tests catch.
3. **Simulator vs stand:** the same scenarios run in the stock simulator and with a real vehicle controller, and the difference is visible. This shows how far the cheap runs can be trusted.

The project should also answer a personal question: does the skill of a test system architect carry over from home security to a new field? What carried over at once and what had to be learned from scratch is written down along the way. This goes into the final write-up.

## Decisions

| Topic | Decision |
| --- | --- |
| System under test | The Autoware parking scenario: `costmap_generator` builds the occupancy map, `freespace_planner` searches for a path, then trajectory following takes over |
| Second system under test | Our own vehicle controller on an ESP32-S3: it must carry out commands correctly and stop safely on a fault |
| Where Autoware runs | On the Linux computer, in Docker |
| Versions | ROS 2 Jazzy, Docker image `ghcr.io/autowarefoundation/autoware:universe-jazzy-2.0.0` |
| Vehicle | The stock `sample_vehicle` at full size. There is no physical car and no scaling |
| Simulator | The stock `simple_planning_simulator` from Autoware |
| Stand | Two boards joined by wires. The first is a real vehicle controller. The second pretends to be the motors, encoders and steering. Soldered on a perfboard; the ESP32 boards sit in sockets |
| Second board | ESP32-S3: enough free pins, has MCPWM and PCNT, and the firmware of both boards is built for one chip |
| Shared code | The controller logic and the vehicle model are two plain C libraries. The boards and the computer run the same code |
| What the judge sees | The true position of the vehicle: from the simulator, or from the vehicle model on the second board. Never the position the controller reports about itself |
| Parking view | A top view drawn from the trace: bay, neighbouring cars, path, clearance. Used in reports and video, does not affect the verdict |
| Criteria | Based on ISO 20900 and ISO 16787. ISO 20900 is the main one: there the system controls both steering and speed, as it does here. In ISO 16787 the system only steers; bay sizes and speeds are taken from it. Dangerous scenarios are searched for following the idea of ISO 21448 (SOTIF) |
| Neighbouring cars | Autoware receives them as ready-made objects from the scenario. Detection of neighbouring cars is not tested |
| Test stack | Python 3.12, pytest, hypothesis, shapely for outlines and contact, lanelet2 for reading back the generated maps, matplotlib for the top view, pydantic for the YAML schemas, ruff. CI on GitHub Actions runs `make test` |

**Why there is no self-built car.** It took 12–18 of the 26–39 weeks and nearly all of the money, and the main risk was the backlash of a printed steering linkage, not the tests. Scaling added a risk of its own: the planner's tolerances are set for a full-size vehicle. The geometry and parts list of the 1:13 car stay in the history of this file (commit `5698d0c`).

## How it works

1. A scenario in YAML: bay angle and width, neighbouring cars, start, tolerances.
2. From the scenario, a program builds a lanelet2 map, the start pose, the goal and the neighbouring cars.
3. Autoware builds a path and issues speed and steering commands.
4. The commands pass through the fault node. Normally it changes nothing. In fault scenarios it delays, drops or distorts commands. Autoware's code is not touched.
5. The commands go to one of three places (see the table).
6. Speed, steering angle and position travel back to Autoware.
7. The judge receives the vehicle's true trace and gives a verdict.

| Place | What carries out the commands | What it is for |
| --- | --- | --- |
| `sim` | The stock Autoware simulator | Many scenarios, search for dangerous conditions |
| `twin` | Controller library and vehicle model, both on the computer | Debugging the C code without boards, CI |
| `hil` | A real ESP32-S3 with the firmware, the vehicle model on the second board | Real signals, delays and failures |

Between the places only the bottom layer changes. Scenarios, the fault node and the judge are the same.

The stock simulator is switched off with `launch_dummy_vehicle:=false`, and our node takes its place. It reads `/control/command/control_cmd`, `/control/command/gear_cmd` and `/initialpose3d`, answers `/control/control_mode_request`, and publishes `/localization/kinematic_state`, `/localization/acceleration` and the topics under `/vehicle/status/`.

## Plan

The stages run one after another. Durations assume 10 hours a week, 14–22 weeks in total.

| Stage | Result | Duration, weeks | Published on GitHub |
| --- | --- | --- | --- |
| 1. Judge and scenarios | Decides from the vehicle's trace whether the parking succeeded | 2–3 | yes |
| 2. Autoware trial | One parking run passes on the computer, planning time and load are measured | 1 | no |
| 3. Autoware parks in the simulator | Automatic run of all scenarios, with deliberate errors | 3–5 | yes |
| 4. Controller and vehicle model | Two C libraries with tests, working together on the computer | 3–4 | together with stage 5 |
| 5. Stand of two boards | The same scenarios with a real controller, plus failures | 3–5 | yes |
| 6. Search for dangerous scenarios | A map of the conditions under which parking becomes dangerous | 2–4 | yes |

Stage 2 comes early because everything else depends on it. After stage 3 the project is already a finished publication, even if the stand is delayed.

## Stages in detail

### Stage 1. Judge and scenarios

- Vehicle config: length, width, wheelbase, track, maximum steering angle. The program calculates all sizes and speeds from it.
- Scenarios: bays at 45°, 60°, 75° and a 90° reference; narrow and wide; neighbouring cars present, absent or parked askew; different start points.
- Judge input is a trace: time, position, heading, speed, steering angle. The trace is resampled to a 20 ms step.
- Rules: the vehicle is inside the bay; offset from the bay axis; angle to the axis; clearance to neighbouring cars and lines over the whole manoeuvre; no contact; speed within the limit; number of direction changes; manoeuvre time; steering smoothness. Contact is calculated from the vehicle's outline.
- The verdict separates three outcomes: parked, parked badly, and no path found. A refusal to park in a bay that is too narrow is not the same as hitting a neighbour.
- Output: `junit.xml`, `metrics.jsonl` and a top-view picture.
- Testing the judge itself: reference traces with a known answer; traces exactly at the tolerance and 1 mm beyond it; rotating and mirroring the whole scene does not change the verdict.

**Done when** the judge scores all reference traces correctly, the tests run in CI, and the map of every scenario loads in the lanelet2 library with the bay, the lines and the neighbouring cars where the scenario puts them. Opening the maps in Autoware is checked in stage 2.

### Stage 2. Autoware trial

- Run the parking example with the sample map in Docker on the computer.
- Then one scenario of our own: map, start, goal and neighbouring cars from YAML, without clicking in RViz.
- Measure planning time, CPU load and memory. Autoware recommends 8 cores; the computer has 4, so modules that parking does not need are switched off if the load is too high.
- Measure the image size and one run in GitHub Actions. This answers open question 2.

**Done when** the maps of all stage 1 scenarios open in Autoware, one diagonal scenario starts with one command and its trace reaches the judge, and the planning time is recorded.

### Stage 3. Autoware parks in the simulator

- The full set of scenarios at night, a short set of 20–30 on every commit. Each scenario is run several times and the spread goes into the report.
- Command delay of 100, 200 and 300 ms: at which one parking breaks down. At the highest forward speed the vehicle covers 0.28, 0.56 and 0.83 m in that time.
- Lost commands in the middle of a manoeuvre: what the vehicle does and how far it travels.
- Mutants, meaning errors introduced on purpose: wrong wheelbase, overstated steering angle, degrees instead of radians, flipped steering sign. The tests must catch them. Survivors are examined separately: trajectory following itself can cancel out a small error.

**Done when** there is a success table of bay angle × bay width, the planning time, and the share of mutants caught.

### Stage 4. Controller and vehicle model

- Controller library, plain C with no ESP-IDF calls: a speed controller for each rear wheel, an electronic differential, steering, a stop on loss of connection and on a sensor fault.
- Vehicle model library, also plain C: motors (inertia, dead zone), steering (delay, speed, backlash), encoders, motion of the vehicle (bicycle model).
- The `twin` place: both libraries and the ROS 2 node that connects them to Autoware.
- Mutants for the controller: wrong differential coefficient, swapped wheels, no stop on loss of connection.

**Done when** both libraries build in CI for the ESP32 and the computer, their tests are green, Autoware parks the twin, and the difference between the twin and the stock simulator is measured.

### Stage 5. Stand of two boards

- Firmware for both boards around the libraries from stage 4, wiring from "Stand", the link to the computer.
- Before soldering: join the boards with jumper wires, one signal of each kind (motor, steering, encoder, angle sensor, reset). Solder once the firmware of both boards understands them.
- Checking the stand before using it: the second board outputs a known speed and angle, and the controller must report the same values. One signal of each kind is compared with the oscilloscope.
- The scenarios from stage 3 with a real controller. The runs are in real time, so the set is smaller: at least 10 scenarios, several repeats each.
- Failures, switched on by a command from the test:

| Failure | How it is made | What is checked |
| --- | --- | --- |
| Encoder wire breaks | The second board disconnects its output pin | The controller notices and stops the motors |
| Steering sensor freezes | The second board keeps sending the old angle | The controller notices the mismatch with the command |
| Steering does not reach the angle | A limit in the vehicle model | The vehicle does not hit a neighbour |
| A motor drops out for 300 ms | The model ignores the signal of one motor | The vehicle stays on the path or stops |
| Connection to the computer is lost | The commands stop | Time and distance to a stop |
| The controller restarts mid-manoeuvre | The second board pulls the reset pin | Motors are off during the start and do not turn on by themselves |
| Supply voltage sags | By hand, on the KORAD. The controller's USB cable has no +5 V wire, otherwise the computer powers the board | The controller does not send random signals to the motors |

**Done when** there is a "simulator vs stand" table for at least 10 scenarios, every failure in the table has a measured result, and everything except the voltage sag runs with `make hil`.

### Stage 6. Search for dangerous scenarios

- Vary the bay angle and width, the skew of neighbouring cars, the start, the goal error, the delay and the steering backlash.
- First an even sweep, then a search in the direction where the clearance to the neighbouring car shrinks.
- Each failure found is reduced to the minimum set of conditions.
- The 10 worst scenarios are repeated on the stand. If a failure does not reproduce, the reason is found and written down.
- Two Autoware configurations are compared. The first candidate for the second one is `max_turning_ratio` (see "Numbers").

**Done when** there is a map of dangerous conditions confirmed on the stand, and a comparison of two Autoware configurations.

## Stand

```text
Computer                    Board 1: controller          Board 2: vehicle model
Autoware, fault node  <-->  ESP32-S3, our firmware  <-->  motors, encoders, steering
judge                 <--------------- true position ---- USB
```

| Signal | From → to | Lines |
| --- | --- | --- |
| Left and right motor: PWM and direction, as for a TB6612FNG driver | 1 → 2 | 6 |
| Steering servo: PWM | 1 → 2 | 1 |
| Left and right encoder: phases A and B | 2 → 1 | 4 |
| Steering angle: PWM, as on the OUT pin of an AS5600 | 2 → 1 | 1 |
| Reset of the controller | 2 → 1 | 1 |

- 13 signal lines and a common ground. Both boards use 3.3 V. A resistor of about 1 kΩ in each line protects the pins if both sides drive it at once.
- The controller talks to the computer through micro-ROS over USB. The second board sends the true state over its own USB.
- Autoware receives the position calculated from the encoders and steering angle that the controller reports. The judge receives the true position from the second board. The difference between them is an odometry error and is also a metric.
- With 4096 counts per wheel turn, one count is 0.59 mm of travel, and at 3.33 m/s there are about 5700 counts per second.

## Vehicle

`sample_vehicle` from Autoware 2.0.0, `vehicle_info.param.yaml`.

| Quantity | Value |
| --- | --- |
| Overall size | 4.89 × 1.896 m |
| Wheelbase | 2.79 m |
| Track | 1.64 m |
| Overhangs | front 1.0, rear 1.1, sides 0.128 m |
| Wheels | radius 0.383, width 0.235 m |
| Maximum steering angle | 0.70 rad (40.1°) |
| Minimum turning radius | 3.31 m at the centre of the rear axle |

The stock simulator adds its own delays: 0.24 s dead time and a 0.27 s time constant for steering, 0.1 s and 0.1 s for acceleration. The vehicle model starts from the same values, so the first comparison is a fair one.

## Numbers

| Quantity | ISO 16787 rule | This vehicle |
| --- | --- | --- |
| Bay width | vehicle width + 1.2 m | 3.10 m |
| Bay depth | vehicle length | 4.89 m |
| Forward speed | up to 10 km/h | up to 2.78 m/s |
| Reverse speed | 7–12 km/h | 1.94–3.33 m/s |

These standards have no diagonal bays. We build them from the perpendicular one: same width and depth, with the bay turned relative to the aisle. Along the aisle it takes up 3.21 m at 75°, 3.57 m at 60° and 4.38 m at 45°. We write "based on ISO", not "compliant with ISO". The texts of the standards are not published in the repository.

Settings as shipped with Autoware 2.0.0 (`autoware_launch` 0.53.0):

| Parameter | Shipped | What it means for the tests |
| --- | --- | --- |
| `waypoints_velocity` | 5.0 m/s | 18 km/h, above the limit. We set 2.2 m/s (8 km/h), which fits both speed rules |
| `max_turning_ratio` | 0.5 | The planner uses half of the steering angle: the radius is 7.64 m instead of 3.31 m |
| `vehicle_shape_margin_m` | 0.4 m | Added to the length and to the width, so 0.2 m on each side |
| `lateral_goal_range` | 0.5 m | The search accepts ±0.25 m |
| `longitudinal_goal_range` | 1.0 m | The search accepts ±0.5 m, while the bay is exactly as deep as the vehicle is long |
| `angle_goal_range` | 6° | The search accepts ±3° |
| `th_arrived_distance_m` | 0.5 m | Once stopped, how far from the end of a path segment still counts as arrived |
| `th_course_out_distance_m` | 1.0 m | Deviation from the path that triggers replanning |
| `astar.near_goal_distance` | 3.0 m | |
| `astar.expansion_distance` | 0.5 m | |
| `costmap_generator`: `grid_resolution` | 0.3 m | Coarse next to a gap of 0.6 m between the vehicle and the line |
| `costmap_generator`: `expand_polygon_size` | 0.5 m | Neighbouring cars are enlarged; narrow bays may end with "no path found" |

The first full run uses the shipped settings, except for the speed.

## General rules

- Every run produces `junit.xml` and `metrics.jsonl`. Each metrics line holds: project, version, place (`sim`, `twin`, `hil`), scenario, metric, value, run number.
- Everything starts with one command and no hardware. This mode runs in GitHub Actions on every commit. On the stand it is `make hil`.
- Sizes are not typed into the code by hand; they come from the vehicle config.
- A publication is ready when: the no-hardware mode runs on a clean machine, CI is green, an example of a real run is included (except for stage 1), the README describes how to run it, the results and the limitations, and a post is written.

## Limitations

- The stand has no mechanics: no weight, slip or tyre grip. They exist only in the model.
- The results describe Autoware with the stock vehicle, not a particular real car.
- The controller is our own. It shows how to test a vehicle controller, not the quality of a production one.

## Hardware

**Available:** ESP32-S3, KORAD KA3005DS, Rigol DHO804, Linux computer with 4 cores and 32 GB of memory.

**To buy:** nothing for stages 1–4. For stage 5:

- ESP32-S3 DevKitC-1: 1 (2 if the available ESP32-S3 is busy in another project)
- 1 kΩ resistors: 13 and some spare
- perfboard, about 9×15 cm, 2.54 mm pitch: 1
- 1×22 female headers: 4; 1×40 male header for the oscilloscope probes: 1
- hook-up wire, and a few jumper wires for the check before soldering
- USB data cables: 2, and one more with the +5 V wire cut

## Open questions

1. **Final position tolerances.** The open part of the ISO standards does not give them. In stage 1 we set our own values and mark them as such. The full texts of the standards cost CHF 159 each; buying them is optional.
2. **Where the nightly run lives.** GitHub Actions or the home computer. Decided in stage 2, after measuring the image size and the time of one run.

## Ideas for later

Not part of the plan.

- A ready-made MentorPi A1: the same scenarios on a real small car, on a stand and on the floor. Decided after stage 6. A self-built car is not considered.
- Bay detection by camera: line wear, shadows, glare.
- Parallel bays and a garage according to ISO 20900.
- Autoware on a Raspberry Pi 5: how planning time changes on a weak computer.
- A "hold to drive" button: release it and the car stops. Similar to parking supervised by a person outside the car in ISO 20900.

## Links

- [Autoware: Docker images](https://docs.autoware.org/main/installation/autoware/docker-installation/)
- [Autoware: planning simulation](https://docs.autoware.org/main/simulation/planning-simulation/)
- [Autoware: freespace_planner](https://autowarefoundation.github.io/autoware_universe/main/planning/autoware_freespace_planner)
- [Autoware: costmap_generator](https://autowarefoundation.github.io/autoware_universe/main/planning/autoware_costmap_generator/)
- [Autoware: stock simulator](https://github.com/autowarefoundation/autoware_simple_planning_simulator)
- [Autoware: vehicle interface](https://docs.autoware.org/main/design/autoware-architecture-v1/components/vehicle/)
- [micro-ROS for ESP-IDF](https://components.espressif.com/components/micro-ros/micro_ros_espidf_component)
- [ISO 16787:2017, open part](https://cdn.standards.iteh.ai/samples/73768/c1497268d8e849aaaf8c211959655057/ISO-16787-2017.pdf)
- [ISO 20900:2023](https://www.iso.org/standard/82953.html)
