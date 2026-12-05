# Bounded reasoning behind the voice

This increment lets GPT-Live hand a text question to a small worker on the Yoga
and receive its answer without ending the voice session. It does not add tools,
web search, device actions, saved memory, or conversation continuity after a
session ends. The microphone remains tap-to-start. The 20-minute voice cap,
30-second quiet policy, heartbeat watchdog and hard session deadline remain.

## Use the existing project and key

Reasoning is **disabled by default**. No deployment or paid test is part of this
change. Jason chose the existing shared OpenAI project and scoutbot key for both
voice and reasoning. Keep the key in the existing private
`%LOCALAPPDATA%\WoodenRobot\voice.env`; no replacement key or separate project is
required. These settings control reasoning:

```dotenv
ROBOT_REASONING_ENABLED=false
ROBOT_REASONING_DAILY_DOLLARS=0.25
ROBOT_REASONING_DAILY_ATTEMPTS=50
```

Change `ROBOT_REASONING_ENABLED` to `true` when enabling the reviewed implementation.
The existing voice key is also used for reasoning. The app reads these values
on admission and status updates; never paste a key into chat or Git. The billing
day uses `ROBOT_VOICE_TIMEZONE`, normally `America/Phoenix`.

The additional $0.25 daily allowance is separate from voice minutes. The
50-attempt ceiling is another limit, not a spending target. No admin API key is
needed. Leave the shared project's billing settings unchanged; a project or key
limit there would also apply to other work using it. The robot's application
guards cover its own calls and are not a guaranteed invoice ceiling.
[OpenAI spend limits](https://developers.openai.com/api/docs/guides/spend-limits)

## Research checked before implementation — 4 December 2026

OpenAI recommends client delegation when an application needs to choose context,
review results, or control execution budgets. Native Responses delegation would
do less work in our server, but the approved Yoga worker gives us admission and
cancellation control. Delegation metadata has an ID and timeline position, not
the person's question. We assemble bounded transcript context in RAM.
[Delegation guide](https://developers.openai.com/api/docs/guides/live-delegation)

The worker preserves transcript fragments and deduplicates event IDs. Live has
no transcript-done event. A short settling interval is a practical scheduling
heuristic, never proof that a person finished speaking. New substantive speech
cancels an older request; a small English backchannel list does not. New
delegations supersede older work. Live's prompt asks for a new delegation when a
correction changes the task. Missing input or oversized context gets a request
for a fresh tap and one short question, with no paid request. This heuristic still needs physical testing
for pauses, overlapping speech, accents, corrections, and other languages.
[Live events](https://developers.openai.com/api/reference/resources/live/primary-websocket)

The answer returns through `session.commentary.append`, carrying the original
`delegation_id` and a unique client event ID. A matching
`session.commentary.appended.client_event_id` confirms context injection, not
speech completion. Missing/rejected acknowledgments are reported without
resending the answer. The implementation sends at most 480 UTF-8 bytes per
commentary, below the 500-token text limit for byte-level tokenization. Overlong
answers are rejected instead of being cut into misleading fragments.
[Context delivery](https://developers.openai.com/api/docs/guides/live-conversations)

Live and backend prompts have separate jobs. Live receives explicit backchannel,
interruption, and delegation policies. Backend instructions handle imperfect
transcripts, short answers, and the absence of tools or durable memory. Neither
model can authorize an action that the application has not implemented.
[Prompting guide](https://developers.openai.com/api/docs/guides/live-prompting)

## Request and cost bounds

The initial model is `gpt-6-luna`, low reasoning effort, Standard service tier
(`service_tier: "default"`). Each delegation permits one foreground streaming
Responses request, with no tools, no automatic retries, no stored conversation,
and a 25-second total work deadline. The output limit is 2,048 tokens including
reasoning. Incomplete responses still cost money and are never announced as a
completed answer. This deliberately small allowance needs later quality testing;
it is not a general recommendation for complex reasoning tasks.
[Responses schema](https://developers.openai.com/api/reference/resources/responses/methods/create),
[Reasoning limits](https://developers.openai.com/api/docs/guides/reasoning)

For this text-only request, admission counts the UTF-8 bytes of the complete
serialized transcript plus fixed backend instructions, then adds 1,024 tokens
of framing headroom. The resulting bound must not exceed 6,000. All retained
context must fit: the worker never drops role segments to make room, because an
assistant backchannel may split one user request across several segments. Missing
or excessive input stops old work; starting a fresh conversation clears that
uncertainty. This conservative limit can require a new tap during a long dialogue.
Byte-pair encoding starts from bytes and merges them; a byte count is a
conservative plain-text bound. The framing reserve is an application assumption,
not a published guarantee of Luna's internal formatting. Returned usage is
validated; an unexpected input/output count, model, tier or cost disables further
reasoning and retains the reservation for review.
[OpenAI's byte-pair implementation](https://github.com/openai/tiktoken/blob/main/tiktoken/_educational.py)

OpenAI's input-token endpoint can provide exact formatted counts. We do not call
it in this increment: its pricing was not explicit in the inspected docs, and
an extra network request would add latency. We do not claim that endpoint is
free or that the local guard guarantees an invoice ceiling.
[Token-counting guide](https://developers.openai.com/api/docs/guides/token-counting)

Verified Standard prices per million tokens:

| Kind | USD |
| --- | ---: |
| Ordinary input | 0.10 |
| Cached input | 0.01 |
| Cache writes | 0.125 |
| Output, including reasoning | 0.50 |

At the token bounds, the maximum under these prices is $0.001774. Reserve
**$0.002 before sending**. Cache writes replace the ordinary input rate; they
are not an extra charge on top. Missing cache-write details use the higher rate.
The ledger stores the price version used for each reservation. Recheck prices
before changing the model or enabling a different service tier; neither can
silently escalate here.
[Luna model and pricing](https://developers.openai.com/api/docs/models/gpt-6-luna),
[Cache accounting](https://developers.openai.com/api/docs/guides/prompt-caching)

## Cancellation, privacy and recovery

Closing a foreground Responses connection cancels generation. Mute, end, revoke,
session closure, deadline, configuration disable, and superseding input abort the
request. Old results cannot enter a newer task or session. We do not call the
background-only cancel endpoint.
[Cancellation guidance](https://developers.openai.com/api/docs/guides/background)

Quiet closure is deferred only while bounded work or delivery is pending. The
hard session deadline and missing-heartbeat watchdog still win. Completion gives
playback a fresh quiet period. `reasoning.working` means an actual admitted
generation is running; delivery acknowledgement and audible playback are
separate. The face uses that field, not a gap in microphone input, for thinking.

`reasoning-usage.json` sits in the existing private robot data directory outside
Git. Atomic, flushed writes reserve money before requests. Terminal usage settles
each reservation once. Canceled requests without final usage, network failures,
or restart retain the full reservation; unknown money is also withheld on later
days. Other requests can use the remaining allowance. Do not delete or edit the
ledger to reset it: reconcile the recorded robot request IDs against the shared
project's usage first. A corrupt ledger, mismatched ID, or usage beyond validated bounds
fails closed. A request crossing midnight is charged conservatively on both days.

The ledger contains IDs, counts, dates and prices only. Keys, transcripts,
instructions, answers, and private model reasoning are not logged or persisted.
Session end clears the application's transcript context. `store: false` does not
promise zero provider retention.
[API data controls](https://developers.openai.com/api/docs/guides/your-data)

## Verification

Tests use temporary dummy settings, mocked provider streams, and a browser that
blocks external requests. They cover admission, cache costs, incomplete results,
duplicate events, cancellation races, stale results, ACK loss, quiet versus hard
deadlines, midnight, restart, corruption, Unicode bounds, and inactive startup.
No real voice/reasoning calls or physical conversation quality claims were made.
