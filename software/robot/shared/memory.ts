export interface MemoryRecord {
  id: string;
  content: string;
  source: { kind: "owner_app"; label: "Owner app" };
  createdAt: string;
  updatedAt: string;
  revision: number;
}

export type MemoryOperation = "add" | "edit" | "delete";
export type MemoryProposalInput =
  | { operation: "add"; content: string }
  | { operation: "edit"; id: string; expectedRevision: number; content: string }
  | { operation: "delete"; id: string; expectedRevision: number };

export interface MemoryProposal {
  id: string;
  operation: MemoryOperation;
  memoryId: string;
  expectedRevision?: number;
  before: MemoryRecord | null;
  afterContent: string | null;
  expiresAt: number;
  fingerprint: string;
}

export interface MemoryConfirmation {
  proposalId: string;
  fingerprint: string;
  confirmed: true;
}

export interface MemoryCommit {
  operation: MemoryOperation;
  memoryId: string;
  memory: MemoryRecord | null;
  revision: number;
}

export interface MemoryContext {
  revision: number;
  memories: MemoryRecord[];
}

export interface MemoryPage {
  memories: MemoryRecord[];
  total: number;
  offset: number;
  nextOffset: number | null;
  revision: number;
}
