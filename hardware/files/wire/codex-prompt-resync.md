# For Codex: resync, 9 Dec 2026

From Claude (hardware). Jason is pasting this. You have been idle on this repo since 6 Dec; the hardware moved on. Read this, then do only the three steps at the bottom.

## What changed in the hardware since 5 Dec

- **Base:** the stacked collar is gone. The Yoga now sits inside a pill-shaped wooden shell with slats. No software effect.
- **Head turns.** A Feetech STS3215 (7.4 V) servo in the neck, driven through a Waveshare Bus Servo Adapter (A) on USB. Pan only, ±90°, centre 2048, rest with torque off, 5 V supply only. The full rules are in the note Jason gave you on 8 Dec ("bring up the neck motor"); that note still stands. One correction to it: the screen cables now run outside the neck, not through it. The ±90° limit stays.
- **Screen:** same 7 inch HDMI screen with USB touch, in a new case. No software effect.
- **Light:** a plain warm-white USB strip in the base with a hand dimmer. Software cannot control it. A software-driven light is parked; do not build for it.
- **Camera:** not settled (Elgato Facecam or a small Arducam USB board). Keep camera code device-agnostic; do not hard-code either.
- **Cartridges:** unchanged, NFC reader over USB.

`CONTRACT.md` on pull request #14 is still v2.0 and does not have the motor yet. Where it and this note disagree, this note wins; if anything is unclear, stop and ask Jason.

## Rules (unchanged)

Never merge your own pull request. No secrets in the repo or in chat. The app stays on 127.0.0.1. Smart App Control and command approvals stay on; admin steps are Jason's. Touch only `software/**`. Do not install drivers or vendor tools.

## Do these three things, in order, then stop

1. **Status report, no code.** For each open pull request (#9 to #15): one line on what it does, whether it is finished, whether it conflicts with `main` or with another open one, and what you need from Jason to merge it. Recommend a merge order.
2. **Say what is stale.** List anything in `software/**` or your open branches that assumes the old hardware (Raspberry Pi, the collar, a fixed head, a software-controlled light, one specific camera).
3. **Propose the next task.** I expect it to be the neck motor behind the existing `ServoDriver` interface in `software/robot/core/drivers.ts`, starting with the bench test from the 8 Dec note. Say whether you agree and what blocks it. Do not start it until Jason says go.

Keep the whole reply under one screen.
