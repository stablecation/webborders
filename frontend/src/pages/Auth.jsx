import { useState } from "react";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Checkbox } from "@/components/ui/checkbox";
import { Brand } from "@/components/layout/Navbar";
import { useAuth } from "@/context/AuthContext";
import { formatApiError } from "@/lib/api";

const AuthShell = ({ title, subtitle, children, footer }) => (
  <div className="wb-container flex min-h-[70vh] items-center justify-center py-16">
    <div className="w-full max-w-md">
      <div className="mb-6 flex justify-center"><Brand /></div>
      <div className="wb-panel p-8">
        <h1 className="text-2xl font-bold">{title}</h1>
        <p className="mt-1 text-sm text-muted-foreground">{subtitle}</p>
        <div className="mt-6">{children}</div>
      </div>
      <p className="mt-4 text-center text-sm text-muted-foreground">{footer}</p>
    </div>
  </div>
);

const useAuthForm = (action) => {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async (...args) => {
    setBusy(true);
    setError("");
    try {
      const account = await action(...args);
      const next = params.get("next");
      const safeNext = next && next.startsWith("/") && !next.startsWith("//") ? next : null;
      if (!account) {
        navigate(`/login${safeNext ? `?next=${encodeURIComponent(safeNext)}` : ""}`, { state: { registered: true, email: args[0] } });
        return;
      }
      navigate(safeNext || "/account");
    } catch (e) {
      setError(formatApiError(e));
    } finally {
      setBusy(false);
    }
  };
  return { error, busy, submit, setError };
};

export function Login() {
  const { login } = useAuth();
  const { state } = useLocation();
  const [email, setEmail] = useState(state?.email || "");
  const [password, setPassword] = useState("");
  const { error, busy, submit } = useAuthForm(login);
  return (
    <AuthShell title="Log in" subtitle="Manage your agents and alert webhooks." footer={<>New here? <Link className="wb-link" to="/register" data-testid="login-register-link">Create a contributor account</Link></>}>
      <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); submit(email, password); }}>
        {state?.registered && <p role="status" className="rounded-md border bg-muted/40 p-3 text-sm text-muted-foreground" data-testid="login-registration-notice">We received your registration. If this address was not registered before, your account is ready: log in with the password you just chose. If you already had an account, use your existing password.</p>}
        <div className="space-y-2"><Label htmlFor="email">Email</Label><Input id="email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} data-testid="login-email-input" /></div>
        <div className="space-y-2"><Label htmlFor="password">Password</Label><Input id="password" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} data-testid="login-password-input" /></div>
        {error && <p role="alert" className="text-sm text-rose-600 dark:text-rose-400" data-testid="login-error">{error}</p>}
        <Button type="submit" className="w-full" disabled={busy} data-testid="login-submit-button">{busy ? "Signing in…" : "Log in"}</Button>
      </form>
    </AuthShell>
  );
}

export function Register() {
  const { register } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [agree, setAgree] = useState(false);
  const { error, busy, submit, setError } = useAuthForm(register);
  const onSubmit = (e) => {
    e.preventDefault();
    if (password.length < 10) return setError("Use at least 10 characters for your password.");
    if (password !== confirm) return setError("Passwords do not match.");
    if (!agree) return setError("Please accept the code of conduct and measurement policy.");
    submit(email, password);
  };
  return (
    <AuthShell title="Create a contributor account" subtitle="Accounts are only used to manage agent keys and webhooks. Your email is never published." footer={<>Already registered? <Link className="wb-link" to="/login" data-testid="register-login-link">Log in</Link></>}>
      <form className="space-y-4" onSubmit={onSubmit}>
        <div className="space-y-2"><Label htmlFor="r-email">Email</Label><Input id="r-email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} data-testid="register-email-input" /></div>
        <div className="space-y-2"><Label htmlFor="r-password">Password</Label><Input id="r-password" type="password" autoComplete="new-password" required value={password} onChange={(e) => setPassword(e.target.value)} data-testid="register-password-input" /></div>
        <div className="space-y-2"><Label htmlFor="r-confirm">Confirm password</Label><Input id="r-confirm" type="password" autoComplete="new-password" required value={confirm} onChange={(e) => setConfirm(e.target.value)} data-testid="register-confirm-input" /></div>
        <label className="flex items-start gap-2 text-sm text-muted-foreground">
          <Checkbox checked={agree} onCheckedChange={(v) => setAgree(Boolean(v))} data-testid="register-agree-checkbox" className="mt-0.5" />
          <span>I agree to the <Link className="wb-link" to="/docs/code-of-conduct" target="_blank">code of conduct</Link> and will only run the agent on networks I am allowed to use.</span>
        </label>
        {error && <p role="alert" className="text-sm text-rose-600 dark:text-rose-400" data-testid="register-error">{error}</p>}
        <Button type="submit" className="w-full" disabled={busy} data-testid="register-submit-button">{busy ? "Creating account…" : "Create account"}</Button>
      </form>
    </AuthShell>
  );
}
