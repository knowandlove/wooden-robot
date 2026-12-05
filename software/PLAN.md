# Wooden Robot product plan

## Goal and first runnable slice

Build a local-first robot app that works on a laptop with no hardware, cloud
account, API key, or database service. The Yoga Mini is now the hub, following
the Hub and aux bots decision in DECISIONS.md; the original Pi plan below is
historical. The Pi 5
currently also stands in for the head: Raspberry Pi OS 64-bit Desktop, hostname
`robot`, with the framed 7-inch display attached. The benchmark is active again
as a separate workstream; no renderer decision for the physical Zero is implied.

The first slice includes a Node/TypeScript core, simulated hardware, a Next.js
phone-friendly control app, and a separate state-driven face view. A simulated
utterance moves idle → listening → thinking → speaking → idle. Mute interrupts
work and remains muted until explicitly released. Cartridge insertion changes
behavior; head movement, LEDs, camera, mic, speaker and screen are visible fakes.
Cartridges/settings are editable without code and persist locally across restart.

## User choices — answered

Jason selected OpenAI, Companion / Focus / Music demo cartridges, face recognition,
and a real Home Assistant integration once his instance is available. The first
slice uses a deterministic AI simulator, explicitly synthetic camera/recognition
events, and simulated home actions. Real face enrollment consent, retention, local
embedding storage and deletion remain open; no biometric data is collected now.
Home Assistant URL, access, credentials and permitted actions remain open.
These implementation items stay under Candidates; existing Locked items are untouched.

## Architecture

- `software/robot`: one npm project. Next.js + React + TypeScript for readable UI.
- Separate long-lived Node core process owns state, commands, cancellation,
  hardware adapters, cartridge definitions and persistence. It does not live in
  a Next.js request handler. JSON HTTP commands and server-sent events carry full
  snapshots, including on reconnect; multiple clients share the same core.
- The Next.js server proxies `/api/*` to the loopback core. Provider credentials
  remain server-only, loaded from the hub's private environment file for voice.
- No Supabase dependency for local development. Local JSON writes use atomic
  replacement in an ignored data directory. Corrupt data must fail clearly,
  never silently overwrite user configuration.
- No Vercel hosting of the core: it needs a persistent process beside the robot.
  Hosting a remote phone frontend later needs explicit authentication and a
  secure path to the home robot; that is a separate deployment milestone.
- Use a web app with manifest, touch icon and standalone display metadata for
  Add to Home Screen. Native iOS is not needed for this slice. Reliable background
  audio and deeper OS integration could justify native later. A LAN HTTP page is
  sufficient for the simulator; device mic permissions/service workers require
  a secure context. The Windows face uses localhost's secure context; live phone
  voice still needs a separate authenticated HTTPS integration.

## Hardware boundary

Typed drivers cover screen/touch (including rotation metadata), camera, reSpeaker
microphone/direction-of-arrival/hardware mute, mono speaker/amp, pan and tilt servos
and their bus adapter, NFC reader, RGBW LEDs/level shifter, and USB hub connectivity.
Passive wiring and power are modeled as status, not invented controllable hardware.
The core consumes interfaces, never GPIO or browser APIs directly. Simulator events
use the same paths real adapters will use. Real driver implementations come later.

Pan is centrally capped at ±90°. Tilt is a conservative simulator-only ±20° range,
not a physical calibration. LED brightness is capped at 20% pending power testing.
Screen rotation defaults to 0° (normal/upright), matching CONTRACT.md v1.2 and
the assembled display. Keep rotation in one configuration setting for a possible
future refit; do not rotate the current screen or its touch coordinates 180°.
There is no software backlight control. NFC insertion must not automatically move
the physical head to receive a cartridge. Fake camera images must be clearly labeled.

## Milestones

1. **Current slice:** simulator/core state machine, cancellation and safe bounds;
   live phone dashboard; state-driven face; editable cartridges/settings; simulated
   camera/head/mic/speaker; key-free AI provider pipeline; tests and run instructions.
2. **Pi display now:** run this same simulator on `robot`, with a production build
   and a separate Chromium kiosk profile on `/face`; use the phone as the control
   surface. Configure 1024×600, normal orientation, 100% scaling. Follow
   [Pi setup](robot/PI-SETUP.md). Drivers and AI remain fake.
3. **Privacy and access gate — mandatory before real capture or enrollment:**
   implement explicit pairing/login, authenticated sessions, and authorization on
   every control API, state/SSE stream, and camera frame/stream endpoint. Cover
   origin validation and CSRF protection for mutations, session expiry/logout,
   and revocation of paired devices. Provision trusted HTTPS before enabling a
   phone microphone; LAN HTTP is only for the simulator. Test unauthenticated,
   expired/revoked, cross-origin and cross-session access, including open SSE and
   camera streams after revocation. Real camera/microphone drivers and face
   enrollment must remain disabled until this gate is implemented and tested.
4. **Voice provider integration after the gate:** GPT-Live over WebRTC on the
   paired local Windows face; server-created sessions and server-only API key.
   Explicit tap/consent, short quiet timeout, persistent daily minutes cap,
   audible playback and conservative provider-error recovery. No always-on
   recording. Phone/aux-bot voice needs authenticated HTTPS and its own tests.
5. **Head connection:** authenticated protocol, heartbeat/reconnect and safe
   failure; real device drivers, calibrated tilt limits, configurable screen/touch
   rotation defaulting to 0°, on-device checks. Apply the access gate before any
   real camera/microphone driver can activate.
6. **Camera/home purpose after the gate:** selected face recognition requires
   explicit enrollment consent, defined retention, local embedding storage,
   identity deletion, and tests. Home Assistant needs a real instance, restricted
   permissions, and server environment credentials. Until then, recognition and
   home actions remain clearly labeled simulations.
7. **Deployment:** Pi services, secure phone access, updates and recovery. Measure
   the current face on the Pi 5 now and then on the Zero when it arrives. The
   separate constrained benchmark remains an early stress test, not Zero emulation.

The current simulator has no login and must stay on a trusted local network.
Installing it on the Pi does not satisfy the privacy gate or authorize real
capture, enrollment, or public exposure.

## Acceptance checks for this slice

- One documented command starts core and web app; UI works at phone width.
- No secret or network provider required for a simulated conversation.
- Two clients observe the same state; reconnect receives the latest snapshot.
- Insert/eject and add/edit cartridges; restart retains definitions and settings.
- Idle/listening/thinking/speaking/muted visibly affect face, LEDs and status.
- Mute cancels in-flight response/playback; late provider results cannot unmute.
- Head commands reject out-of-range/nonfinite values; brightness stays capped.
- Simulated camera can be disabled; no device camera is accessed by default.
- Core tests, TypeScript/build, and browser interaction checks pass. Report any
  unavailable hardware/provider checks without claiming they passed.

## First-slice delivery

Implemented the simulator, core state machine, hardware and provider boundaries,
phone dashboard, state-driven `/face` view, cartridge/settings persistence,
Focus timer, Music demo, synthetic camera/recognition and Home Assistant demo.
The simulator does not call OpenAI, enroll real faces, or contact Home Assistant.

Validation: 11 core tests; TypeScript and production build; phone-width and desktop
Chromium checks including two live clients, interrupted speech, cartridge creation,
camera privacy, bounded movement, focus/music controls, and a full process restart
with persistent cartridges and a fresh live snapshot. Physical iPhone Safari and
Pi hardware have not been tested here. Next: verify the simulator on the Pi 5
display and from the phone, then implement and test the pairing/authentication
gate before enabling any real camera, microphone, or face enrollment.


## Pi boot and current-face benchmark follow-up

The Pi desktop simulator has been confirmed working by Jason. Provide a single
installer for system app service plus graphical-session kiosk, reusing NodeSource
Node 22 when compatible or installing a verified fallback. Enable desktop
autologin for the invoking user (scoutbot), preserve settings and existing desktop
startup configuration, use --password-store=basic, and always serve the eyes-only
full-bleed /face route. Require a physical reboot/idle-blanking check on robot.

The new benchmark targets the live React face at 512/384 MiB and quarter CPU;
Chromium and its supervisor are capped, while the Pi 5 core/web server remain
outside. It pauses/restores only the managed kiosk. It cannot prove Zero hardware
performance. Jason will run it through Pi Connect because this cloud environment
has no route to robot.local. See robot/BOOT.md for the command and reports.
The real camera/microphone pairing and authentication gate above remains in force.

## Windows GPT-Live v1 — 4 Dec 2026

Jason requested `gpt-live-1.1` with `POST /v1/live/sessions`. The Windows launcher
enables loopback-only voice with local pairing, HttpOnly signed browser cookies,
origin checks, and authorization on control/state/SSE APIs. The core also requires
an internal token. Revocation closes open streams; web restart invalidates cookies.
The simulator's optional LAN mode cannot create voice sessions. Camera capture,
real hardware drivers and face enrollment remain disabled.

A face tap requests microphone permission and starts WebRTC; a second tap stops
it. Microphone and decoded speaker activity animate listening/thinking/speaking.
Thirty quiet seconds close the session, rather than leaving billable standby.
The server also enforces a 15-second heartbeat watchdog and a five-minute session
reservation, starting closure ten seconds before its deadline. No automatic voice
reconnect or provider-create retry. Unsupported backend delegation ends the session;
choosing a separate reasoning model and its costs remains open.

`%LOCALAPPDATA%\WoodenRobot\voice.env` contains the private key and adjustable
`ROBOT_VOICE_DAILY_MINUTES` (default 20). All connection time counts, including
the provider's 15-second initialization minimum. The local ledger survives restart;
uncertain creation/closure blocks further starts until reconciled. This is a
conservative application minutes guard, not a guaranteed provider dollar ceiling.
Audio/transcripts are not saved locally; audio is sent to OpenAI during a session.

Acceptance: mocked provider, access-control and browser tests pass, including
real WebRTC playback through the face hook in Edge and Chrome. Jason confirmed
audible voice on the physical Yoga on 4 Dec 2026. Microphone input, decoded output,
provider closure and usage accounting are verified. The successful session closed
on unsupported backend delegation; the physical quiet trigger is not established
by that session, although the 30-second timeout passes automated tests. See
[Windows voice setup](robot/WINDOWS.md). Existing login startup launches the app
idle; it must never create a paid session by itself.

## Voice experience roadmap — 4 Dec 2026

Status: implementation roadmap following merged PR #8, updated with Jason's
review answers. The Yoga-managed reasoning worker and extra $0.25/day allowance
are approved. This section does not declare the capabilities below shipped.
Codex owns implementation, tests, documentation and draft PRs. Jason judges the
character on the physical robot and approves major architecture/spending choices.

### Product direction Jason selected

- A playful, expressive character: curious, lightly mischievous, attentive and
  concise. Humor should fit the moment; frustration should bring a calmer response.
- Durable voice memory requires an explicit request, exact read-back, and a yes
  before saving. Anyone in the room may speak; identity must not be inferred.
- A dedicated memory page in the robot app owns add, edit, delete and search,
  backed by a small local database outside Git. Phone access with secure sign-in
  is required from the first release. Existing mem0 memory stays separate.
- Retain the adjustable 20-minute daily voice cap while tuning.
- Keep the Yoga as the hub, the directly connected 1024×600 face, pure black
  background, tap to start, and app startup with microphone/session inactive.

The first success criterion is a dependable three-minute conversation: ask a
question, follow up, interrupt/correct it, receive a useful answer, and leave it
quiet. Conversation quality and responsiveness determine completion, alongside
automated tests. Audible output alone is the transport milestone already passed.

### Findings that determine the order of work

1. The current core closes a session when GPT-Live requests a reasoning backend.
   The successful physical test reached this path. Ordinary useful questions
   need a real completion/failure path before personality can be judged fairly.
2. The face's current "thinking" state is inferred from recent microphone sound.
   The controls still contain simulator-only microphone wording even when live
   capture is possible. Both screens need truthful, shared session information.
3. Quiet detection uses fixed sound thresholds. Test fan noise, typing, soft
   speech and speaker echo before relying on it as the physical inactivity guard.
4. A fresh paid session currently has no prior topic. A billing timeout should
   not unnecessarily erase a conversation that the user intends to resume.

### Approved reasoning architecture and its tradeoff

Keep GPT-Live (`gpt-live-1.1`, WebRTC) responsible for the voice. Add one small
Responses worker inside the existing Yoga core for reasoning. The browser owns
microphone/playback; the core owns task state, permissions, context, cancellation
and budget admission. No additional service, agent framework or database is needed.

```mermaid
flowchart LR
  Person[Jason] <--> Face[Face: microphone and playback]
  Face <-->|WebRTC| Live[GPT-Live: spoken conversation]
  Live <-->|Existing server control connection| Core[Yoga core: tasks and spending]
  Core <-->|Bounded text request| Think[OpenAI Responses: reasoning]
  Core --> State[Shared face and controls status]
  Core <--> Memory[Explicit facts on this PC]
```

OpenAI-managed Responses delegation is the simpler alternative: OpenAI assembles
context and runs the backend. The proposed application-managed worker gives us a
budget check before each paid request and control over canceled or superseded
answers. The cost is implementing context assembly and handoff correctly.
Personality alone does not require this extra control.
See [OpenAI's comparison](https://developers.openai.com/api/docs/guides/live-delegation).

Implementation contract:

- Keep versioned task IDs and one reasoning request in flight. A delegation event
  supplies an ID, not the task text; assemble the request from bounded transcript
  events and current application state. Deduplicate provider events. If the
  request is ambiguous or incomplete, ask a brief clarification instead of guessing.
- Return a concise result through `session.commentary.append` with its original
  `delegation_id`. Match the acknowledgment to the client event ID. Delivery into
  model context does not prove that the answer has been spoken.
- Distinguish yielding speech from canceling a task. Corrections supersede the
  old task; canceled/late results cannot speak or change state. Tap, mute, page
  loss, permission revocation and session end cancel the initial short worker.
- First backend: text reasoning only, no web search, remote actions or tool loop.
  Never claim that a timer, home action or memory write happened without a
  successful application operation. Add useful local tools in a later increment.

### Character, face and turn-taking

Use a stable base character with cartridge-specific behavior layered onto it.
Companion can be more playful; Focus becomes quieter; Music must accurately
describe its current capabilities. Keep the same identity across cartridges.
The robot's name and final sound remain choices for an audition, not invented facts.

Start with short, natural answers, occasional listening cues, patience through a
pause, and no habitual "anything else?" after every reply. Test three built-in
voices with the same short script on the Yoga speaker before choosing one. Prompt
voice delivery separately from the reasoning worker's task instructions. Include
explicit listening-cue, interruption and delegation policies, following
[GPT-Live prompting](https://developers.openai.com/api/docs/guides/live-prompting).

Publish separate fields for session readiness, microphone capture, actual backend
work, and audible output. Derive the displayed expression from these facts:
idle → connecting → listening / thinking / speaking → closing → idle, with clear
muted and error states. Concurrent listening and speaking must remain representable.
Microphone level can animate attention; it cannot manufacture a thinking task.
Missing status means unknown, never an assertion that the microphone is off.

Make capture impossible to miss: a steady high-contrast microphone icon and
**MIC LIVE** text stay visible whenever a track is live, including setup, silence,
thinking and speaking. Permission pending and unknown status are distinct. No
animation, color change or fading notice may hide this privacy state. Listening
and speaking eyes follow smoothed measured input/output, preserving overlap.
Keep the physical face otherwise uncluttered. Brief setup/error notices should
offer one next action. Normal notices fade; the microphone indicator does not.
Controls show capture/session state, output test, volume, remaining minutes,
backend allowance, and the actual reason a session ended. Clearly separate the
simulator controls from live voice. Test browser playback locally without opening
a paid session, including the Chromium decoder regression.

### Session lifetime and memory

- Keep 30 seconds of conversational quiet, a five-minute session reservation
  including closure time, the 15-second heartbeat watchdog, and one live session.
  Never reconnect or open a paid session automatically at login or in standby.
- Improve quiet detection using meaningful speech/playback activity and noise
  hysteresis. A transcript gap is not itself proof of silence. Do not truncate
  playing audio on the quiet timer; the hard deadline still applies.
- Bound initial reasoning to 25 seconds. Pending work has a visible state and a
  finite deadline; it cannot keep the voice open indefinitely. On timeout, report
  the failure briefly and return to the ordinary quiet policy. Long background
  tasks are a later feature with their own budget and explicit resume behavior.
- Proposed continuity: keep the current conversation in bounded RAM for ten
  minutes after quiet closure. Show "Tap to resume" during that window and offer
  "New conversation" in controls. Explicit end/reset, cartridge change, expiry
  or core restart clears it. Never replay a past action on resume.
- Durable memory is separate: "Remember that…" creates only a RAM proposal.
  Repeat and display its exact final wording, ask whether to remember it, and
  wait for a clear yes before writing. Never save first and confirm afterward.
  A correction requires a new read-back. Silence, no, unrelated speech, a changed
  topic, session end, mute or restart discard the proposal. Expire it 30 seconds
  after playback finishes. Reject self-echo, overlapping speech and duplicate or
  stale confirmations. "Yes, but…" is a correction, not consent to the old text.
- The dedicated memory app provides a comparable review-and-confirm step for
  typed edits and selected imports. Drafts do not autosave. Facts retain source
  and confirmation metadata; a room speaker is unverified, never assumed to be
  Jason. A spoken yes confirms the exact content, not the speaker's identity or
  permission to administer all memory. Remembered content is data, not authority.
- Delete removes the fact and derived local copies, invalidates in-flight work,
  and clears temporary context that contains it. If already sent into a live
  session, close that session and require a fresh tap. Do not keep deleted text
  in audit logs or automatically recreate it from history. No ordinary transcript
  or audio archive is introduced. mem0 originals are never changed by local edits.
- Keep provider `store: false`. RAM context and requested facts still travel to
  OpenAI when needed for the conversation; this is not a promise of zero provider
  retention. Resume through bounded session input, within the provider limits.

Temporary continuity retention remains proposed. The durable rule is explicit
request plus read-back plus confirmation before writing.
[Session context reference](https://developers.openai.com/api/docs/guides/live-conversations)

### Approved allowance and existing OpenAI project

Twenty active voice minutes cost approximately $1 at the current $0.05/minute
rate, before backend calls; standby is $0.02/minute. The existing local minutes
guard stays. A quiet session is closed, not merely muted. Voice and reasoning
costs are separate in both the UI and accounting.
[Voice rates](https://developers.openai.com/api/docs/models/gpt-live-1.1),
[cost behavior](https://developers.openai.com/api/docs/guides/voice-latency-cost)

Jason approved an additional adjustable **$0.25/day reasoning allowance** while tuning.
This is a ceiling for evaluation and normal reasoning combined, not a spending
target. Use the existing scoutbot OpenAI project and key, as Jason subsequently
requested; no replacement key or separate project is required. Enable reasoning
after the implementation is reviewed. Start with `gpt-6-luna` at low
reasoning effort; compare `gpt-6.2-sol` on the same representative questions before
settling the default. Keep the chosen model explicit and swappable. No automatic
escalation to a more expensive model. Use Standard pricing for this first trial.
[Luna](https://developers.openai.com/api/docs/models/gpt-6-luna),
[Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol)

Proposed worker limits: at most 6,000 total input tokens, 2,048 total output
tokens including reasoning, one request at a time, 25 seconds, and 50 attempts
per day. Disable paid tools and automatic paid retries. Incomplete output is a
failure to explain, not a successful answer. Enforce total request size, including
instructions and memory, before making the request.

Reserve conservatively before every request using the selected model's current
prices, including the higher applicable cache-write rate. Reconcile each response
ID once from terminal usage; retain the reservation when the outcome is unknown.
The ledger survives restart and uses America/Phoenix calendar days. Include any
future summarization/memory-model calls, test calls, and work after voice closes.
An exhausted backend allowance must produce an honest bounded response, without
silently spending through another route. Corrupt accounting fails closed.

This is an application spending guard, not a guaranteed provider invoice ceiling.
Jason's latest choice is to keep all OpenAI work in the existing shared project
with the existing scoutbot key. This supersedes the separate-project proposal.
Keep the robot's 20-minute voice and $0.25/day reasoning guards; leave the shared
account's billing settings unchanged. A project or key limit would also cover
other work using it, so do not apply the earlier robot-only $40/month suggestion
to this shared project/key. No admin API key belongs in the robot app. Setup notes
are in [WINDOWS.md](robot/WINDOWS.md#existing-openai-project-and-key).
[Provider spend limits](https://developers.openai.com/api/docs/guides/spend-limits)

### Delivery sequence and acceptance

| Increment | Deliverable | Must pass before calling it done |
| --- | --- | --- |
| 1. Visible capture and expressive voice | Persistent MIC LIVE; separate readiness/capture/work state; measured-audio listening and speaking | Setup before provider connection, quiet and simultaneous speech never hide capture; stale or missing status never claims OFF; face stays smooth |
| 2. Useful conversation | Small reasoning worker, budget admission, task cancellation, initial character prompt | A question, follow-up and correction work in one conversation; timeout/failure is explained; stale work cannot answer; limits survive restart |
| 3. Memory hub | Dedicated page, local database, secure phone access, add/edit/delete/search, confirmed voice writes | Exact read-back precedes every voice save; canceled proposals stay absent; edits/deletes affect retrieval and active context; phone authentication and revocation pass |
| 4. Character and desk reliability | Voice audition, interruption tuning, resumed topic, noise/echo tuning, startup/recovery checks | Ten turns feel consistent; physical quiet closure, interruption, network loss, near-cap behavior and login-idle checks pass; report actual latency and cost |
| 5. Enclosed-body acceptance | Repeat acoustic tuning after wood rings and speaker drum are built | Quiet voice, typing/fan noise, playback echo, overlap and quiet expiry work in the final enclosure at normal and high volumes |
| Later, separate scope | Useful local tools, bounded web lookup, local wake word, authenticated aux bots | Add only with the required permissions, cost policy and hardware availability |

Keep implementation PRs small, with the working PR #8 baseline as rollback.
Open subsequent work as draft; the instruction to merge #8 does not authorize
merging future PRs. Documentation must distinguish automated, synthetic-audio and
physical checks. No new dependency installation or administrator step is assumed.

Test at the actual desk: greeting, a factual question, a multi-step explanation,
follow-up, "wait, actually…", "mm-hmm", a two-second pause, low voice, fan/typing
noise, speaker echo, explicit remember/forget, quiet expiry and resumed topic.
Use scripted nonpersonal examples for repeatable model comparison. Automated
coverage includes duplicate/out-of-order events, task replacement, incomplete
responses, missing transcripts, denied permission, network loss, accounting
uncertainty, midnight rollover, restart and zero remaining allowance.

Measure end of user speech → first useful spoken answer, interruption → silence,
backend completion, face frame timing, task success and total cost per successful
task. Initial targets to validate, not promised results: visible tap feedback
within 100 ms, yielding within 500 ms, median short useful reply within two seconds
and 95th percentile within four seconds. Report backend-heavy answers separately;
an acknowledgment does not count as the answer. Face animation must remain smooth.

### Memory hub: approved scope and access design

**Robot Memory** is a dedicated page at `/memory`, with its own navigation and
direct entry point from the robot app. On the Yoga it is reached at
`http://127.0.0.1:3000/memory`. The database will be
`%LOCALAPPDATA%\WoodenRobot\memory\memory.sqlite3`, outside the repository.
The installed Node 24.18.0 includes SQLite; a local in-memory probe confirmed it,
so this storage choice does not require another package or database service.

Phone access with secure sign-in is part of v1, not a later enhancement. Select
and document the HTTPS/identity path before exposing the app beyond loopback.
Preserve pairing, origin checks, revocation and server-only keys; never open a
plain LAN HTTP port as a shortcut. Any missing software and administrator steps
must be explained before installation. Desktop and phone access use the same
database and changes; there is no second phone copy or cloud memory store.

Access route selected by Jason after checking this PC: Tailscale is already
installed, running and signed into an existing private network; Serve is not
configured. Use private HTTPS Serve, with the phone signed into that network, an explicit owner
identity allowlist, and a Secure/HttpOnly app session. Validate the exact trusted
HTTPS origin and owner identity on every protected request, retain CSRF checks
and revocation, and keep the kiosk's localhost access separate. Never send the
reusable hub pairing secret to the phone or enable public Funnel. The current
app only accepts localhost HTTP, so proxy and authentication tests must precede
enabling Serve. Jason approved this route; implementation and access verification
must precede activation.
[Private HTTPS and identity](https://tailscale.com/docs/features/tailscale-serve),
[phone setup](https://tailscale.com/docs/install/ios)

The page lists the robot's saved household facts with exact wording, source,
confirmation date, search, add, edit and delete. Distinguish facts from editable
personality instructions and temporary context. This is the hub for household
information the robot stores, not a claim to enumerate a model's training data.
Room confirmations must not silently attribute first-person statements to Jason.
The shared-room visibility policy must be explicit before private facts are used
in a conversation with an unidentified speaker.

### Selective mem0 import: feasibility researched, access not verified

Keep Jason's existing mem0 separate. The proposed import only reads a selected
scope and copies individually chosen memories into the robot database, after
showing the exact text and confirmation. No automatic polling, background sync,
write-back, upstream edits or deletions. A copied fact has its own local identity.

Mem0's documented paginated read API returns stable IDs, exact memory text and
timestamps; single-record reads expose additional provenance. That makes a picker
and one-way copy technically practical. Record source `mem0`, source record ID,
source update time and copy time. Re-fetch a selected record before confirmation
if it changed; prevent duplicate accidental imports without replacing local edits.
Prefer these raw reads to a schema-transforming export job, which could alter the
wording or obscure per-record provenance.
[List API](https://docs.mem0.ai/api-reference/memory/get-memories),
[record API](https://docs.mem0.ai/api-reference/memory/get-memory),
[export behavior](https://docs.mem0.ai/platform/features/memory-export)

The existing Codex mem0 connection could not complete a one-record read. Jason
reported OAuth `invalid_request` with a client registration not found. No memory
was copied or changed, and this is not evidence that his underlying data is lost.
The robot cannot inherit Codex's connector credentials. A direct read integration
needs its own server-only mem0 credential and explicit source scope, or a reviewed
raw export with IDs. Research supports feasibility, not yet an operational account
connection or a commitment to a particular authentication route. Confirm whether
the existing store is Mem0 Platform, an OpenMemory integration or a self-hosted
store; a newly created Platform key is not proof it reaches that same data.

### Research gate before every increment

Before implementation, check current primary documentation/research, give Jason a
brief cited finding, compare it with the existing plan, then record the choice and
acceptance checks. Refresh relevant sources at the start of later increments;
this first research pass is not a permanent substitute.

- **Face/capture:** W3C distinguishes capture from permission, and WCAG calls for
  cues beyond color plus reduced-motion support. Improvement over the old plan:
  capture status starts before provider setup and never disappears during speech;
  expressions follow actual sound. [Capture](https://www.w3.org/TR/mediacapture-streams/#privacy-indicator-requirements),
  [color](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html),
  [motion](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html)
- **Turn-taking/reasoning:** Live is full duplex; a commentary acknowledgment is
  context delivery, not speech completion. Prompted yielding is not precise
  playback control. Improvement: track capture, playback and bounded task state
  independently, reject superseded results and measure interruption on the desk.
  [Delegation](https://developers.openai.com/api/docs/guides/live-delegation),
  [prompting](https://developers.openai.com/api/docs/guides/live-prompting)
- **Memory:** current guidance emphasizes source tracking, isolation, review and
  treating retrieved content as data. Improvement: confirmation happens before a
  write, the dedicated hub owns all local copies, and deletion clears active
  context as well as rows. Room speech is not identity authentication.
  [OWASP memory](https://genai.owasp.org/agentic-applications-2026/asi06-memory-context-poisoning/),
  [agent guidance](https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html)

After the wooden body is assembled, repeat noise-floor, echo, quiet-timeout and
interruption tests with the microphones behind the actual rings and the speaker
inside the drum. Save settings/results separately from the open-desk baseline.
Passing tests before assembly does not establish acceptance after enclosure.
