# parking-validation

A test system that checks how Autoware parks a car in a diagonal bay, in the stock simulator and
on a stand with a real vehicle controller.
Portfolio project: the value is in the tests, not in the parking algorithm.

## Read first

`docs/spec.md` holds all decisions, the plan, the numbers and the current step.
Read "Current step" and the section of that stage before starting work.

- Decisions and the plan live only in `docs/spec.md`. Do not create other planning documents.
- When a decision changes, update `docs/spec.md` in the same commit as the code.
- Work only on the current stage. Stages run one after another.
- Do not settle "Open questions" yourself. Ask.

## Rules

- Autoware is the system under test. Change its parameters, never its code.
- The same scenarios run in the simulator (`sim`), in the twin (`twin`) and on the stand (`hil`).
  Only the bottom layer changes. No `if hil` in scenarios or in the judge.
- The judge works only from the trace and the scenario. It does not import Autoware or ROS 2.
- The judge gets the true position from the simulator or the vehicle model, never the position the
  controller reports about itself. On the stand, never feed the true position to Autoware.
- The controller logic and the vehicle model are plain C libraries with no ESP-IDF calls. The
  boards and the twin use the same code.
- Sizes and speeds come from the vehicle config. Never type them into the code.
- Units in code: metres, seconds, radians. Put the unit in the name where it can be
  confused: `width_mm`, `angle_deg`.
- Every run writes `junit.xml` and `metrics.jsonl`. The fields are listed in "General rules"
  of the spec.
- Everything must run with one command and no hardware. CI uses this mode on every commit.
- On loss of connection the vehicle stops. The stop is done by the firmware, not by the computer.

## Text

- Code, comments and documents are in English.
- Write "based on ISO", never "compliant with ISO". Do not copy text or tables from the standards.

## Commands

- `make test`: lint and all tests, no hardware. CI runs the same target.
- `make clean`: remove the virtual environment and run outputs.

Add new commands here as they appear.
Reserved name: `make hil` for the stand.
