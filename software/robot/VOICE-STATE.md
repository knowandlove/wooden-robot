# Voice state: microphone truth and expressive eyes

This increment keeps the Yoga's 1024×600 face upright and pure black. It changes
how current voice activity is presented; it does not add memory, a reasoning
worker, wake-word capture, or another paid service.

## What the face and controls mean

| Indicator | Meaning |
|---|---|
| **MIC LIVE** | At least one robot face owns a live microphone stream. This remains visible while connecting, listening, and speaking, including overlapping input/output. |
| **MIC OFF** | The capture registry has no unresolved capture attempt. On release, the owning face stops its tracks before reporting off. |
| **MIC PERMISSION** | A face registered its attempt and is waiting for microphone permission/setup. No provider session has been created for that attempt yet. |
| **MIC STATUS UNKNOWN** | Capture reports are missing, stale, unavailable, or unresolved after a core restart. It does not mean capture is off. |

The physical face immediately uses its own acquired tracks for **MIC LIVE**;
the controls receive a shared status from the core. Reports arrive every second
and become stale after five seconds. A second page reporting off cannot erase
another page's live or unresolved capture. The controls never open their own mic.
The indicator uses text and a microphone icon as well as color, and never pulses
or disappears with the eye animation.

Listening eyes grow slightly with measured microphone energy. Speaking eyes and
the small bars follow measured playback energy, with short attack/release smoothing.
Input remains visible during overlapping speech. These are sound-level indicators,
not speech recognition or proof that the model understood a sentence. Reduced-motion
mode retains distinct static shapes and the microphone indicator.

Silence alone no longer shows **thinking**. GPT-Live is full duplex; a pause in
microphone energy does not establish a backend reasoning state. The typed simulator
still demonstrates its explicit listening/thinking/speaking states, and its controls
are labeled as simulation. Live voice state is labeled separately in the preview.

## Failure and privacy behavior

Capture setup must register successfully before the browser requests a microphone.
Creating a provider session requires a fresh live-capture report. A lost capture
report connection ends the local conversation; existing provider watchdogs remain.
Permission rejection, late permission after cancellation, mute, page hiding, and
normal stop all release local tracks. A canceled permission prompt remains pending
until the browser's microphone promise settles; a late grant is stopped before off
is reported. Another attempt cannot start while that prompt is unresolved.
No new session starts without another tap.
The existing 30-second quiet timeout, 5-minute session reservation, and daily minutes
guard are unchanged.

Only unresolved attempt IDs, sequence numbers, lifecycle states, owner-cleared
attempt IDs, and the last owner-reset time are saved in
`data/capture-state.json` under `ROBOT_DATA_DIR` (normally
`%LOCALAPPDATA%\WoodenRobot\data` on the Yoga). Audio levels remain in memory;
no recordings, transcripts, credentials, or device IDs enter this file.
An interrupted attempt remains **unknown** after its tab has disappeared or after
a restart. To recover, close all robot voice pages, check **All robot voice pages
are closed** in the paired controls, and select **Reset stale reports**. This uses
the owner's confirmation; it cannot stop or inspect an unknown microphone. The
server refuses while any requesting/live report is fresh, clears only stale
attempts, and durably rejects late reports from cleared IDs. The UI records that
the owner cleared the lost reports. A damaged ledger cannot be reset through this
action; preserve it for diagnosis. Paid usage ledgers are never changed by it.

## Research checked before implementation

- [W3C Media Capture privacy indicators](https://www.w3.org/TR/mediacapture-streams/#privacy-indicator-requirements)
  distinguishes permission from active capture. The app's persistent indicator
  follows that distinction and supplements the browser's own privacy indicator.
- [OpenAI GPT-Live conversations](https://developers.openai.com/api/docs/guides/live-conversations)
  describes concurrent input/output. The UI therefore keeps microphone capture
  separate from playback and does not infer thinking from local silence.
- [WCAG use of color](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html)
  and [animation from interactions](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html)
  support redundant text/icon cues and reduced-motion behavior.

Compared with the earlier roadmap, this delivers capture truth and audio-driven
expression first. The stacked [reasoning increment](REASONING.md) adds a thinking
expression from the worker's actual `reasoning.working` status. Microphone capture
remains an independent indicator throughout thinking, delivery, and playback.
The helper is disabled until explicitly configured; gaps in speech never
manufacture thinking.

## Verification and physical acceptance

Automated coverage exercises initial permission, setup before provider creation,
input/output overlap, quiet timeout, stop/mute/failure cleanup, late permission,
multiple clients, reordered updates, stale and corrupted ledgers, restart recovery,
dashboard uncertainty, and authenticated access. The real-browser playback test
uses synthetic local WebRTC tones and the actual face hook, with no real microphone
or provider. The Chromium muted audio-element playback driver is retained.

On the Yoga, isolated headless Edge at 1024×600 measured approximately 60.04 FPS
before and after in six scenes: idle, capture-ready, input, output, overlap, and
quiet. Frame interval p95 was 16.8–16.9 ms before and 16.9 ms after; animation
callback p95 was 0.2–0.6 ms before and 0.5–0.7 ms after. These are browser timings,
not a claim that the physical display or real conversation was tested.
`VOICE_MEASURE_DIR` with `test:voice-browser` saves the six PNGs and `timings.json`.

Physical acceptance remains pending after review and deployment:

1. On the 7-inch panel, confirm the steady **MIC LIVE** text is unmistakable at
   normal viewing distance throughout setup, listening, reply, and interruption.
2. Speak, pause, and speak over a reply; check the eyes respond smoothly and the
   microphone indicator remains visible. Check reduced-motion mode as well.
3. Tap to stop and mute from controls; confirm browser capture ends. In a separate
   controlled disconnect, confirm the controls show unknown rather than off.
4. Confirm the background still blends into the screen's unlit black band.

This increment has not restarted the production kiosk or made a paid voice call.
