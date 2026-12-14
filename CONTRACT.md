# Wooden Robot — Hardware Contract v2.2.1
**Owner: Claude (hardware). Software agents: read only.**

This is the source of truth for hardware. Everything described here is owned,
cut, printed or measured. Software is built on top of it.

If something here is wrong or blocks you, raise it in `REQUESTS.md` — do not
quietly design around it. See `AGENTS.md` for how the repo is divided.

### Changelog
- **v2.2.1** (13 Dec 2026) — no change for software. Height corrected to
  288 mm. §5 build status brought up to date from Jason's answers on 13 Dec.
  The CAD source and every current print and cut file are now in `hardware/`
  (see `hardware/README.md`).
- **v2.2** (9 Dec 2026) — brought in line with what Jason decided on 9 Dec.
  **Camera settled:** a small Arducam USB board camera inside the top hat; the
  Facecam is out. **Screen case rebuilt** in wood (same screen, nothing changes
  for software). **Cables run outside the neck**, not through it (the ±90° limit
  stays). **Base:** the pill-shaped slatted shell is the base now; the collar is
  retired. Light strip moved to its own USB charger. A USB hub joins the build.
  §1, §2 ports, §3 rows and "Where things live", Power, Motion, §4, §5 and §8
  are rewritten. A light in the head that follows the eyes is parked: do not
  build for it.
- **v2.1** (8 Dec 2026) — **the head turns.** Jason chose a motor on 7 Dec and it
  arrived on 8 Dec: one Feetech STS3215 bus servo inside the neck, on a
  Waveshare Bus Servo Adapter (A), fed from its own 5 V supply. Pan only, ±90°.
  New: §3 rows for the motor, its board and its supply; §3 Motion; §4 motor
  wiring; §6 item 8; §7 motor rules; §8 questions 6 to 8. Also new: a light
  strip in the base (not software controlled), and the base itself is being
  rebuilt (§5). **Not settled: the camera.** A second option, a small Arducam
  USB board camera inside the top hat, was drawn on 6 Dec and is not finished.
  The Facecam row stands until Jason settles it. Both are plain USB webcams:
  build against "a USB webcam", not against Facecam-only features.
- v2.0 (5 Dec 2026) — rewritten for the final layout Jason chose on 5 Dec.
  One computer now: the Lenovo Yoga Mini under the robot, on Windows 11.
  Dropped: the Pi Zero head and Pi 5 brain, the half-dome, the turntable and
  both servos, the reSpeaker mic array and speaker, the LED strip and the Pi
  camera. Added: the Elgato Facecam over USB, the PN532 reader over UART through
  a USB serial adapter, and the Yoga's own mics, speaker and sensors. The GPIO
  pin map is gone: nothing is wired to GPIO.
- v1.0 to v1.5 (3–4 Dec 2026) — the Pi-based half-dome design. Kept in git
  history.

---

## 1. What the robot is

A wooden smart-home countertop robot, about 11.3 in (288 mm) tall with its hat.
From the bottom up:

- **The Yoga Mini** — a 130 mm aluminium puck, 48.6 mm tall. The robot's only
  computer. It stands on the counter; the base stands round it and lifts off.
- **The base** — a low pill-shaped shell round the Yoga, 146 × 194 mm: upright
  basswood slats on a black printed frame, a two-layer wood top, and a warm
  glow between the slats. The cartridge stands in a slot in the top, in front.
- **The neck** — a black printed column that comes up through the wood top
  behind the cartridge. A motor inside it turns its upper part.
- **The head** — the 7" touchscreen in an all-wood case (eight basswood
  layers), on a bracket that slides onto the neck, leaning back 15°.
- **The hat cam** — a small USB board camera standing inside a black top hat on
  the head's top edge. The lens looks out of the hat's crown.

**One thing moves: the head turns.** The motor pans the screen and camera
together, ±90° from facing front (§3 Motion). Nothing tilts or nods.

The interaction gimmick: **wooden cartridges**. A 40 × 65 × 12.7 mm basswood
cartridge (five 2.54 mm layers) with an NFC sticker inside stands in the slot
in the base's wood top and snaps in on magnets, with about 35 mm showing. Each cartridge puts the robot into a different mode. Jason hand-paints the
labels. This is the part he cares most about.

The design standard is "like Apple or Meta would design it." That applies to the
software too: the face and the interactions should feel considered, not like a
hobby project.

---

## 2. LOCKED — the computer

| | |
|---|---|
| Model | Lenovo Yoga Mini i Gen 11, 01IPH11 (91E60001UT) |
| OS | Windows 11. Smart App Control stays on. |
| Ports used | HDMI (screen); USB-A (the screen's touch and power cable, direct); USB-C (a small USB hub carrying the camera, the NFC serial adapter and the motor board). Which physical port each lands on can change: find devices by what they are, never by port. |
| Built in | 2 microphones, one 2 W speaker, Wi-Fi Sensing presence detection, an accelerometer (senses taps on the case), an LED strip in the vent ring underneath, a fingerprint reader in the power button |
| Not built in | camera, ambient light sensor, touch panel on top |

- Everything runs on the Yoga: face, voice (GPT-Live), camera, NFC, cartridges.
- The Raspberry Pi 5 and the Pi Zero 2 WH are **not** part of this robot. They
  are kept for future auxiliary bots.
- Whether an app can read the presence sensing and the taps, or drive the
  underside light, is unverified (§8).

---

## 3. LOCKED — hardware attached to the Yoga

Everything below is owned or being bought. Do not assume other hardware exists.

| Part | How it connects | Notes |
|---|---|---|
| Hosyond 7" IPS touchscreen, 1024 × 600 | HDMI cable to the Yoga's HDMI port; micro-USB to a Yoga USB port for touch and power | GT911 capacitive touch. Picture upright, no software rotation (keep rotation as one setting anyway). Backlight is a hardware switch: no software dimming. |
| **Camera:** Arducam USB board camera (small bare board), in the top hat | its USB cable to the hub | A plain UVC webcam. Jason chose it on 9 Dec; the Elgato Facecam is no longer part of the robot. Select the camera by capability, not by name, and do not rely on features only one model has. The hat can be turned to cover the lens: a black picture is a normal state, not a fault. |
| The Yoga's two microphones and speaker | built in | GPT-Live uses them today. If they struggle across the kitchen, an external microphone on the Yoga's 3.5 mm jack is the fallback. Jason decides after his mic test. |
| PN532 NFC reader, V3 red board | UART (HSU) mode: both mode switches OFF. Four wires to a USB-to-TTL serial adapter (CP2102), plugged into the hub. | Shows up as a Windows COM port, 115200 baud. Wiring: SDA is the board's TX → adapter RX; SCL is the board's RX → adapter TX; VCC → 5V; GND → GND. Stands upright against the front of the cartridge cup, inside the base, antenna toward the cartridge: it reads sideways through the cup's 1.5 mm wall. The Yoga's aluminium body is about 20 mm behind it. Not yet read-tested in place (§8). |
| NFC stickers | inside each cartridge | Jason has them: round, about 25 mm. The reader came with a card or fob for testing. |
| **Neck motor:** Feetech STS3215, the 7.4 V version (label "7.4V 1:345") | its 3-wire cable to either servo socket on the board below | Serial bus servo with a 12-bit magnetic encoder: 4096 steps per turn, about 0.088° per step, and it reports position, load, voltage and temperature. Factory settings: ID 1, 1 000 000 baud. Half-duplex TTL bus; the board handles the direction switching. |
| **Motor board:** Waveshare Bus Servo Adapter (A) | USB-C to the hub, data only | Shows up as a Windows COM port. Leave its yellow jumpers where they came: position B, "USB ↔ SERVO". The board is 42 × 33 mm. |
| **Motor supply:** GeeekPi 5 V 4 A USB-C supply with a switch | a USB-C-to-barrel cable into the board's round DC jack (5.5 × 2.1 mm) | The board passes this straight to the motor. **5 V only.** The board's printed "DC 9-12.6V" suits 12 V servos; Waveshare's own page says 5 to 8.4 V works too. This motor is the 7.4 V version and 12 V can destroy it. At 5 V it is slower and weaker than its 7.4 V rating, which is fine for a 0.5 kg head on a vertical axis. |
| **Light strip:** warm white COB strip, 5 V USB, about 1 m, with an inline button dimmer | its own USB phone charger, not the Yoga and not the hub | In the base, around the Yoga, for the glow between the slats. **Not software controlled:** it is on whenever it has power, at the brightness Jason sets by hand. |

### Where things live (9 Dec)
- **Yoga:** on the counter, on its own foot. Its vents and light are underneath
  and stay clear. Nothing is fixed to it.
- **Base:** stands round the Yoga. Cartridge cup in front, under the slot in the
  wood top; the NFC reader on the cup's front; the light strip on the counter
  round the Yoga's foot.
- **Neck:** fixed lower part through the wood top, clamped by a screw ring. The
  motor sits in it, with its own cable dropping down the back into the base.
  The upper part turns on the motor's output disc.
- **Head and hat cam:** on the turning part.
- **Cables (version 1): outside.** The screen's HDMI and USB and the camera's
  USB run down behind the neck in the open, with slack for the turn, to the
  back of the Yoga. Nothing runs through the neck.
- **Motor board, hub, NFC serial adapter:** behind the base for now. Where they
  end up is not settled and does not matter to software.

### Power (LOCKED)
Three wall plugs. The Yoga's own USB-C power adapter runs the Yoga, and the
screen, camera and NFC reader run on USB power from the Yoga. The motor has its
own 5 V 4 A supply (table above), so a stalled motor can never brown out the
computer. The light strip has its own USB charger. No battery, no 12 V rail, no regulator boards.

### Motion (pan only)
**Pan only is Jason's pick (7 Dec) and is locked.** The numbers below are
hardware limits from the neck design. They may tighten once the neck is printed;
they will not widen without a new contract version.

- **One axis.** The head turns about a vertical axis through the neck. No tilt.
- **Range: ±90° from facing front.** Printed end stops sit at about ±95°. Software must stop at ±90° and must never rely on the stops.
- **Never continuous rotation.** The screen, camera and touch cables hang beside
  the neck and wind round it as the head turns; there is no slip ring. Never put the servo in wheel or multi-turn
  mode, and never send a target outside the range.
- **Centre.** The head is fitted facing front with the motor at the middle of
  its travel (position 2048 of 0 to 4095). 90° is 1024 steps. Which direction
  counts up is unknown until the head is on (§8).
- **Gentle by default.** The joint has a gap fingers can reach, and a cable can
  snag. Limit torque and speed in the servo itself, ramp every move, and on a
  stall or overload stop and release rather than push harder.
- **Rest with the torque off.** The gearbox is 1:345, so the head stays where it
  is without power to the motor, and a person can still turn it gently by hand.
  That must stay possible: never hold the head against someone. A cable can
  also drag the head a little after a move: tolerate a small error, do not hunt. The encoder is
  on the output, so the position is still known afterwards. Read it before
  every move, and expect to find the head anywhere between the printed stops.

---

## 4. Wiring

The only wiring Jason solders is the reader's four wires (table in §3). Nothing
uses GPIO.

**Motor, no soldering:**
1. Motor's 3-wire cable into either white socket on the board (marked D V G).
2. Board's USB-C to a Yoga USB port. This carries data only.
3. The 5 V supply into the board's round jack, switched on last.

With only the USB-C cable in, the board answers but the motor has no power and
will not reply. That is the first thing to check when the motor seems dead.

---

## 5. Physical build status (13 Dec 2026)

- **Assembled:** base, neck, all-wood head and hat cam stand together on the
  Yoga. The screen has been lit in the head.
- **Neck and motor:** the motor neck is printed and the motor is inside it. The
  motor has never been powered or tested, so it went in without being centred:
  where "facing front" sits in motor steps is not known. The first powered step
  is §8 question 7 (set "facing front" with the head held straight). Read the
  position before any move. Never count a bench test as passed until one runs.
- **Head:** the all-wood case is built. When lit, its window hides the screen's
  black band.
- **Base:** built. The cartridge cup is in, pushed up from below as designed.
- **NFC reader:** seated in its printed holder on the cup's front. Its four
  wires to the USB serial adapter are not connected yet.
- **Bought since 9 Dec:** the USB-C-to-barrel cable for the motor's supply, a
  USB hub, and jumper wires for the reader.
- **Motor board, hub, reader adapter:** behind the base for now. A home inside
  the base is still being decided; it does not matter to software.
- **Cartridges:** the version with the NFC sticker pocket and magnet slots is in
  `hardware/files/cart/`.
- **Files:** every current print and cut file is in `hardware/files/`; the CAD
  that makes them is in `hardware/cad/`.

---

## 6. What you own

Everything above the hardware line, all on the Yoga:

1. **The face** — renderer, moods, touch.
2. **Voice** — GPT-Live through the Yoga's mics and speaker.
3. **Camera** — capture from the USB camera, and whatever the camera is for (face
   recognition was the original intent).
4. **NFC and the cartridge system** — reading the reader's COM port; each tag
   maps to a mode, and Jason adds cartridges without editing code. He
   hand-paints labels and expects to add cartridges over time.
5. **The Yoga's sensors and light**, if Windows lets an app use them (§8).
6. **Startup, install and recovery** on Windows. Jason may be doing this himself,
   possibly at 11 pm.
7. **Offline behaviour.** Degrade gracefully when the internet is down; never
   hang.
8. **The neck motor** — finding its COM port, the bus protocol, the limits and
   ramps, a way for Jason to set "this is facing front", and what the head does
   with it: looking at whoever is talking, glancing, idling. It should feel
   alive and calm, never twitchy.

### Decisions that are yours, not mine
Language, framework, speech engines, models, local versus cloud, how modes are
stored. Locked choices live in `DECISIONS.md`.

---

## 7. What you must not do

- **Do not change hardware.** Not the parts, the ports, the power or the layout.
  If software needs a change, raise a request.
- **Do not assume parts exist** that are not in §3: one servo only, no second
  screen, no extra microphones, no Pi in this
  robot. The light strip is not yours to control.
- **Motor rules (§3 Motion):** pan only; never outside ±90°; never wheel or
  multi-turn mode; torque and speed limited in the servo; stop and release on a
  stall. Do not write the servo's ID or baud rate, and do not write its EEPROM
  on every start: write limits once, read them back, and leave them.
- **Never tell Jason to power the motor from anything but its 5 V supply.**
- **Do not let the face stutter** to buy a feature.
- **Security (Jason's rules):** keep Smart App Control and command approvals on.
  Admin steps are Jason's to run or approve. The robot app stays on 127.0.0.1
  until a login or pairing step exists, and pairing comes before real camera or
  mic use. No passwords, keys or secrets in this public repo or in chat. No
  remote access from outside the home network. Never merge your own pull
  request.
- **Do not give Jason a 400-line file with no explanation.** Small steps, show
  the diff, say why.

---

## 8. Open questions

1. Can an app read the Yoga's Wi-Fi presence sensing and its tap sensor, and set
   the underside light (Windows Dynamic Lighting)? Does tapping the touchscreen
   toggle the light by accident? (Codex is checking.)
2. NFC reads in the new position: reader upright against the cartridge cup,
   Yoga's aluminium about 20 mm behind it. Test with a cartridge in the cup,
   sticker facing the reader and then facing away. If reads are weak, a thin
   ferrite sheet goes behind the reader.
3. Do the Yoga's mics hear well enough across the kitchen? (Jason's mic test.)
4. How are cartridge modes defined so Jason can add one without code?
5. What exactly does the robot do with the camera?
6. Which way does the motor count: does a rising position turn the head to its
   left or its right? Decide once the head is on, then fix it in one setting.
7. How the motor's centre is set at assembly. Feetech servos can store "here is
   the middle"; find the documented way for the STS3215 and wrap it in one
   command Jason can run with the head held facing front.
8. How quiet is it? If slow moves whine, find the speed and ramp that sound best
   on this robot, on the counter, before any behaviour is built on it.

---

## 9. How to report back

There is no direct link between the hardware agent and the software agent. This
repo is the entire interface, and Jason merges everything.

- **Need a hardware change?** Append a request to the top of `REQUESTS.md` in
  the format given in `AGENTS.md`, and open a pull request with just that
  change. Claude answers in the same file and bumps this contract's version.
- **Made a decision?** Add it to `DECISIONS.md` under Candidates. It only moves
  to Locked when Jason says so.
- **Found something in this contract that is wrong?** That is a request too.
  File it; don't work around it silently.

When this contract's version number changes, read it again and say what changed.
Do not assume it is the same document.

## 10. Working style Jason has asked for

These are his stated preferences. They apply to you too.

- Explain technical terms simply. He is not a developer by trade.
- Break complex tasks into small, manageable steps.
- Show examples when explaining concepts.
- **Ask before making major architectural decisions.** Give him the choice.
- Step-by-step instructions over large code dumps.
- Show what changed and why.
- If you are unsure between two approaches, ask him to choose — don't just pick.
- He likes short multiple-choice question rounds: 3-4 questions, a one-line
  intro, and mark which one you recommend.
- Keep a running ledger: **Locked / Candidates / Open Questions.** Never quietly
  promote your own suggestion to "locked."
- When he says "let's begin," he expects a working thing, not a plan.
- Always be clear about what step he is on and what you are waiting on from him.

---

*End of contract v2.1. Hardware questions go to Claude via Jason.*
