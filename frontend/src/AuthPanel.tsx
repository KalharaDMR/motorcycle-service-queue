import { useEffect, useRef, useState, type FormEvent } from "react";
import { googleLogin, login, register, saveSession, type AuthResponse } from "./auth";

type GoogleCredentialResponse = { credential?: string };
type GoogleAccounts = {
  accounts?: {
    id?: {
      initialize: (options: {
        client_id: string;
        callback: (response: GoogleCredentialResponse) => void;
      }) => void;
      renderButton: (element: HTMLElement, options: Record<string, string>) => void;
    };
  };
};

declare global {
  interface Window {
    google?: GoogleAccounts;
  }
}

export default function AuthPanel({ onAuthenticated }: {
  onAuthenticated: (response: AuthResponse) => void;
}) {
  const googleButton = useRef<HTMLDivElement>(null);
  const [mode, setMode] = useState<"login" | "register">("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID as string | undefined;
  const demoAccounts = [
    { label: "Admin", email: "admin@horana.local", password: "AdminPass1" },
    { label: "Worker · Kasun", email: "kasun@horana.local", password: "WorkerPass1" },
    { label: "Worker · Nimal", email: "nimal@horana.local", password: "WorkerPass1" },
    { label: "Worker · Dinesh", email: "dinesh@horana.local", password: "WorkerPass1" },
  ];

  useEffect(() => {
    if (!clientId || !googleButton.current) return;
    const initialize = () => {
      window.google?.accounts?.id?.initialize({
        client_id: clientId,
        callback: async ({ credential }) => {
          if (!credential) return;
          setBusy(true);
          setNotice("");
          try {
            const response = await googleLogin(credential);
            saveSession(response);
            onAuthenticated(response);
          } catch (error) {
            setNotice(error instanceof Error ? error.message : "Google sign-in failed.");
          } finally {
            setBusy(false);
          }
        },
      });
      window.google?.accounts?.id?.renderButton(googleButton.current!, {
        type: "standard", theme: "outline", size: "large", text: "signin_with",
      });
    };
    if (window.google?.accounts?.id) {
      initialize();
      return;
    }
    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.onload = initialize;
    document.head.appendChild(script);
    return () => script.remove();
  }, [clientId, onAuthenticated]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setNotice("");
    try {
      const response = mode === "login"
        ? await login(email, password)
        : await register(name, email, password);
      saveSession(response);
      onAuthenticated(response);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Authentication failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel auth-panel">
      <h2>{mode === "login" ? "Sign in" : "Create customer account"}</h2>
      <div className="actions">
        <button className={mode === "login" ? "" : "secondary"} onClick={() => setMode("login")}>Sign in</button>
        <button className={mode === "register" ? "" : "secondary"} onClick={() => setMode("register")}>Register</button>
      </div>
      <form onSubmit={submit}>
        {mode === "register" && <label>Name<input required maxLength={150} value={name} onChange={(e) => setName(e.target.value)} /></label>}
        <label>Email<input required type="email" maxLength={320} value={email} onChange={(e) => setEmail(e.target.value)} /></label>
        <label>Password<input required type="password" minLength={8} maxLength={128} value={password} onChange={(e) => setPassword(e.target.value)} /></label>
        <div className="actions"><button disabled={busy}>{busy ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}</button></div>
      </form>
      {clientId && <div className="google-sign-in" ref={googleButton} />}
      {!clientId && <p>Google sign-in is not configured.</p>}
      <p role="status">{notice}</p>
      <div className="demo-accounts">
        <h3>Center accounts</h3>
        <p>Registration creates a customer. Use a center account to open the worker or admin dashboard. These local accounts are created on startup for the Horana pilot center.</p>
        {demoAccounts.map((account) => (
          <button key={account.email} type="button" className="secondary" onClick={() => {
            setMode("login");
            setEmail(account.email);
            setPassword(account.password);
            setNotice("");
          }}>{account.label} · {account.email}</button>
        ))}
      </div>
    </section>
  );
}
