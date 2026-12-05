"use client";
import { useLocalAccess } from "./useLocalAccess";

export default function OwnerAccess() {
  const access = useLocalAccess();
  if (!access.ready) return <p role="status">Checking secure access…</p>;
  if (access.authenticated)
    return access.required ? (
      <div className="owner-access">
        <span>
          {access.mode === "tailscale"
            ? "Owner access · Tailscale"
            : "Paired on this PC"}
        </span>
        <button
          type="button"
          disabled={access.pending}
          onClick={() => void access.signOut()}
        >
          Sign out
        </button>
        {access.error && <p role="alert">{access.error}</p>}
      </div>
    ) : null;
  return (
    <section className="owner-access sign-in-card" aria-label="Owner sign-in">
      <h2>Sign in to your robot</h2>
      {access.mode === "tailscale" ? (
        <>
          <p>
            Connect Tailscale with your approved account, then sign in to open
            this private robot app.
          </p>
          <button
            className="primary"
            type="button"
            disabled={access.pending}
            onClick={() => void access.signIn()}
          >
            Sign in to robot
          </button>
        </>
      ) : (
        <p>
          On this PC, open the Robot Controls shortcut. On your phone, connect
          Tailscale using your approved account, then open the private robot
          address.
        </p>
      )}
      {access.pending && <p role="status">Updating sign-in…</p>}
      {access.error && <p role="alert">{access.error}</p>}
    </section>
  );
}
