"use client";

import { useActionState } from "react";
import { login, type LoginState } from "./actions";

export default function LoginPage() {
  const [state, formAction, pending] = useActionState<LoginState, FormData>(
    login,
    {},
  );

  return (
    <div className="login-wrap">
      <form className="login-card" action={formAction}>
        <div className="brand">
          <span className="pulse" />
          aios
        </div>
        <p className="sub">agentic OS control surface</p>

        <div className="field">
          <label htmlFor="email">email</label>
          <input
            className="input"
            id="email"
            name="email"
            type="email"
            autoComplete="username"
            required
          />
        </div>
        <div className="field">
          <label htmlFor="password">password</label>
          <input
            className="input"
            id="password"
            name="password"
            type="password"
            autoComplete="current-password"
            required
          />
        </div>

        {state?.error && <p className="err-msg">✗ {state.error}</p>}

        <button
          className="btn accent"
          type="submit"
          disabled={pending}
          style={{ width: "100%", marginTop: 8, justifyContent: "center" }}
        >
          {pending ? "authenticating…" : "sign in"}
        </button>
      </form>
    </div>
  );
}
