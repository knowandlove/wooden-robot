# Wooden Robot — Hardware Contract v2.0
**Owner: Claude (hardware). Software agents: read only.**

This is the source of truth for hardware. Everything described here is owned,
cut, printed or measured. Software is built on top of it.

If something here is wrong or blocks you, raise it in `REQUESTS.md` — do not
quietly design around it. See `AGENTS.md` for how the repo is divided.

### Changelog
- **v2.0** (5 Dec 2026) — rewritten for the final layout Jason chose on 5 Dec.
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

A wooden smart-home countertop robot, about 13 in (329 mm) tall with its hat.
From the bottom up:

- **The Yoga Mini** — a 130 mm aluminium puck, 48.6 mm tall. The robot's only
  computer.
- **The collar** — 11 stacked laser-cut basswood rings (28 mm), held on the
  Yoga's top with click-together Command strips. It holds the cartridge slot and
  the NFC reader.
- **The neck** — a 62 mm black printed column standing in the collar's top ring,
  behind the screen.
- **The screen case** — the 7" touchscreen in its thick basswood frame, hung on
  the neck and leaning back 15°.
- **The camera pod** — a black printed pod on the screen's top edge holding
  Jason's Elgato Facecam, only the lens showing, centred. It wears a little black
  top hat held on by a magnet.

Nothing moves. There are no motors. A turning neck may come later; that would be
a new contract version first.

The interaction gimmick: **wooden cartridges**. A 40 × 65 × 12.7 mm basswood
cartridge (five 2.54 mm layers) with an NFC sticker inside slides into the slot
in the front of the collar and snaps in on magnets, with 22 mm left sticking
out. Each cartridge puts the robot into a different mode. Jason hand-paints the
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
| Ports used | HDMI (screen), USB (screen touch), a USB 3 port, either USB-C 10 Gbps or Thunderbolt (Facecam), USB (NFC serial adapter) |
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
| Hosyond 7" IPS touchscreen, 1024 × 600 | flat HDMI cord to the Yoga's HDMI port; micro-USB to a Yoga USB port for touch and power | GT911 capacitive touch. Picture upright, no software rotation (keep rotation as one setting anyway). Backlight is a hardware switch: no software dimming. |
| Elgato Facecam (original, 10WAA9901) | USB-C cable straight into a USB 3 port. No hub and no extension (Elgato's rule). | Standard UVC webcam: 1080p60 uncompressed, fixed focus 30–120 cm, 82° diagonal, no microphone. Blue status LED on the front, left of the lens; it shows through a pinhole in the pod. Elgato's Camera Hub can set it to light while streaming (default), always on or always off. |
| The Yoga's two microphones and speaker | built in | GPT-Live uses them today. If they struggle across the kitchen, a RØDE VideoMicro goes in the pod, cabled to the Yoga's 3.5 mm jack through a TRS-to-TRRS adapter. Jason decides after his mic test. |
| PN532 NFC reader, V3 red board | UART (HSU) mode: both mode switches OFF. Four wires to a USB-to-TTL serial adapter (CP2102, being bought), plugged into a Yoga USB port. | Shows up as a Windows COM port, 115200 baud. Wiring: SDA is the board's TX → adapter RX; SCL is the board's RX → adapter TX; VCC → 5V; GND → GND. Lives in the collar's reader pocket, right under the cartridge slot. A loaded cartridge's sticker sits about 6–8 mm above it. |
| NFC stickers | inside each cartridge | Jason has them (type and size to confirm). The reader came with a card or fob for testing. |

### Where things live (LOCKED, 5 Dec)
- **Yoga:** on the counter, on its own foot. Its vents and light are underneath
  and stay clear.
- **Collar, rings 1 to 11 from the bottom:** 1–2 reader pocket; 3 floor; 4–9 the
  cartridge slot, with 2 magnets at the back of the slot in rings 5–7; 10 solid
  deck; 11 top ring that locates the neck's foot. A 32 mm hole runs down through
  every ring, and a tunnel out the back (rings 4–9) carries the cables to the
  Yoga's ports.
- **Neck:** a 28 mm cable hole down its middle and a channel at the top. The
  screen case hangs on its own bottom middle screw through a keyhole in the
  neck's plate, and rests on a hidden shelf.
- **Pod:** on the screen's top edge, open at the back for the cable and for air.
- **Cables:** HDMI, screen USB, Facecam USB-C and the NFC adapter's wires all run
  down the neck, through the collar's centre hole and out the back tunnel.

### Power (LOCKED)
The Yoga's own USB-C power adapter. The screen, Facecam and NFC reader all run
on USB power from the Yoga. No battery, no 12 V rail, no regulator boards.

### Motion (LOCKED)
None. Do not plan for pan, tilt or a turning head.

---

## 4. Wiring

The only wiring Jason solders is the reader's four wires (table in §3). Nothing
uses GPIO.

---

## 5. Physical build status (5 Dec 2026)

- Screen case: built, and showing the face from the Yoga over HDMI and USB.
- Collar: rings cut, and the reader fits its pocket. Glue-up and mounting are
  next (Jason has an assembly guide).
- Neck and top hat: signed off, print files sent.
- Camera pod: measured from the real Facecam. A fit-test print comes before the
  full pod.
- USB-to-TTL adapter: being bought.
- Cartridges: cut earlier; they still need a pocket for the NFC sticker.

---

## 6. What you own

Everything above the hardware line, all on the Yoga:

1. **The face** — renderer, moods, touch.
2. **Voice** — GPT-Live through the Yoga's mics and speaker.
3. **Camera** — Facecam capture, and whatever the camera is for (face
   recognition was the original intent).
4. **NFC and the cartridge system** — reading the reader's COM port; each tag
   maps to a mode, and Jason adds cartridges without editing code. He
   hand-paints labels and expects to add cartridges over time.
5. **The Yoga's sensors and light**, if Windows lets an app use them (§8).
6. **Startup, install and recovery** on Windows. Jason may be doing this himself,
   possibly at 11 pm.
7. **Offline behaviour.** Degrade gracefully when the internet is down; never
   hang.

### Decisions that are yours, not mine
Language, framework, speech engines, models, local versus cloud, how modes are
stored. Locked choices live in `DECISIONS.md`.

---

## 7. What you must not do

- **Do not change hardware.** Not the parts, the ports, the power or the layout.
  If software needs a change, raise a request.
- **Do not assume parts exist** that are not in §3: no servos, no LED strip, no
  second screen, no extra microphones (the RØDE only if Jason adds it), no Pi in
  this robot.
- **Do not plan any motion.**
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
2. NFC range through the collar on the Yoga's aluminium top. Test with the
   reader's card or fob on top of the collar, where a cartridge sits. If reads
   are weak, a thin ferrite sheet goes under the reader.
3. Do the Yoga's mics hear well enough across the kitchen? (Jason's mic test.)
4. How are cartridge modes defined so Jason can add one without code?
5. What exactly does the robot do with the camera?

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

*End of contract v2.0. Hardware questions go to Claude via Jason.*
