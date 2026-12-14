# For Codex: bring up the neck motor

*From Claude (hardware). Written 8 Dec 2026, corrected 9 Dec. Jason: paste this whole note into Codex on the Yoga. This is the note the resync asked for. Do Steps 1 and 2 only, then stop and report; Step 3 needs a separate go from Jason.*

## What changed

The robot's head now turns. Jason chose a motor on 7 Dec and it arrived on 8 Dec.
The hardware contract now covers it (v2.2, pushed to pull request #14, branch
`claude/hardware-final-layout-dec5`, not merged yet). Until it is merged, **this note is the
contract for the motor**. If this note and `CONTRACT.md` disagree about the
motor, stop and ask Jason.

## The hardware, as it sits on Jason's desk today

- **Motor:** Feetech STS3215, the 7.4 V version (label "7.4V 1:345"). A serial
  bus servo with a 12-bit magnetic encoder: 4096 steps per turn. Factory
  settings: ID 1, 1 000 000 baud. It may be bare on the desk, or sitting in a small printed test stand with a
  light plastic pointer on its shaft. Either is fine for this test. Ask Jason
  which, and tell him to keep fingers clear of the pointer.
- **Board:** Waveshare Bus Servo Adapter (A). USB-C to the Yoga, data only. It
  should show up as a Windows COM port by itself. If it does not, look in Device
  Manager, tell Jason what it says, and stop: do not download or install a
  driver yourself. Its yellow jumpers are on position B, "USB ↔ SERVO", and stay
  there.
- **Power:** the motor has its own 5 V 4 A supply, plugged into the board's round
  jack. USB alone does not power the motor. The cable that joins that supply to the round jack has not arrived. Until it
  does, Jason may use a 5 V 1 A adapter with the right round plug instead. On
  that adapter: torque limit about 30%, slow speed, small moves only; if the
  board resets or the motor stutters, stop and report. With no power at all,
  do the port check, say so, and stop.

## Rules that never bend

1. **Pan only, ±90°.** Centre is position 2048. 90° is 1024 steps. Never send a
   target outside that, and never use wheel, multi-turn or continuous mode. The
   screen and camera cables hang beside the neck and wind round it; there is no
   slip ring.
2. **Gentle.** Set the torque limit and speed limit in the servo itself, ramp
   every move, and on a stall or overload stop and release. Fingers can reach
   the joint.
3. **Rest with the torque off.** The gearbox holds the head on its own, and a
   person must be able to turn the head by hand without fighting the motor. So
   read the position before every move and never assume it. If someone pushes
   against a move, let go.
4. **Leave the servo's identity alone.** Never write its ID or baud rate. Write
   limits to its permanent memory once, read them back, then leave them. No
   permanent-memory writes on every start.
5. **5 V supply only.** The board has "DC 9-12.6V" printed on it. That suits the
   12 V servos; Waveshare's own page says 5 to 8.4 V works too. This motor is the
   7.4 V version and 12 V can destroy it. Never suggest another power source, and never anything above 6 V.
6. **Jason's standing rules:** Smart App Control stays on, command approvals stay
   on, admin steps are his to run, the app stays on 127.0.0.1, no secrets in the
   repo or in chat, never merge your own pull request.
7. **No vendor tools that need admin rights or are unsigned.** Drive the motor
   from our own code.

## Step 1: research first, and keep it short

Compare these and say in five lines which you recommend and whether it beats
writing our own:

- Feetech's official SDK (`feetech-servo-sdk`, Python)
- the `st3215` Python package
- the Feetech bus code inside LeRobot
- writing the small packet protocol ourselves in TypeScript on `serialport`,
  since the core is Node and TypeScript

Find Feetech's memory table for the STS3215 and cite it for every register you
touch. If the choice is a real fork, give Jason three or four options and mark
the one you recommend.

## Step 2: a bench test Jason can run tonight

One command, plain output:

1. Find the board's COM port. Do not hard-code it.
2. Ping ID 1. Print its position, voltage (about 5 V is right), temperature, and
   the limits it has stored.
3. If it does not answer, say in plain words which usual cause fits: no 5 V
   power, the jumpers, or the cable.
4. Only after Jason types yes: torque on with a low torque limit, turn slowly 30°
   each way from where it is now, come back, torque off. Stay inside 0 to 4095:
   if it starts near either end, go one way only.
5. Tell him what he should have seen.

## Step 3: the real driver

Put it behind the `ServoDriver` that already exists in
`software/robot/core/drivers.ts`. Today that is a simulator, written when the
plan had two servos. The real robot has one: pan. Tilt does not exist on the
robot; keep it simulator-only or remove it, and tell Jason which you did.

- limits and ramps, then `lookAt(degrees, speed)`, `centre()`, `relax()`, `status()`
- a "set centre" command: the documented Feetech way to store "here is the
  middle", wrapped so Jason can run it once with the head held facing front
- one setting for direction, because nobody knows yet which way counts up
- a fake bus so tests run with no hardware. Test at least: a target beyond ±90°
  never reaches the motor; a stall releases; the port disappearing leaves the app running and
  says what happened
- the simulator keeps working with no motor attached

## Step 4: no behaviours yet

Looking at whoever is talking, glancing and idling come after Jason has seen and
heard it move on the real neck. Noise matters on a kitchen counter.

## Report back

The usual way: a pull request, what changed and why, what Jason does next, and
what you are waiting on. Hardware questions go at the top of `REQUESTS.md`.
