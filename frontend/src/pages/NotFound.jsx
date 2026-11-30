import { Link } from "react-router-dom";
import { Button } from "@/components/ui/button";

export default function NotFound() {
  return (
    <div className="wb-container flex min-h-[60vh] flex-col items-start justify-center gap-4 py-20" data-testid="not-found-page">
      <p className="wb-eyebrow">404</p>
      <h1 className="text-4xl font-bold">This page is outside our borders.</h1>
      <p className="text-muted-foreground">The address does not match any page. It may have moved or never existed.</p>
      <Button asChild data-testid="not-found-home"><Link to="/">Back to the start</Link></Button>
    </div>
  );
}
