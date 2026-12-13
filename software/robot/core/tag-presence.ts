export type TagEvent = { type: "tag"; tag: string | null };

// A scan is evidence, not a command. A transport failure is never a blank scan.
// UID identifies a mode only. It cannot authenticate anyone or grant permissions.
export class TagPresence {
  private confirmed: string | null = null;
  private candidate: string | null = null;
  private matches = 0;
  private readonly emit: (event: TagEvent) => void;

  constructor(emit: (event: TagEvent) => void) {
    this.emit = emit;
  }

  get current() {
    return this.confirmed;
  }

  // A running activity tolerates a missed scan. Linking a sticker does not.
  get linkable() {
    return (
      this.confirmed !== null &&
      this.candidate === this.confirmed &&
      this.matches >= 2
    );
  }

  disconnect() {
    this.candidate = null;
    this.matches = 0;
  }

  sample(uid: string | null) {
    if (
      uid !== null &&
      (typeof uid !== "string" ||
        ![8, 14, 20].includes(uid.length) ||
        /[^0-9A-F]/.test(uid))
    ) {
      this.disconnect();
      throw new Error("Expected an uppercase Type A UID or verified absence.");
    }
    this.matches = this.candidate === uid ? Math.min(3, this.matches + 1) : 1;
    this.candidate = uid;
    if (uid === this.confirmed || this.matches < (uid === null ? 3 : 2)) return;
    this.confirmed = uid;
    this.emit({ type: "tag", tag: uid });
  }
}
