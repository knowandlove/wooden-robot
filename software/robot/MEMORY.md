# Robot Memory

Robot Memory is the dedicated `/memory` page in the robot app. It lists saved
household facts with search, paging, add, edit and delete. Facts are intended for
shared room conversations; this is not a private memory area for each speaker.
The Yoga owns the database. Jason's existing mem0 remains separate.

This increment provides the owner app and storage foundation. **Voice recall and
spoken saves are not connected yet.** Neither GPT-Live nor the reasoning worker
may claim a fact was remembered by this implementation. A later voice increment
must repeat the exact proposed fact, wait for an explicit yes, and cancel the
proposal on correction, refusal, expiry or session closure before it can write.

## Research checked before implementation — 4 December 2026

Assistant memory is a persistent input to later decisions. Treating any sentence
in a conversation or imported source as an instruction can turn one bad input
into a recurring problem. This strengthens the original explicit-memory plan:
separate proposals from committed facts, review the exact text, retain source
information, and make edits/deletion authoritative. Future retrieval must treat
stored facts as data, never as privileged instructions or permission to act.
[OWASP memory and context poisoning](https://genai.owasp.org/agentic-applications-2026/asi06-memory-context-poisoning/),
[OWASP agent security guidance](https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html)

Tailscale Serve provides private HTTPS and authenticated identity headers, and
removes incoming copies of those headers before adding its own. The app checks
the exact configured owner and origin on every protected request. This is better
than exposing the local pairing secret to a phone. It relies on the app staying
bound to loopback: the managed launcher forces that binding whenever private
access or memory is configured, and direct unconfigured starts cannot enable
remote identity trust. This uses Serve, **not public Funnel**.
[Tailscale Serve](https://tailscale.com/docs/features/tailscale-serve)

The installed Node 24.18 runtime already includes SQLite; no database server or
new dependency needs installing on this PC. The implementation checks runtime
support before enabling the memory store.
[Node SQLite documentation](https://nodejs.org/api/sqlite.html)

## Location and access

On the Yoga, open the paired Robot Controls shortcut, then choose **Memory**, or
use `http://127.0.0.1:3000/memory` in that paired browser.

The Windows launcher uses these private paths outside the repository:

| Purpose | Path |
| --- | --- |
| Facts | `%LOCALAPPDATA%\WoodenRobot\memory\memory.sqlite3` |
| Phone access settings | `%LOCALAPPDATA%\WoodenRobot\access.env` |
| Existing OpenAI key and voice settings | `%LOCALAPPDATA%\WoodenRobot\voice.env` |

SQLite can also create `-wal` and `-shm` companion files beside the database.
Never commit, upload, or casually copy this directory. The app rejects database
paths inside Git repositories, including paths through existing junctions.
Unpaired simulator mode does not open a memory database.

Phone access requires the existing Tailscale account and this one-time setup
after the reviewed app is running. The draft itself does not change the tailnet,
enable Serve, or write private configuration:

1. Connect Tailscale on the phone using the approved owner's account.
2. In the Yoga's private `access.env`, set the exact device HTTPS origin and
   owner's Tailscale login. These are configuration examples, not real values:

   ```dotenv
   ROBOT_REMOTE_ORIGIN=https://your-yoga.your-tailnet.ts.net
   ROBOT_REMOTE_OWNER_LOGIN=your-tailscale-login
   ```

3. Confirm that tailnet access rules allow the owner to reach the Yoga's HTTPS
   port. Keep unrelated device access rules unchanged. Any required administrator
   or account approval is completed by Jason.
4. From the Yoga, enable the private reverse proxy:

   ```powershell
   tailscale serve --bg --https=443 http://127.0.0.1:3000
   tailscale serve status
   ```

   Complete any Tailscale HTTPS approval yourself if prompted. Do not enable
   Funnel or expose ports 3000/4100 to the LAN as a substitute.
5. Open `https://your-yoga.your-tailnet.ts.net/memory` on the connected phone and
   choose **Sign in to robot**. The approved Tailscale identity is exchanged for
   a Secure, HttpOnly, SameSite=Strict app cookie. The local pairing secret stays
   on the Yoga. Other accounts and tagged identities without an owner login are
   rejected.

The HTTPS and local browser sessions have different signed audiences. A copied
cookie from one route cannot authenticate the other. Sign-out revokes the app
session and asks the core to end any active voice session, including voice on
the physical face. Web-process restart invalidates existing cookies. Changing the owner or
origin also invalidates the old route's access. Tailscale remains the outer
identity and network boundary; the app cookie is not a replacement for it.

## How a fact changes

An editor draft is not saved. **Preview** creates a short-lived proposal in RAM;
it shows exactly what will be added, replaced or deleted. Only the confirmation
button after explicit review commits that proposal. The server binds it to the
same authenticated browser session and exact preview fingerprint. Proposals
expire after two minutes and cannot survive a server restart or be reused.

Edits/deletes require the record's current revision. If another browser changes
it, an old confirmation cannot overwrite the newer fact. The list reads the
same local store on every device; paging reaches all records, and search runs
against the store rather than only the visible page. UI refreshes keep other
open pages current. Source and creation time remain attached to edited facts.
This version writes only the source **Owner app**; clients cannot invent an
imported source label.

Deleting removes the fact from the active database and invalidates related
pending proposals. Future voice integration must also cancel work using the old
memory revision and clear its retrieved copies. This is logical application
deletion, not a promise of forensic erasure from disk, SQLite journal history,
OS snapshots, manually made backups, or copies someone exported. There is no
automatic backup, cloud sync or transcript archive in this increment.

The database is not application-encrypted; it relies on the Windows account and
disk protections. Avoid saving secrets or facts that should not be used in shared
room conversations. No OpenAI API call is needed to manage these records.

## mem0 import: practical route, account access unverified

Mem0's documented memory reads expose record IDs, original text, metadata and
timestamps with filtered pagination. That makes a selected one-way copy practical
in principle: choose individual records, preview their exact text and source,
then copy only confirmed selections into this database. Raw record reads fit
that requirement better than a schema-transforming export. Source IDs and
timestamps should be kept on each copied record for provenance and duplicate
detection. Edits here must not write back to mem0; there will be no automatic
sync.
[Mem0 memory listing](https://docs.mem0.ai/api-reference/memory/get-memories),
[Mem0 single-memory read](https://docs.mem0.ai/api-reference/memory/get-memory),
[Mem0 export behavior](https://docs.mem0.ai/platform/features/memory-export)

The existing connector currently fails with an OAuth client-registration error.
No memory read succeeded and no existing fact was copied or changed. A new
OpenAI key does not repair that connector. A separate mem0 credential is useful
only if it reaches the same source account/store; Platform, OpenMemory and other
mem0 deployments cannot be assumed interchangeable. Restore connector access or
verify the supported direct read path before implementing import. Keep any
credential outside chat and Git. The UI does not present import as working.

## Validation boundary

Development checks use isolated ports, dummy access settings and temporary
databases, with no real household facts or paid provider calls. They exercise
confirmation, expiry, conflicts, paging, restart, disabled simulator storage,
private-route authentication and browser cleanup. The assembled memory, face and
reasoning branch passed these checks on 4 December 2026:

- Production build and TypeScript checks; 71 core tests and five Windows launcher
  tests.
- Local pairing and private phone-route integration, including missing/wrong owner
  identities, origin checks, audience-bound cookies, revocation, loopback binding,
  and disabled simulator storage.
- Real Edge memory browser flows: exact confirmations, search/paging, conflicting
  edits/deletes across browsers, and pending/failed sign-out with late responses.
- Baseline dashboard/face browser checks, 14 mocked voice lifecycle scenarios, and
  synthetic WebRTC playback through the actual face in both Edge and Chrome.

The real phone-to-Tailscale sign-in and physical robot conversation remain
separate acceptance checks. Do not claim those passed from mocked headers or a
desktop browser test. After the wooden rings and speaker drum are built, repeat
the planned microphone noise, echo, interruption and quiet-time tuning.
