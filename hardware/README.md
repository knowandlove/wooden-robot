# Hardware

Owner: Claude (hardware). Software agents read this folder; they do not change it. The rules software builds against are in `../CONTRACT.md`.

Everything here was made between 2 and 13 Dec 2026. Prints are matte black on a Creality K1 Max; cuts are 2.54 mm basswood on an xTool M2.

## files/ — what to print and cut

One folder per part. `.stl` = 3D print, `.svg` = laser cut, `.png` = guide or picture, `.md` = note for the software agent.

| Folder | What |
| --- | --- |
| `files/base/` | Pill base: black frame, slats (sheet of 56; the frame takes 38), two-layer wood top, cartridge cup, NFC reader holder, power-button key |
| `files/neck/` | Motor neck: fixed lower part with the motor pocket, turning upper part, spine cap, screw ring; the screen bracket reused from 5 Dec |
| `files/head/` | All-wood screen case: eight layers on four sheets, guide, exploded view, which-piece-is-which |
| `files/hat/` | Hat cam: saddle over the head's back edge, camera stand, top hat |
| `files/cart/` | Cartridges, 40 × 65 × 12.7 mm, five layers, with a 26 mm NFC sticker pocket and slots for two 8 × 3 mm magnets |
| `files/wire/` | Wiring diagram (12 cables), motor bench-test card and test kit, notes for the software agent |
| `files/ideas/` | Pictures of open ideas, and test pieces already built (slat-wall slice, neck foot) |

## cad/ — the source

Python with manifold3d, shapely, trimesh, numpy and Pillow. Each script builds its parts, runs its own clash and print checks, and writes its files.

Current design:

| Script | Makes |
| --- | --- |
| `pillframe.py` | Base frame and slat layout |
| `pilltop.py` | Two-layer wood top |
| `liner.py` | Cartridge cup, magnets, cartridge shape |
| `readerholder.py` | NFC reader holder on the cup |
| `neckfoot.py` | Neck foot, thread and screw ring |
| `neck2.py` | Motor neck (lower, upper, cap) and the motor test kit; all neck clash checks |
| `swivel.py` | Screen bracket (reused) |
| `frame.py` | The screen's real dimensions (glass, board, ears, plugs) |
| `caseb.py`, `caseb_wood.py` | Screen case: printed version (not built) and the all-wood version (built) |
| `hatcam.py`, `hatcam_b.py` | Hat cam parts and the saddle for the wood head |
| `whole_model.py` | Every part in one scene for the interactive 3D model |
| `hub_stand.py`, `hub_v1.py` | Shared helpers and Yoga dimensions |
| `tools/fab/`, `tools/stand2/` | Generators for small cut files, and the scripts that render guides and pictures |

The other scripts in `cad/` are earlier designs (half dome, collar, cradles, TV head, vintage mock-up) kept for history.

## Rebuilding

The scripts were written in Claude's workspace and use absolute paths under `/home/claude/robot/` (outputs in `fab/<part>/` and `stand2/`). To rebuild elsewhere, recreate that tree or edit the paths at the top of a script, then run it from `cad/`, for example `python3 neck2.py`.
