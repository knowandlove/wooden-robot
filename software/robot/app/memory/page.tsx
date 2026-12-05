"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import OwnerAccess from "../../components/OwnerAccess";
import { useLocalAccess } from "../../components/useLocalAccess";
import type {
  MemoryRecord,
  MemoryProposal,
  MemoryProposalInput,
  MemoryPage as StoredPage,
} from "../../shared/memory";
import "./memory.css";

export default function MemoryPage() {
  const access = useLocalAccess();
  const [memories, setMemories] = useState<MemoryRecord[]>([]);
  const [available, setAvailable] = useState<boolean | null>(null);
  const [query, setQuery] = useState("");
  const [content, setContent] = useState("");
  const [editing, setEditing] = useState<MemoryRecord | null>(null);
  const [proposal, setProposal] = useState<MemoryProposal | null>(null);
  const [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(false);
  const [staleDraft, setStaleDraft] = useState(false);
  const [nextOffset, setNextOffset] = useState<number | null>(null);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const textarea = useRef<HTMLTextAreaElement>(null);
  const readSequence = useRef(0);
  const pageRevision = useRef(0);
  const currentView = useRef({
    editing,
    proposal,
    query,
    busy,
    content,
    version: access.version,
  });
  currentView.current = {
    editing,
    proposal,
    query,
    busy,
    content,
    version: access.version,
  };
  const isCurrent = access.isCurrent;
  const invalidate = access.invalidate;
  const callMemory = useCallback(
    async (path: string, started: number, init?: RequestInit) => {
      const response = await fetch(path, {
        ...init,
        cache: "no-store",
        signal: AbortSignal.timeout(10000),
      });
      const result = await response.json();
      if (
        (response.status === 401 || response.status === 403) &&
        isCurrent(started)
      )
        invalidate();
      if (!response.ok) {
        const failure = new Error(
          result.error || "Memory is unavailable.",
        ) as Error & { status: number };
        failure.status = response.status;
        throw failure;
      }
      return result;
    },
    [invalidate, isCurrent],
  );
  const fetchMemories = useCallback(
    async function load(search: string, offset = 0) {
      const started = currentView.current.version;
      if (!isCurrent(started)) return;
      const sequence = ++readSequence.current;
      setLoading(true);
      try {
        const params = new URLSearchParams({
          query: search,
          offset: String(offset),
        });
        if (offset) params.set("revision", String(pageRevision.current));
        const result = (await callMemory(
          "/api/memory?" + params,
          started,
        )) as StoredPage;
        if (!isCurrent(started) || sequence !== readSequence.current) return;
        setMemories((previous) =>
          offset ? [...previous, ...result.memories] : result.memories,
        );
        setNextOffset(result.nextOffset);
        setTotal(result.total);
        pageRevision.current = result.revision;
        setAvailable(true);
        setError("");
      } catch (failure) {
        if (!isCurrent(started) || sequence !== readSequence.current) return;
        if (offset && (failure as { status?: number }).status === 409) {
          setNotice("Saved memories changed. The list has been refreshed.");
          await load(search);
        } else {
          setMemories([]);
          setNextOffset(null);
          setError(
            failure instanceof Error
              ? failure.message
              : "Memory could not be loaded.",
          );
        }
      } finally {
        if (isCurrent(started) && sequence === readSequence.current)
          setLoading(false);
      }
    },
    [callMemory, isCurrent],
  );
  useEffect(() => {
    readSequence.current++;
    if (!access.ready || !access.authenticated) {
      setMemories([]);
      setProposal(null);
      setEditing(null);
      setContent("");
      setQuery("");
      setAvailable(null);
      setBusy(false);
      setLoading(false);
      setStaleDraft(false);
      setNextOffset(null);
      setTotal(0);
      setError("");
      setNotice("");
      pageRevision.current = 0;
      return;
    }
    let alive = true;
    const started = access.version;
    void callMemory("/api/memory/status", started)
      .then((result) => {
        if (alive && isCurrent(started))
          setAvailable(result.available === true);
      })
      .catch(() => {
        if (alive && isCurrent(started)) setAvailable(false);
      });
    return () => {
      alive = false;
    };
  }, [
    access.ready,
    access.authenticated,
    access.version,
    callMemory,
    isCurrent,
  ]);
  useEffect(() => {
    if (!access.authenticated || available !== true) return;
    readSequence.current++;
    const timer = setTimeout(() => void fetchMemories(query), 200);
    return () => clearTimeout(timer);
  }, [access.authenticated, available, query, fetchMemories]);
  useEffect(() => {
    if (!access.authenticated || available !== true) return;
    let stopped = false,
      pending = false;
    const refresh = async () => {
      const view = currentView.current;
      const started = view.version;
      if (pending || view.busy || !isCurrent(started)) return;
      pending = true;
      try {
        const result = await callMemory("/api/memory/revision", started);
        if (
          stopped ||
          !isCurrent(started) ||
          result.revision === pageRevision.current
        )
          return;
        const snapshots = [view.editing, view.proposal?.before].filter(
          (v): v is MemoryRecord => !!v,
        );
        for (const snapshot of snapshots) {
          const latest = await callMemory(
            "/api/memory/records/" + encodeURIComponent(snapshot.id),
            started,
          );
          if (stopped || !isCurrent(started)) return;
          if (latest.memory?.revision === snapshot.revision) continue;
          if (
            currentView.current.editing?.id === snapshot.id &&
            currentView.current.editing.revision === snapshot.revision
          ) {
            setEditing(null);
            if (currentView.current.content === snapshot.content) {
              setContent("");
              setStaleDraft(false);
            } else setStaleDraft(true);
          }
          if (currentView.current.proposal?.before?.id === snapshot.id) {
            setProposal(null);
            setConfirmed(false);
          }
          setNotice(
            "This saved fact changed or was deleted on another page. Your draft text is kept; review the latest fact before saving.",
          );
        }
        await fetchMemories(currentView.current.query);
      } catch (failure) {
        if (!stopped && isCurrent(started)) {
          setMemories([]);
          setNextOffset(null);
          setError(
            "Memory could not be refreshed. Reconnect before relying on this list.",
          );
        }
      } finally {
        pending = false;
      }
    };
    const timer = setInterval(() => void refresh(), 5000);
    const onFocus = () => void refresh();
    window.addEventListener("focus", onFocus);
    return () => {
      stopped = true;
      clearInterval(timer);
      window.removeEventListener("focus", onFocus);
    };
  }, [access.authenticated, available, callMemory, fetchMemories, isCurrent]);
  async function preview(input: MemoryProposalInput) {
    const started = access.version;
    if (!isCurrent(started)) return;
    setError("");
    setNotice("");
    setBusy(true);
    setProposal(null);
    setConfirmed(false);
    try {
      const result = await callMemory("/api/memory/proposals", started, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(input),
      });
      if (isCurrent(started)) setProposal(result);
    } catch (failure) {
      if (isCurrent(started))
        setError(
          failure instanceof Error ? failure.message : "Preview failed.",
        );
    } finally {
      if (isCurrent(started)) setBusy(false);
    }
  }
  async function confirmChange() {
    const started = access.version;
    if (!proposal || !confirmed || busy || !isCurrent(started)) return;
    const reviewed = proposal;
    setBusy(true);
    setError("");
    try {
      await callMemory("/api/memory/confirm", started, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          proposalId: reviewed.id,
          fingerprint: reviewed.fingerprint,
          confirmed: true,
        }),
      });
      if (!isCurrent(started)) return;
      setNotice(
        reviewed.operation === "delete" ? "Memory deleted." : "Memory saved.",
      );
      if (
        reviewed.operation !== "delete" ||
        editing?.id === reviewed.memoryId
      ) {
        setEditing(null);
        setContent("");
        setStaleDraft(false);
      }
      await fetchMemories(query);
    } catch (failure) {
      if (isCurrent(started))
        setError(
          failure instanceof Error
            ? failure.message
            : "The change was not saved.",
        );
    } finally {
      if (isCurrent(started)) {
        setProposal(null);
        setConfirmed(false);
        setBusy(false);
      }
    }
  }
  function discardEditor() {
    setEditing(null);
    setContent("");
    setProposal(null);
    setConfirmed(false);
    setStaleDraft(false);
  }
  return (
    <main className="memory-app">
      <nav className="memory-nav" aria-label="Robot navigation">
        <a href="/">← Robot controls</a>
        <a href="/talk">Talk</a>
        <a href="/memory" aria-current="page">
          Memory
        </a>
      </nav>
      <header className="memory-heading">
        <span className="eyebrow">YOUR HOUSEHOLD, REMEMBERED</span>
        <h1>Robot Memory</h1>
        <p>
          Shared household facts you choose to keep. Save only what you are
          comfortable having used in room conversations.
        </p>
      </header>
      <OwnerAccess />
      {access.ready && access.authenticated && (
        <>
          {available === false ? (
            <section className="memory-card">
              <h2>Memory is not available yet</h2>
              <p>
                Start the paired Windows hub with its private memory database
                configured. The simulator does not store household facts.
              </p>
            </section>
          ) : available === null ? (
            <p role="status">Opening memory…</p>
          ) : (
            <>
              <div className="memory-disclosure">
                <p>
                  Facts are kept on the Yoga. Voice recall and spoken saves are
                  not connected yet.
                </p>
                <p>
                  Your existing mem0 stays separate. Import is not connected;
                  access to your source memories still needs verification.
                </p>
              </div>
              {error && (
                <p className="memory-error" role="alert">
                  {error}
                </p>
              )}
              {notice && (
                <p className="memory-notice" role="status">
                  {notice}
                </p>
              )}
              <div className="memory-columns">
                <section
                  className="memory-card memory-editor"
                  aria-label="Memory editor"
                >
                  <h2>{editing ? "Edit a memory" : "Add a memory"}</h2>
                  <p>Nothing is saved until you review and confirm.</p>
                  <form
                    onSubmit={(event) => {
                      event.preventDefault();
                      void preview(
                        editing
                          ? {
                              operation: "edit",
                              id: editing.id,
                              expectedRevision: editing.revision,
                              content,
                            }
                          : { operation: "add", content },
                      );
                    }}
                  >
                    <label htmlFor="memory-content">Fact to remember</label>
                    <textarea
                      id="memory-content"
                      ref={textarea}
                      value={content}
                      maxLength={2000}
                      rows={5}
                      required
                      disabled={busy}
                      onChange={(event) => {
                        setContent(event.target.value);
                        setProposal(null);
                        setConfirmed(false);
                      }}
                      placeholder="For example: We keep spare batteries in the kitchen drawer."
                    />
                    <div className="memory-actions">
                      <button
                        className="primary"
                        type="submit"
                        disabled={busy || staleDraft || !content.trim()}
                      >
                        Preview {editing ? "edit" : "addition"}
                      </button>
                      <button
                        type="button"
                        disabled={busy}
                        onClick={discardEditor}
                      >
                        Discard draft
                      </button>
                      {staleDraft && (
                        <button
                          type="button"
                          onClick={() => setStaleDraft(false)}
                        >
                          Use draft as a new fact
                        </button>
                      )}
                    </div>
                  </form>
                  {proposal && (
                    <section
                      className="memory-review"
                      aria-label="Review exact memory change"
                    >
                      <h3>
                        {proposal.operation === "delete"
                          ? "Delete this memory?"
                          : "Review the exact change"}
                      </h3>
                      {proposal.before && (
                        <>
                          <span className="eyebrow">
                            {proposal.operation === "delete"
                              ? "WILL BE DELETED"
                              : "CURRENT FACT"}
                          </span>
                          <p className="memory-fact">
                            {proposal.before.content}
                          </p>
                        </>
                      )}
                      {proposal.afterContent !== null && (
                        <>
                          <span className="eyebrow">WILL BE SAVED</span>
                          <p className="memory-fact">{proposal.afterContent}</p>
                        </>
                      )}
                      <p className="memory-meta">
                        Source: Owner app · Shared household memory. This
                        preview expires after two minutes.
                      </p>
                      <label className="memory-confirm">
                        <input
                          type="checkbox"
                          checked={confirmed}
                          disabled={busy}
                          onChange={(event) =>
                            setConfirmed(event.target.checked)
                          }
                        />
                        I have reviewed this exact change
                      </label>
                      <div className="memory-actions">
                        <button
                          className={
                            proposal.operation === "delete"
                              ? "danger"
                              : "primary"
                          }
                          type="button"
                          disabled={!confirmed || busy}
                          onClick={() => void confirmChange()}
                        >
                          {busy
                            ? "Saving…"
                            : `Confirm ${proposal.operation === "add" ? "addition" : proposal.operation}`}
                        </button>
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => {
                            setProposal(null);
                            setConfirmed(false);
                          }}
                        >
                          Cancel review
                        </button>
                      </div>
                    </section>
                  )}
                </section>
                <section className="memory-list" aria-label="Saved memories">
                  <label htmlFor="memory-search">Search saved facts</label>
                  <input
                    id="memory-search"
                    type="search"
                    value={query}
                    onChange={(event) => setQuery(event.target.value)}
                    maxLength={200}
                    placeholder="Search memories…"
                  />
                  <p className="memory-meta">
                    {memories.length} of {total}{" "}
                    {total === 1 ? "fact" : "facts"} shown
                    {loading ? " · Loading…" : ""}
                  </p>
                  {!loading && !error && memories.length === 0 && (
                    <div className="memory-card">
                      <h2>{query ? "No matching facts" : "A clean slate"}</h2>
                      <p>
                        {query
                          ? "Try a shorter search."
                          : "Add one fact that will help your robot know your household."}
                      </p>
                    </div>
                  )}
                  {memories.map((memory) => (
                    <article className="memory-card" key={memory.id}>
                      <p className="memory-fact">{memory.content}</p>
                      <p className="memory-meta">
                        {memory.source.label} · Updated{" "}
                        {new Date(memory.updatedAt).toLocaleDateString()}
                      </p>
                      <div className="memory-actions">
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => {
                            setEditing(memory);
                            setContent(memory.content);
                            setProposal(null);
                            setConfirmed(false);
                            setStaleDraft(false);
                            textarea.current?.focus();
                          }}
                        >
                          Edit
                        </button>
                        <button
                          className="danger-text"
                          type="button"
                          disabled={busy}
                          onClick={() => {
                            void preview({
                              operation: "delete",
                              id: memory.id,
                              expectedRevision: memory.revision,
                            });
                            textarea.current?.scrollIntoView({
                              block: "center",
                              behavior: window.matchMedia(
                                "(prefers-reduced-motion: reduce)",
                              ).matches
                                ? "instant"
                                : "smooth",
                            });
                          }}
                        >
                          Delete
                        </button>
                      </div>
                    </article>
                  ))}
                  {nextOffset !== null && (
                    <div className="memory-actions">
                      <button
                        type="button"
                        disabled={loading}
                        onClick={() => void fetchMemories(query, nextOffset)}
                      >
                        Load more facts
                      </button>
                    </div>
                  )}
                </section>
              </div>
            </>
          )}
        </>
      )}
    </main>
  );
}
