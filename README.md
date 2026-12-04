# Wooden Robot

A wooden smart-home desk robot. A 7-inch screen in a thick basswood frame is the
face; behind it a 200 mm louvred half-dome of 18 laser-cut rings; the whole head
on a turntable base. Wooden NFC cartridges slide into a slot in the base to
change what it does.

Two AIs and one human work in this repo.

| | owns | works in |
|---|---|---|
| **Claude** | hardware — CAD, cut and print files, wiring, power, parts | `hardware/`, `CONTRACT.md` |
| **Codex** (ChatGPT) | all software | `software/` |
| **Jason** | the physical build, and merging | everywhere |

Neither AI talks to the other. This repo is the interface.

- `CONTRACT.md` — the hardware contract. The source of truth. Claude owns it.
- `AGENTS.md` — standing instructions for the software agent.
- `DECISIONS.md` — Locked / Candidates / Open Questions.
- `REQUESTS.md` — software asking for hardware changes, and the answers.

## Build status

| Stage | State |
|---|---|
| 1 — design sign-off | done |
| 2 — the face (frame + screen) | **built**, screen lit and running |
| 3 — dome layers 7–10 | cut files delivered, awaiting cutting |
| 4 — rest of the dome (10 boards) | files ready, not yet sent |
| 5 — base, turntable, cartridge slot | in design |
| software | starting now |
