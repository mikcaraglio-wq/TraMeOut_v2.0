import { useState } from "react";
import { login } from "../api/client";

/**
 * Shown instead of the whole app until the person has logged in.
 * Prop: onLogin, called after the server accepted the password.
 */
export default function LoginPage({ onLogin }) {
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault(); // don't let the browser reload the page
    setBusy(true);
    setError(null);
    try {
      await login(password);
      onLogin();
    } catch (e) {
      setError(e.message);
      setBusy(false);
    }
  }

  return (
    <div style={{ maxWidth: 360, margin: "80px auto", padding: 20 }}>
      <h1>TraMeOut</h1>
      <form onSubmit={handleSubmit}>
        <p>
          <label>
            Password{" "}
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              autoFocus
              required
            />
          </label>
        </p>
        {error && <p style={{ color: "red" }}>{error}</p>}
        <button type="submit" disabled={busy}>
          {busy ? "Checking..." : "Log in"}
        </button>
      </form>
    </div>
  );
}
