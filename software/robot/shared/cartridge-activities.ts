// Owner-selected activities run locally. Importing this module opens no media.
export const TABLE_QUESTIONS: readonly string[] = [
  "What tiny part of today would you put on repeat?",
  "If our house had a secret room, what would you build in it?",
  "Whose job would you like to try for a day?",
  "What song should play when you walk into a room?",
  "What would you teach a robot on its first day here?",
  "What made you laugh when you really shouldn't have?",
  "Which ordinary thing would you like to be world-class at?",
  "What’s one thing we should do together before next Sunday?",
];

// Window Seat, an original four-bar loop. Keep one short scheduling window
// so a blocked UI or hidden screen never accumulates a backlog of notes.
const chords = [
  [50, 57, 61, 66, 69],
  [47, 54, 57, 62, 66],
  [43, 50, 59, 62, 69],
  [45, 52, 55, 59, 64],
];
const tune = [
  78, 0, 76, 74, 0, 69, 0, 73, 74, 0, 78, 81, 0, 78, 76, 0, 71, 0, 74, 76, 0,
  78, 0, 81, 76, 0, 73, 69, 71, 0, 73, 0,
];

export function playLoop(
  volume: number,
  create: () => AudioContext = () => new AudioContext(),
) {
  const ctx = create();
  const master = ctx.createGain();
  master.connect(ctx.destination);
  const gain = (v: number) =>
    Number.isFinite(v) ? Math.max(0, Math.min(0.7, v)) : 0;
  master.gain.value = gain(volume);
  let stopped = false;
  let timer: ReturnType<typeof setInterval> | undefined;

  function note(
    n: number,
    t: number,
    len: number,
    level: number,
    shape: OscillatorType = "sine",
  ) {
    const osc = ctx.createOscillator(),
      g = ctx.createGain();
    osc.type = shape;
    osc.frequency.value = 440 * 2 ** ((n - 69) / 12);
    g.gain.setValueAtTime(0.00001, t);
    g.gain.exponentialRampToValueAtTime(level, t + 0.012);
    g.gain.exponentialRampToValueAtTime(0.00001, t + len);
    osc.connect(g);
    g.connect(master);
    osc.start(t);
    osc.stop(t + len + 0.02);
  }
  let i = 0,
    next = 0;
  function schedule() {
    if (stopped) return;
    if (next < ctx.currentTime) next = ctx.currentTime + 0.02;
    while (next < ctx.currentTime + 0.15) {
      const chord = chords[Math.floor(i / 8)],
        slot = i % 8;
      if (slot === 0 || slot === 4) note(chord[0] - 12, next, 1.35, 0.3);
      if ([0, 3, 6].includes(slot))
        chord
          .slice(1)
          .forEach((n, k) => note(n, next + k * 0.018, 1.3, 0.078, "triangle"));
      if (tune[i]) note(tune[i], next, 0.92, 0.14);
      i = (i + 1) % 32;
      next += 30 / 82;
    }
  }
  function stop() {
    if (stopped) return;
    stopped = true;
    clearInterval(timer);
    master.disconnect();
    if (ctx.state !== "closed") void ctx.close().catch(() => {});
  }
  const ready = (async () => {
    try {
      await ctx.resume();
      if (stopped) return;
      if (ctx.state !== "running") throw new Error("Audio unavailable.");
      next = ctx.currentTime + 0.04;
      schedule();
      timer = setInterval(schedule, 55);
    } catch (error) {
      stop();
      throw error;
    }
  })();
  return {
    stop,
    ready,
    setVolume(v: number) {
      if (!stopped) master.gain.setTargetAtTime(gain(v), ctx.currentTime, 0.02);
    },
  };
}
