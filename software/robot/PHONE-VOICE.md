# Talk through your phone

`/talk` uses the phone's microphone and speaker. It reuses the hub's existing
GPT-Live session service, project/key and shared limits. The key stays on the
Yoga. Nothing opens a microphone or provider session just because this page is
open or signed in.

## Research and the change from the face-only plan

Checked 4 December 2026, before implementation:

- Mobile pages may be frozen or discarded without an unload event. Chrome
  recommends treating hidden as the session end and closing WebRTC connections
  before freezing. The previous face hook stopped audio on hiding but could wait
  up to five seconds before closing its peer. Hidden, freeze and pagehide now
  release local media immediately, independently of server closure.
  [Chrome page lifecycle guidance](https://developer.chrome.com/docs/web-platform/page-lifecycle-api)
- iOS Safari can interrupt an AudioContext when the user switches apps or locks
  the screen. The hook now handles `statechange`, including interrupted/suspended
  audio, directly instead of depending on a polling timer that might freeze.
  Input-track interruption also ends the conversation. Recovery requires a fresh
  Start gesture; it never resumes microphone capture by itself.
  [MDN audio state](https://developer.mozilla.org/en-US/docs/Web/API/BaseAudioContext/state),
  [MDN microphone-track interruption](https://developer.mozilla.org/en-US/docs/Web/API/MediaStreamTrack/mute_event)
- Microphone access needs a secure context and permission. The existing private
  Tailscale HTTPS route supplies the phone origin and approved owner identity;
  loopback listeners and the signed app cookie remain unchanged.
  [MDN getUserMedia](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia),
  [Tailscale Serve](https://tailscale.com/docs/features/tailscale-serve)
- A screen wake lock can keep a visible conversation awake, but the browser or
  power policy can refuse or release it. `/talk` requests one only while connecting
  or talking and releases it when the conversation ends or the page leaves view.
  The physical kiosk's existing always-visible screen policy is unchanged.
  [MDN screen wake lock](https://developer.mozilla.org/en-US/docs/Web/API/Screen_Wake_Lock_API)

## Open it

1. Use the approved private HTTPS setup in [Robot Memory](MEMORY.md). Connect
   Tailscale on the phone with the approved owner account.
2. Open the robot's private HTTPS address followed by `/talk` in a normal browser
   tab. Select **Sign in to robot** if prompted. Do not use a public tunnel or a
   plain LAN HTTP address.
3. Read the audio notice, tap **Start talking**, and allow microphone access.
   Replies play through this device's current speaker or headset routing.
4. Tap **End** when finished. Keep the page visible while talking. Switching apps,
   locking the screen or an audio interruption ends this conversation; returning
   to the page does not restart it. If a browser permission prompt is unresolved,
   dismiss it to finish stopping. A late grant is stopped before an OFF report.

The persistent microphone indicator describes capture owned by this page. A separate
indicator shows reports across all robot voice pages, including unknown reports
from a vanished page. **MIC OFF here does not assert that another page's microphone
is off.** The animated face uses the same measured listening/speaking state and
actual reasoning-work state as the physical display.

Only one conversation can use the hub's voice session at a time. The existing
30-second quiet timeout, five-minute session maximum and adjustable 20-minute
daily allowance are shared with the physical face. The hub retains its
15-second missing-heartbeat watchdog and conservative unresolved-session
accounting. Closing local WebRTC does not settle a bill or release a reservation;
the server still needs confirmed provider closure. An abruptly killed phone or
lost network can therefore take longer to reconcile. These are app guards, not
an account-wide spending limit.

Robot controls' microphone mute also ends phone voice. App sign-out requests an
app-wide voice stop, including a conversation on the physical face. The phone's
OS controls its audio route; this page does not force loudspeaker, Bluetooth, or
earpiece selection. Voice memory and mem0 import remain unconnected.

## Verification boundary

Automated tests use fake microphones/provider responses, temporary ports and
synthetic WebRTC audio. They exercise sign-in, explicit start, no idle capture,
visible microphone status, wake-lock cleanup, interrupted/hidden/frozen pages,
late permission, and fresh-tap-only recovery. A phone-sized desktop browser
check is not proof of real iPhone or Android audio behavior.

The draft passed production build/TypeScript checks, all ten phone browser
scenarios, the existing 14 face voice scenarios, synthetic WebRTC playback in
Edge and Chrome, and both local/private-owner access integration suites. The
390×844 idle, speaking and signed-out permission screens were visually checked;
the sign-in button also passes a computed text contrast check. No real microphone
or provider request was used in those checks.

Before claiming physical phone acceptance, verify on the actual phone: sign-in,
first microphone permission, one audible reply, MIC LIVE during listening and
speaking, End, app switch/lock/interruption, permission refusal, return without
automatic capture, and another explicit Start. Confirm the hub becomes idle and
retains its remaining allowance after each stop. Avoid repeated paid trials while
diagnosing a problem; use the local fixtures first.
