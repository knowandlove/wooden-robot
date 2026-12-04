# Wooden Robot — Hardware Contract v1.5
**Owner: Claude (hardware). Software agents: read only.**

This is the source of truth for hardware. Everything described here is already
designed, ordered, cut in wood, or glued. Software is built on top of it.

If something here is wrong or blocks you, raise it in `REQUESTS.md` — do not
quietly design around it. See `AGENTS.md` for how the repo is divided.

### Changelog
- **v1.5** (4 Dec 2026) — Jason's Lenovo mini PC is available to dedicate to the
  robot as a helper or a stronger brain (§2). Not assigned yet; the Pi 5 stays
  the brain until Jason decides otherwise.
- **v1.4** (4 Dec 2026) — base signed off. Records where each board lives and
  what runs through the turning joint (§3). No battery: always plugged in.
- **v1.3** (4 Dec 2026) — a Pi Zero 2 WH is in hand. The face test on the real
  Zero replaces the Pi 5 stand-in as the deciding measurement (§2).
- **v1.2** (3 Dec 2026) — screen orientation corrected: as assembled, the
  picture is upright with no software rotation. Added the dev machine in §2.
- **v1.1** (3 Dec 2026) — moved into the shared repo. Reporting now happens
  through `REQUESTS.md` and pull requests rather than copy-paste.
- **v1.0** (3 Dec 2026) — first version.

---

## 1. What the robot is

A wooden smart-home desk robot, roughly 8 inches deep. A 7-inch screen in a thick
basswood frame is the face. Behind it, a 200 mm louvred wooden half-dome made of
18 stacked laser-cut rings. The whole head sits on a black cylindrical turntable
base that can pan and tilt.

The interaction gimmick: **wooden cartridges**. A 40 × 65 × 15 mm basswood
cartridge with an NFC sticker inside slides into a slot in the front of the base
and snaps in on magnets, with 22 mm left sticking out. Each cartridge puts the
robot into a different mode. Jason hand-paints the labels. This is the part of
the project he cares most about — "form factor and novelty while interacting with
it are most important." Speaker quality is explicitly low priority.

The design standard is "like Apple or Meta would design it." That applies to the
software too: the face and the interactions should feel considered, not like a
hobby project.

---

## 2. LOCKED — the two computers

There are two computers and they are **not** interchangeable.

| | **head** | **brain** |
|---|---|---|
| Board | Raspberry Pi Zero 2 WH | Raspberry Pi 5 (4 GB) |
| Where | inside the robot's head | anywhere in the house with power + Wi-Fi |
| CPU/RAM | 4 × A53 @ 1 GHz, **512 MB** | 4 × A76 @ 2.4 GHz, 4 GB |
| Owns | screen, camera, mic array, speaker, servos, LEDs, NFC | wake word, speech-to-text, the language model call, text-to-speech, face recognition, smart home |
| Talks to | the brain, over the home network | the head, over the home network |

**Why:** nothing bulky has to live in the wooden head, and the head stays cool.
The cost is a network hop between the two, and a very small computer driving a
1024 × 600 screen.

### Dev machine (as of 3 Dec 2026)
The Pi 5 is freshly imaged with Raspberry Pi OS 64-bit (desktop), hostname
`robot`, SSH and Raspberry Pi Connect on, 4 GB RAM, 230 GB card. The 7" screen
is connected to it in its wooden frame. The boot service is installed: the app
and the full-screen face start on power-up.

A **Pi Zero 2 WH** (header fitted) is also in hand, not set up yet. It needs its
own microSD card, and it reaches the screen through the flat HDMI ribbon (on
order), whose kit includes the Zero's mini-HDMI plug. Until that arrives, the
Pi 5 stands in for the head. **Once the Zero can drive the screen, the face test
on the real Zero is the deciding measurement; the Pi 5 cgroup run is only an
early indicator.**

### Also available: a dedicated mini PC (not assigned yet)
Jason can dedicate a Lenovo Yoga Mini (Intel Core Ultra 5 325, 8 cores, 16 GB
RAM, NPU rated 47 TOPS, 2.5 GbE and Wi-Fi 7, 130 × 130 × 49 mm) to the robot.
It ships with Windows 11 Home. It cannot replace the Zero: the screen, camera,
mic and motors are wired to the computer inside the head. It could take over or
help the brain (local speech, faces, offline behaviour) if that earns its place.
Propose it in `DECISIONS.md` with the reason; Jason decides.

### The 512 MB problem — read this before you design anything

The head has 512 MB of RAM and a 1 GHz A53. Running Chromium in kiosk mode to
display the face is the obvious approach and may well be too heavy. **Treat
"how does the face get drawn on the head" as the first thing you solve, and
prove it with a measurement, not an opinion.** Options, roughly in order of how
much we'd like them:

1. Chromium kiosk rendering the existing `face.html`. Easiest, reuses what
   exists, probably the heaviest. Measure RAM and frame rate before committing.
2. A small native app drawing the same face directly to the framebuffer or via
   SDL2 — Python or C. Much lighter, more work, loses the web tooling.
3. Something else you propose.

Whatever you pick, the face must stay smooth. A stuttering face reads as broken
in a way a slow answer does not.

---

## 3. LOCKED — hardware attached to the head

Everything below is ordered or owned. Do not assume other hardware exists.

| Part | How it connects | Notes |
|---|---|---|
| Hosyond 7" IPS touchscreen, 1024 × 600 | mini-HDMI (flat 20-pin FPC ribbon) + micro-USB for touch and power | GT911 capacitive touch. As assembled on 3 Dec the picture is **upright with no software rotation**. Keep rotation as one config setting anyway, in case the board is ever refitted the other way. Backlight is a hardware switch — no software dimming. |
| Unistorm Pi Zero camera, 5 MP, 72° | CSI ribbon, ~2 in long | Mounted in the gap between two dome rings. The short cable means the Zero sits directly behind it. |
| reSpeaker Flex XVF3800 Circular-4 | USB-C to the Zero, via the USB hub HAT | Two boards joined by a 20 cm ribbon: a 73 mm circular 4-mic array in the top of the dome, core board lower down. Echo cancellation, beamforming and **direction of arrival** all run on the board. Has a built-in 5 W speaker amp and a hardware mute button with LED. |
| Mono enclosed speaker, 4 Ω 5 W | 2-pin JST into the reSpeaker core board | Not separately amplified. Do not plan for one. |
| 2 × Waveshare ST3215 serial bus servo, 12 V, 30 kg·cm | daisy-chained to a Waveshare Bus Servo Adapter (A), which takes a UART from the Zero | One pans the head, one tilts it. Serial bus protocol, addressable, with position feedback. |
| PN532 NFC reader, V3 red board | I2C (proposed, see §4) | **Lives in the base, under the cartridge slot** — not in the head. Its wires cross the rotating joint. |
| SK6812 RGBW LED strip, warm white, ~30 LEDs | one data line through a 74AHCT125 level shifter | Glows through the louvres between the dome rings. |
| Waveshare USB HUB HAT (B) | presses onto the USB pads under the Zero | Adds USB ports for the touchscreen and the mic array. |

### Where things live (LOCKED, 4 Dec)
- **Base (does not turn):** the PN532 reader in a tunnel right under the cartridge
  slot; the Pololu 5V board and the bus servo adapter on the floor at the back; the
  12V socket in the back wall; the pan servo straight under the centre, turning the
  head directly with no gears.
- **Turning joint:** one cable bundle coils around the centre post, so the head can
  turn ±90° without strain. It carries 5V and ground up to the head, the UART pair
  between the Zero and the servo adapter, the I2C pair between the Zero and the
  reader, and the servo bus (12V, ground, data) up to the tilt servo. That is about
  nine wires, and the I2C run is roughly 30 cm long.
- **Head:** everything else in §3.

### Power (LOCKED)
One 12 V 5 A barrel jack into the back of the base (no battery; the robot is always plugged in) → a Pololu D36V50F5 regulator makes
5 V at 5.5 A for the Zero, screen, mic and LEDs. The servos run on the 12 V rail
directly through the bus adapter. **Total 5 V budget is about 5.5 A and the LED
strip can eat a lot of it** — 30 RGBW LEDs at full white is roughly 1.8 A.
Keep a software brightness cap and say what you set it to.

### Rotation limit (LOCKED)
The head pans about **±90°**, not continuously. There is no slip ring. Cables
cross the joint in a service loop. **Never command a continuous rotation**, and
make the pan limit a constant in one place so we can tighten it after assembly.

---

## 4. PROPOSED — pin map on the head

This is my proposal, not yet soldered. Push back now if it is wrong, because
Jason builds the wiring harness from it and changing it later means re-making
cables.

| Pi Zero pin | GPIO | Goes to |
|---|---|---|
| 3 | GPIO2 / I2C SDA | PN532 SDA (long run down to the base) |
| 5 | GPIO3 / I2C SCL | PN532 SCL |
| 8 | GPIO14 / UART TX | Bus Servo Adapter RX |
| 10 | GPIO15 / UART RX | Bus Servo Adapter TX |
| 12 | GPIO18 / PWM0 | 74AHCT125 input → SK6812 data |
| 1, 17 | 3.3 V | PN532 power, level shifter reference |
| 2, 4 | 5 V | LED strip (from the regulator, not the Zero) |
| 6, 9, 14, 20, 25, 30, 34, 39 | GND | common ground everywhere |

Things to check and report on:
- `rpi_ws281x` on GPIO18 uses the PWM peripheral. Confirm it does not fight
  anything else we need. Analog audio is unused, so that conflict does not apply.
- The PN532 V3 board selects I2C / SPI / UART with DIP switches. I2C is proposed
  for wire count. If I2C over roughly 300 mm through a moving joint worries you,
  say so — UART (HSU) is the robust alternative but needs the Zero's second UART.
- Does the USB HUB HAT (B) physically block the 40-pin header? **Unverified.**
  Flag it; Jason can photograph it when it arrives.

---

## 5. What already exists

`face.html` — a self-contained 1024 × 600 animated face, no dependencies, written
by Claude. Four moods (neutral, sun, moon, note). The eyes follow pointer and
touch, it blinks, hops, shows surprise, tapping cycles the mood, and it
auto-looks around after 3 seconds idle. It is a starting point and a reference
for the visual language, **not** a finished product. You own it now. If you
replace it with a native renderer, keep the feel.

Nothing else in software exists yet. There is no install script, no service, no
protocol, no wake word, nothing on the Pi 5.

---

## 6. What you own

Everything above the hardware line:

1. **Head software** — OS setup, display rotation, the face renderer, servo
   control, LED control, NFC reading, camera capture, audio in/out, and the
   service that runs it all on boot.
2. **Brain software** — wake word, speech-to-text, the language model call,
   text-to-speech, face recognition, smart home control.
3. **The protocol between them.** Your design. It has to survive the brain being
   rebooted, the Wi-Fi dropping, and the head starting first.
4. **The cartridge system.** Each NFC tag maps to a mode. Design how modes are
   defined, stored and added, so Jason can make a new cartridge without editing
   code. He will hand-paint labels and expects to add cartridges over time.
5. **Install and recovery.** One command to set up a fresh SD card. Jason will be
   doing this himself, possibly more than once, possibly at 11 pm.
6. **Offline behaviour.** What the robot does when the internet is down. It should
   degrade gracefully, not hang.

### Decisions that are yours, not mine
Language, framework, which speech engines, which language model, local versus
cloud, how the protocol works, how modes are stored. I have opinions but no
authority here. Earlier research (now partly stale) leaned toward: openWakeWord,
Moonshine for speech-to-text, Piper for text-to-speech, Claude Haiku for
conversation, OpenCV YuNet + SFace for faces, Home Assistant for the house. Treat
that as a starting list to challenge, not a decision.

---

## 7. What you must not do

- **Do not change hardware.** Not the parts, not the pins, not the power, not the
  physical layout. If software needs a change, raise a Hardware Request.
- **Do not assume parts exist** that are not in §3. There is no accelerator, no
  second screen, no microphone other than the reSpeaker, no amplifier.
- **Do not design for continuous head rotation.** ±90°.
- **Do not plan anything that needs the head to be opened often.** The dome is
  18 glued rings on threaded rod. Getting inside is a real job. Everything must
  be updatable over the network.
- **Do not let the face stutter** to buy a feature.
- **Do not give Jason a 400-line file with no explanation.** Small steps, show
  the diff, say why.

---

## 8. Open questions — answer these early

1. Can the Zero 2 W drive the face at 1024 × 600 smoothly? With what renderer?
   **This is the highest risk in the project.** Measure it.
2. How does the head talk to the brain, and what happens when it can't?
3. Does speech-to-text run on the brain, or go to the cloud? What is the real
   delay from end of speech to first spoken word?
4. Do we use Home Assistant? Jason is on Google Home today and is open to
   switching, but that is a household decision, not a technical one. Raise it as
   a question for him, with the cost.
5. How are cartridge modes defined so he can add one without code?
6. What does the robot do with the camera? Face recognition was the original
   intent. Confirm it earns its place.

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

*End of contract v1.0. Hardware questions go to Claude via Jason.*
