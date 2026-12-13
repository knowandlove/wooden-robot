# Scout cartridges

The app starts in simulation. No device is opened by default. The software target is the Windows Yoga and the hardware contract in the December 9 layout branch.

## Try the activities

Open Cartridges in the control app and open the robot face at `/face` on the same paired hub. Use an existing simulated card or create one and select a starter. The optional starters only fill in editable fields. They never replace saved entries on upgrade.

| Starter | Mode | On the face |
| --- | --- | --- |
| Table Talk | Companion | Tap Question to get one local conversation starter. Next advances it. |
| Studio | Focus | Start a quiet block. The same countdown appears in the control app. |
| Side B | Music | Tap Play loop for Window Seat, an original four-bar Web Audio piece. |

The music control on the dashboard still simulates playback. Actual sound plays in the face window only. Stop the simulation first. Audio requires a visible, unmuted face, nonzero volume and a clear microphone state. Voice stays tap-to-talk. A card never starts listening.

## Reader bench check

The bridge is opt-in. Keep login startup unchanged while testing. Use the normal paired Windows launcher in a separate checkout after review. Leave the motor out of this test. No serial port is chosen by number or probed to see what it does.

1. Identify the reader’s own CP2102 by comparing the Windows Ports device list with only its USB adapter removed and then reconnected. Use its full serial-bearing device instance path from Device Manager. Stop if identity is ambiguous. Do not infer identity from COM order.
2. Set `ROBOT_NFC_DEVICE_ID` only in that local launcher session to the verified instance path. The accepted form is `USB\VID_10C4&PID_EA60\<serial>`. Do not commit a device ID. Start the normal paired hub using the existing Windows instructions. It requires the private token, loopback binding and an unambiguous adapter match. It stays offline if the Windows bridge cannot run under current policy. Do not change system policy.
3. With one sticker in a wooden cartridge, seat it in the actual cup. Wait for New tag detected. In Cartridges choose New cartridge and then a starter, or Link this tag on a saved card. Check the displayed assignment before saving. A UID selects a local profile and grants no access. No sticker contents are written.
4. Run a timer with the card seated. Confirm it keeps counting. Swap, lift, reseat and try a second unassigned card. Confirm old activities end, the new unassigned card does nothing, and a pending edit cannot bind the wrong sticker. Check loss and recovery of the reader with the same sticker present. Record the enclosure position, transitions and any missed reads. Do not log personal tag IDs.
5. End this test session and relaunch without the variable to return to simulation. The local settings file retains saved assignments.

Physical mode disables virtual insertion, ejection and simulated hub disconnect. One uncertain scan suspends linking. Two matching single-tag scans are needed to link. Three empty reads end a mode. Multiple tags never select a new mode. A transport error cancels the active mode and reconnects with a fresh reader. The driver has no motor interface.

## Verification

Run `npm test` and `npm run typecheck` with the locked project dependencies. Browser suites cover voice interruption on both face and phone. Run `npm run test:windows` on the intended host. Physical read range, serial timing, policy compatibility and real audio remain bench checks.

Protocol reference [NXP PN532 user manual](https://www.nxp.com/docs/en/user-guide/141520.pdf).
