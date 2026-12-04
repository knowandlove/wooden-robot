# Decisions

Append only. Nothing moves to **Locked** without Jason saying so.

## Locked

- Half-dome form: louvred 200 mm wooden sphere behind a thick wood-framed 7"
  screen, on a black cylindrical turntable base. 8 inches deep.
- Whole rings for the dome — 18 boards, one ring per board.
- Wooden **cartridges**, not tokens. 40 × 65 × 15 mm, five glued basswood
  layers, slide into a slot in the front of the base, magnetic snap, 22 mm
  left sticking out. Hand-painted labels with a bold icon on the bottom third
  (the part that stays visible when loaded).
- Head does **not** move to accept a cartridge. Rejected as unnecessary motion.
- Two computers: Pi Zero 2 WH in the head, Pi 5 as the brain on the network.
- Screen orientation: upright as assembled (3 Dec), no software rotation needed.
  Rotation stays a config setting. (Corrects the earlier "rotated 180°" entry.)
- Head pans ±90°. No slip ring.
- Build order: face first, then dome middle layers, then the rest, then base.

## Candidates

- Face renderer on the Zero: Chromium kiosk vs native framebuffer/SDL. **Open —
  this is the project's highest technical risk.**
- Smart home: Home Assistant vs staying on Google Home. Household decision.
- PN532 on I2C (proposed) vs UART (more robust over the long run to the base).
- Speech-to-text location: on the brain, or cloud.

## Open questions

1. Can the Zero 2 W drive the face at 1024×600 smoothly, and with what renderer?
2. How do head and brain talk, and what happens when they can't?
3. Real delay from end of speech to first spoken word?
4. Home Assistant — yes or no?
5. How are cartridge modes defined so Jason can add one without code?
6. What does the camera actually earn its place doing?
7. Glow test never done.
8. Fit-test coupon results never reported.
