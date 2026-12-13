import { isDeepStrictEqual } from "node:util";
import type { Snapshot } from "../shared/types";
import type { TagEvent } from "./tag-presence";
import type { Robot } from "./robot";
import { nfcTag, object } from "./persistence";
type Status = "connecting" | "online" | "offline";
type StartReader = (
  deviceId: string,
  onTag: (event: TagEvent) => void,
  onStatus: (state: Status) => void,
  confirmSlot: (linkable: boolean) => void,
) => () => void;

function context(s: Snapshot) {
  return {
    tag: s.devices.nfc.tag,
    card: s.cartridges.find((c) => c.id === s.activeCartridge),
  };
}

// One owner of the physical slot. A UID can select an owner-authored preset.
// It cannot authorize a session, start the microphone or supply executable text.
export function cartridgeStation(
  robot: Robot,
  env: Readonly<Record<string, string | undefined>>,
  startReader: StartReader,
  endVoice: () => void,
) {
  const device = env.ROBOT_NFC_DEVICE_ID?.trim();
  let closed = false;
  let validUntil = 0;
  let previous = context(robot.snapshot());
  const changed = (s: Snapshot) => {
    const next = context(s);
    if (!isDeepStrictEqual(previous, next)) {
      previous = next;
      endVoice();
    }
  };
  robot.on("snapshot", changed);
  let release: (() => void) | undefined;
  if (device) {
    const status = (state: Status) => {
      if (closed) return;
      // Transport loss is not a positive removal read. Retire stale mode
      // privileges and require a newly confirmed scan on the next connection.
      validUntil = 0;
      robot.setNfcStatus(state);
      if (state !== "online")
        robot.handleHardwareInput({ type: "tag", tag: null });
    };
    if (env.ROBOT_LOCAL_TOKEN && env.ROBOT_LOOPBACK_BOUND === "1") {
      status("connecting");
      try {
        release = startReader(
          device,
          (event) => {
            if (!closed && robot.hardware.devices.nfc.status === "online")
              robot.handleHardwareInput(event);
          },
          status,
          (valid) => {
            if (closed || robot.hardware.devices.nfc.status !== "online")
              return;
            validUntil = valid ? performance.now() + 1500 : 0;
            robot.setNfcStatus("online", valid);
          },
        );
      } catch {
        status("offline");
      }
    } else status("offline");
  }
  return {
    command(command: Record<string, unknown>) {
      if (device && ["insert", "eject", "hub"].includes(String(command.type)))
        throw new Error(
          "Use the physical cartridge slot while the reader is configured.",
        );
      return robot.command(command);
    },
    save(raw: unknown) {
      const input = object(raw);
      if (device) {
        const snapshot = robot.snapshot();
        const known = snapshot.cartridges.find((c) => c.id === input.id);
        if (
          input.id !== undefined &&
          (!known || input.originalTag !== known.tag)
        )
          throw new Error("The saved link changed. Reopen the editor.");
        const uid = snapshot.devices.nfc.tag;
        if (
          known?.tag !== nfcTag(input.tag) ||
          input.observedTag !== undefined
        ) {
          if (
            !uid ||
            !snapshot.devices.nfc.linkable ||
            performance.now() >= validUntil ||
            snapshot.devices.nfc.status !== "online" ||
            input.observedTag !== uid ||
            nfcTag(input.tag) !== uid
          )
            throw new Error(
              "The cartridge changed. Insert it again before linking.",
            );
        }
      } else if (
        input.observedTag !== undefined ||
        input.originalTag !== undefined
      )
        throw new Error("Reader no longer configured. Reopen the editor.");
      return robot.saveCartridge(input);
    },
    close() {
      if (closed) return;
      closed = true;
      robot.off("snapshot", changed);
      release?.();
    },
  };
}
