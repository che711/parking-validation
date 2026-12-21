# Specification: testing Autoware diagonal parking

Updated: 21 December 2026

This is the project's only document. Decisions, the plan and the current step are recorded here; no other documents are created.

## Current step

**Stage 1. Parking judge and scenarios.** No hardware needed.

**In parallel, started early: car mechanics from stage 5**, beginning with the steering knuckle and linkage. Reason: backlash in printed parts is the main mechanical risk, and parts take weeks to arrive. Size, scale and steering geometry are chosen (see "Car geometry").

## Goal

Build a test system that checks how Autoware, an open-source autopilot, parks a self-built model car in a diagonal bay. The outcome is a test architect's portfolio: code on GitHub, figures from real runs, and a write-up in Russian.

The main result: the same scenarios run in the simulator, on the stand and on the floor, and the difference between the results is visible. This shows how far the cheap runs can be trusted.

The project should also answer a personal question: does the skill of a test system architect carry over from home security to a new field? What carried over at once and what had to be learned from scratch is written down along the way. This goes into the final write-up.

## Decisions

| Topic | Decision |
| --- | --- |
| System under test | The Autoware parking scenario: `costmap_generator` builds the occupancy map, `freespace_planner` searches for a path, then trajectory following takes over |
| Where Autoware runs | Entirely on a Raspberry Pi 5 on board the car, parking part only |
| Versions | ROS 2 Jazzy, Ubuntu 24.04, Docker image `ghcr.io/autowarefoundation/autoware:universe-jazzy-2.0.0` |
| Car | Self-built, 1:13, 328 × 159 mm including wheels. Layout taken from the MentorPi A1: a narrow frame with the wheels outside it and short coaxial rear motors; the wheelbase is stretched to 1:13 proportions and the front axle is our own, with Ackermann geometry (the MentorPi's front wheels stay parallel). Printed on an A1 mini, ESP32-S3, TB6612FNG, two rear gear motors with encoders, a steering servo, one AS5600 in each steering knuckle |
| Simulator | A digital twin of the car. The firmware control logic is a separate C library, the same one in the ESP32 and in the twin |
| Stand | The car sits on a stand with its wheels in the air. Its position is calculated from wheel speed and steering angle, so Autoware sees the car driving |
| Parking view | During a run on the stand, a screen shows a top view: the markings and neighbouring cars move around the car, so it is clear whether it is getting into the bay. This is for demonstration and video, and does not affect the judge's verdict |
| Floor | The same scenarios on markings made of tape. Autoware takes its position from the same odometry as on the stand. An overhead camera with an AprilTag is an independent measuring instrument; Autoware does not see it |
| Criteria | Based on ISO 20900 and ISO 16787, at the scale of the car. ISO 20900 is the main one: there the system controls both steering and speed, as it does here. In ISO 16787 the system only steers; bay sizes and speeds are taken from it. Dangerous scenarios are searched for following the idea of ISO 21448 (SOTIF) |
| Neighbouring cars | Autoware receives them as ready-made objects from the scenario. Detection of neighbouring cars is not tested |
| Car camera | USB. The main route is rendered frames through v4l2loopback; the real camera is cross-checked on a tablet and on the floor |
| Test stack | Python 3.12, pytest, hypothesis, shapely for outlines and contact, matplotlib for the top view, pydantic for the YAML schemas, ruff. CI on GitHub Actions runs `make test` |

## How it works

1. A scenario in YAML: bay angle and width, neighbouring cars, start, tolerances.
2. From the scenario, a program builds a lanelet2 map, the start pose, the goal and the neighbouring cars.
3. Autoware on the Pi builds a path and issues speed and steering commands.
4. The vehicle interface (a ROS 2 node) passes the commands to the ESP32 through micro-ROS over USB. In the simulator, the twin takes the place of the ESP32.
5. Wheel speed and steering angle travel back. The odometry node calculates the position from them and passes it to Autoware.
6. The judge receives the car's trace and gives a verdict.

Between the simulator, the stand and the floor only the bottom layer changes: the twin or the real car. Everything above it is the same.

## Plan

The stages run one after another. Durations assume 10 hours a week, 26–39 weeks in total.

| Stage | Result | Duration, weeks | Published on GitHub |
| --- | --- | --- | --- |
| 1. Judge and scenarios | Decides from the car's trace whether the parking succeeded | 2–3 | yes |
| 2. Autoware trial on the Pi 5 | The parking part runs on the Pi, planning time is measured | 1 | no |
| 3. Car logic and twin | Firmware library with tests and a model of the car on the computer | 3–4 | together with stage 5 |
| 4. Autoware parks the twin | Nightly run of all scenarios in the simulator | 3–5 | yes |
| 5. Car | Built and drives on commands from the Pi | 5–8 | yes |
| 6. Car datasheet | Steering, motors, delays and backlash are measured | 3–4 | yes |
| 7. Parking on the stand and on the floor | Comparison of simulator, stand and floor | 4–6 | yes |
| 8. Bay detection by camera | The camera finds the bay and gives Autoware the goal | 3–4 | yes |
| 9. Search for dangerous scenarios | A map of the conditions under which parking becomes dangerous | 2–4 | yes |

Stage 2 comes early because everything else depends on it. If the Pi cannot calculate the path in time, the planner moves to the computer and trajectory following stays on the Pi.

## Stages in detail

### Stage 1. Judge and scenarios

- Car config: length, width, wheelbase, track, maximum steering angle, scale. The program calculates all sizes and speeds from it.
- Scenarios: bays at 45°, 60°, 75° and a 90° reference; narrow and wide; neighbouring cars present, absent or parked askew; different start points.
- Judge input is a trace: time, position, heading, speed, steering angle. The step is 20 ms.
- Rules: the car is inside the bay; offset from the bay axis; angle to the axis; clearance to neighbouring cars and lines over the whole manoeuvre; no contact; speed within the limit; number of direction changes; manoeuvre time; steering smoothness. Contact is calculated from the car's outline.
- Output: `junit.xml`, `metrics.jsonl` and a top-view picture.
- Testing the judge itself: reference traces with a known answer; traces exactly at the tolerance and 1 mm beyond it; rotating and mirroring the whole scene does not change the verdict.

**Done when** the judge scores all reference traces correctly, the tests run in CI, and the maps built from scenarios open in Autoware. The last point is checked on the computer in Docker.

### Stage 2. Autoware trial on the Pi 5

- Run the Autoware image and one parking scenario on the Pi with the stock simulator.
- Recalculate the settings for the car's scale and get the planner to find a path.
- Measure planning time, CPU load and memory on the Pi and on the computer.

**Done when** one diagonal scenario passes on the Pi and the planning time is recorded.

### Stage 3. Car logic and twin

- A C library with no ESP-IDF calls: a speed controller for each wheel, an electronic differential, steering, a stop on loss of connection.
- The twin is a ROS 2 node: the same library plus models of the motors (inertia, dead zone), the servo (delay, speed, backlash) and the motion (bicycle model).

**Done when** the library builds in CI for both the ESP32 and the computer, its tests are green, and the difference between the twin and the stock Autoware simulator is measured.

### Stage 4. Autoware parks the twin

- The full set of scenarios at night, a short set of 20–30 on every commit. Each scenario is run several times and the spread goes into the report.
- Command delay of 100, 200 and 300 ms: at which one parking breaks down.
- Loss of connection in the middle of a manoeuvre: distance to stop.
- Mutants, meaning errors introduced on purpose: wrong wheelbase, overstated steering angle, degrees instead of radians, flipped steering sign, wrong differential coefficient. The tests must catch them. Survivors are examined separately: trajectory following itself can cancel out a small error.

**Done when** there is a success table of bay angle × bay width, the planning time, and the share of mutants caught.

### Stage 5. Car

- Start with the steering linkage: backlash in printed parts is the main mechanical risk. The knuckle pivots run in bearings or metal bushings, the tie rods are metal. The different angles of the inner and outer wheels (Ackermann geometry) are built into the shape of the knuckles and the length of the tie rods.
- The knuckle and servo reach 42° on the inner wheel and 30° on the outer one: that is 35° in the bicycle model with this track and wheelbase. `CarConfig.ackermann_wheel_angles` gives the numbers.
- The AS5600 magnet sits exactly on the knuckle's axis of rotation, otherwise the angle reading will be wrong.
- Then the frame, the rear drive, the firmware around the library from stage 3, and the link to the Pi.

**Done when** the car drives on commands from the Pi, and the speed ratio of the rear wheels in a turn matches the calculation within the tolerance.

### Stage 6. Car datasheet

- Measured on the stand: steering command → actual angle of both wheels, backlash, delay, motor dead zone, smoothness at parking speed, time to change direction, spread over 100 repeats, drift over an hour.
- Turning is cross-checked in two ways: from the steering angle and from the speed difference of the rear wheels.
- Wheelbase and wheel diameter are measured precisely. A 1% error in diameter gives about 15 mm over a 1.5 m path, and the stand will not notice it by itself.
- The spread over repeats is used to check the judge's tolerances: they must be noticeably larger than the car's own spread.

**Done when** the datasheet is stored in YAML and the twin that uses it reproduces the car's behaviour.

### Stage 7. Parking on the stand and on the floor

- All stage 4 scenarios on real hardware, with the parking view on the screen.
- Failures: the steering does not reach the angle, a motor drops out for 300 ms, an encoder disconnects, the link between the Pi and the ESP32 breaks. The car must stop.
- Floor runs for comparison. Before them, measure the error of the overhead camera: the tag is placed at known points. The error must be several times smaller than the judge's tolerances.
- "Simulator vs stand" shows the quality of the model and the datasheet. "Stand vs floor" shows the physics: weight, slip, inertia.

**Done when** there is a "simulator, stand, floor" table for at least 10 scenarios.

### Stage 8. Bay detection by camera

- Static mode: a bay at a known angle and distance; the detected angle, width and goal are checked.
- Line wear (intact, 70%, 40%), shadows, glare, traces of old markings.
- Closed-loop mode: frames are rendered from the car's position on the stand, and the whole parking manoeuvre runs from the camera.

**Done when** there is a table of angle × line wear, the difference between rendered frames and the real camera is measured, and camera-based parking passes on the stand.

### Stage 9. Search for dangerous scenarios

- Vary the bay angle and width, the skew of neighbouring cars, the start, the goal error, the delay and the steering backlash.
- First an even sweep, then a search in the direction where the clearance to the neighbouring car shrinks.
- Each failure found is reduced to the minimum set of conditions.
- The 10 worst scenarios are repeated on the stand. If a failure does not reproduce, the twin is corrected.

**Done when** there is a map of dangerous conditions confirmed on the stand, and a comparison of two Autoware configurations.

## Car geometry

| Quantity | Value | Where it comes from |
| --- | --- | --- |
| Overall size | 328 × 159 mm | a 4.26 × 2.07 m car at 1:13 |
| Wheelbase | 208 mm | 2.7 m at 1:13 |
| Track | 133 mm | MentorPi A1 |
| Wheels | Ø67 × 26 mm | MentorPi A1 |
| Overhangs | front 69, rear 51 mm | the rest of the 328 mm length |
| Maximum steering angle | 35° in the bicycle model, 42° inner and 30° outer wheel | minimum turning radius to length 0.91, as for a real car |

The wheels are larger than true scale (0.87 m instead of about 0.64 m at 1:13). Autoware does not see the wheel size; it gives more ground clearance and motor speed headroom. At 0.12 m/s a Ø67 mm wheel turns at 34 rpm, at 0.26 m/s at 74 rpm.

The MentorPi A1 is used as a reference: wheelbase 145 mm, track 133 mm, wheels Ø67 mm, steering limited to 29°, front wheels parallel, 310 gear motors with AB encoders, LD-1501MG servo, 2S 2200 mAh LiPo, 1.2 kg. Numbers from Hiwonder's `ackermann.py` and product page. With 29° its turning radius is 1.23 car lengths, so we do not take its steering angle.

## Numbers

Chosen option: overall size including wheels 328 × 159 mm, scale 1:13. If the scale changes, all numbers are recalculated.

Lengths and speeds are divided by the scale; time and angles do not change. This way, the distance the car covers during a delay is at the same scale as for a real car.

| Quantity | ISO 16787 rule | 1:13 car |
| --- | --- | --- |
| Bay width | car width + 1.2 m | 251 mm |
| Bay depth | car length | 328 mm |
| Forward speed | up to 10 km/h | up to 0.21 m/s |
| Reverse speed | 7–12 km/h | 0.15–0.26 m/s |

These standards have no diagonal bays. We build them from the perpendicular one: same width and depth, with the bay turned relative to the aisle. Along the aisle it takes up 260 mm at 75°, 290 mm at 60° and 355 mm at 45°. We write "based on ISO", not "compliant with ISO". The texts of the standards are not published in the repository.

`freespace_planner` settings:

| Parameter | Default | 1:13 car |
| --- | --- | --- |
| `vehicle_shape_margin_m` | 1.0 m | 0.077 m |
| `th_arrived_distance_m` | 1.0 m | 0.077 m |
| `th_course_out_distance_m` | 1.0 m | 0.077 m |
| `lateral_goal_range` | 0.5 m | 0.038 m |
| `longitudinal_goal_range` | 2.0 m | 0.154 m |
| `astar.near_goal_distance` | 4.0 m | 0.31 m |
| `astar.expansion_distance` | 0.5 m | 0.038 m |
| `angle_goal_range` | 6° | 6° |
| `waypoints_velocity` | 5.0 m/s | 0.12 m/s, within ISO limits |

The size and resolution of the occupancy map and the trajectory following settings are also recalculated for the scale.

## General rules

- Every run produces `junit.xml` and `metrics.jsonl`. Each metrics line holds: project, version, where the run took place (`sim`, `stand`, `floor`), where Autoware ran (`pi`, `pc`), scenario, metric, value, run number.
- Everything starts with one command and no hardware. This mode runs in GitHub Actions on every commit. On the stand it is `make hil`, on the floor `make floor`.
- Sizes are not typed into the code by hand; they come from the car config.
- A publication is ready when: the no-hardware mode runs on a clean machine, CI is green, an example of a real run is included (except for stage 1), the README describes how to run it, the results, the scale and the limitations, and a post is written.

## Hardware

**Available:** ESP32-S3, KORAD KA3005DS, Rigol DHO804, Brymen BM788BT, Bambu Lab A1 mini, Linux computer.

**To buy for stage 2:** Raspberry Pi 5 16 GB, cooling, memory card or SSD, power supply for the Pi.

**To buy for stage 5** (for the geometry in "Car geometry"). Requirements, not shop links; check each listing against them.

| Part | Qty | Requirement |
| --- | --- | --- |
| Gear motor 310 with AB encoder | 2 + 1 spare | 100–150 rpm at the output at 6–7.4 V, at least 1000 counts per output turn after ×4 decoding, length with encoder 50 mm or less, stall current within the TB6612FNG peak of 3.2 A |
| Wheels with rubber tyres | 4 + 1 | Ø65–67 mm, about 26 mm wide, 12 mm hex hub |
| 12 mm hex couplers | 2 | for the motor shaft (diameter from the motor listing) |
| Front wheel bearings | 4 + 2 | 684ZZ (4 × 9 × 4) on an M4 stub axle |
| Kingpin bearings | 4 + 2 | flanged F683ZZ (3 × 7 × 3) |
| Kingpins | 2 + 2 | 3 mm ground steel dowel pin, about 30 mm long, not a screw |
| Ball joints | 6 + 2 | M3, metal ball, no plastic cup |
| Tie rods | 2 + 1 | M3 turnbuckle about 40–50 mm, left and right thread |
| Steering servo | 1 | digital, metal gears, at least 5 kg·cm, deadband 3 µs or less, travel at least ±45° at the horn. Candidate: LD-1501MG, as on the MentorPi; it runs from 2S directly |
| Metal servo horn | 1 | matching the servo spline |
| AS5600 boards with diametric magnets | 2 + 1 | magnet 6 × 2.5 mm. The address 0x36 is fixed: the two sensors go on the two I2C buses of the ESP32-S3, or use AS5600L |
| TB6612FNG | 1 + 1 | |
| Step-down 5 V 5 A | 1 | for the Pi 5 |
| 2S LiPo 2200 mAh, charger | 1 | as on the MentorPi; XT60, fuse 5 A |
| Emergency stop | 1 | cuts motor power, not the logic |
| Fasteners | | M2.5 and M3 screws, M3 heat-set inserts, nyloc nuts, M3 shims 0.1–0.5 mm for bearing play |


**To buy for stages 7 and 8:** battery and charger, a wide-angle USB camera for the car, tape and boxes. Overhead camera and tablet: check whether the ones already available are suitable.

**Stand:** there is a model made for the MentorPi A1. It has the right width for the 1:13 car (159 mm) but must be made longer.

## Open questions

1. **Final position tolerances.** The open part of the ISO standards does not give them. In stage 1 we set our own values and mark them as such. The full texts of the standards cost CHF 159 each; buying them is optional.

## Ideas for later

Not part of the plan.

- A "hold to drive" button: release it and the car stops. Similar to parking supervised by a person outside the car in ISO 20900.
- The car returns to the start by itself between floor runs, using the overhead camera.
- Parallel bays and a garage according to ISO 20900.
- Ultrasonic sensors: Autoware finds the neighbouring cars by itself.
- Planner on the computer and trajectory following on the Pi: testing Wi-Fi delays and dropouts.
- The car as a moving target for testing surveillance cameras: identical passes with a human figure or a box.

## Links

- [Autoware: Docker images](https://docs.autoware.org/main/installation/autoware/docker-installation/)
- [Autoware: freespace_planner](https://autowarefoundation.github.io/autoware_universe/main/planning/autoware_freespace_planner)
- [Autoware: costmap_generator](https://autowarefoundation.github.io/autoware_universe/main/planning/autoware_costmap_generator/)
- [Autoware: vehicle interface](https://docs.autoware.org/main/design/autoware-architecture-v1/components/vehicle/)
- [Autoware: vehicle and simulator description](https://docs.autoware.org/main/tutorials/integrating-autoware/creating-vehicle-and-sensor-model/creating-vehicle-model/)
- [Discussion: freespace_planner on a model car](https://www.github.com/autowarefoundation/autoware/discussions/4434)
- [micro-ROS for ESP-IDF](https://components.espressif.com/components/micro-ros/micro_ros_espidf_component)
- [ISO 16787:2017, open part](https://cdn.standards.iteh.ai/samples/73768/c1497268d8e849aaaf8c211959655057/ISO-16787-2017.pdf)
- [ISO 20900:2023](https://www.iso.org/standard/82953.html)
- [MentorPi A1: dimensions](https://openelab.io/cs/products/hiwonder-mentorpi-a1-ros2-ackermann)
