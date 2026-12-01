import { useSearchParams } from "react-router-dom";
import { Github } from "lucide-react";
import { Button } from "@/components/ui/button";
import { API_BASE } from "@/lib/config";

export function Login() {
  const [params] = useSearchParams();
  const errors = {
    configuration: "GitHub sign-in is awaiting site configuration. Please try again later.",
    github: "GitHub sign-in was canceled or expired. Please try again.",
    email: "Verify your primary email on GitHub, then try again.",
    link: "This email already has a WebBorders account. Connect GitHub from its Settings tab, or contact the site administrator for account recovery.",
  };
  const error = errors[params.get("error")];
  return <div className="wb-container flex min-h-[60vh] items-center justify-center">
    <section className="wb-panel w-full max-w-md space-y-4 p-8">
      <h1 className="text-2xl font-bold">Sign in to WebBorders</h1>
      <p className="text-muted-foreground">Use GitHub to manage your monitoring agents and alerts.</p>
      {error && <p role="alert">{error}</p>}
      <Button asChild><a href={API_BASE + "/auth/github?next=" + encodeURIComponent(params.get("next") || "/account")}><Github /> Continue with GitHub</a></Button>
    </section>
  </div>;
}

export const Register = Login;
