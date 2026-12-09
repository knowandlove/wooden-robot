export type CaptureState = "off" | "requesting" | "live" | "unknown";
export interface VoiceLevels {
  inputLevel: number;
  outputLevel: number;
}
export interface CaptureStatus extends VoiceLevels {
  enabled: boolean;
  capture: CaptureState;
  ready: boolean;
  updatedAt: number;
  ownerClearedAt?: number;
}
export interface CaptureReport extends VoiceLevels {
  clientId: string;
  sequence: number;
  state: Exclude<CaptureState, "unknown">;
  ready: boolean;
}
