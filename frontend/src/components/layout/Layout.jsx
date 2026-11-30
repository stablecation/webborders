import { Link, Outlet, useLocation } from "react-router-dom";
import { useEffect } from "react";
import { Brand, MORE_LINKS, Navbar, PRIMARY_LINKS } from "@/components/layout/Navbar";
import { useT } from "@/i18n";
import { REPOSITORY_PUBLISHED, repoLink } from "@/lib/config";

const Footer = () => {
  const t = useT();
  return (
    <footer className="mt-24 border-t bg-surface/60">
      <div className="wb-container grid gap-10 py-14 md:grid-cols-4">
        <div className="space-y-3 md:col-span-2">
          <Brand />
          <p className="max-w-md text-sm text-muted-foreground">One internet. Different experiences. Know the difference.</p>
          <p className="max-w-md text-xs text-muted-foreground">{t("common.observation_disclaimer")}</p>
          <p className="text-xs text-muted-foreground">
            Code licensed under <Link className="wb-link" to="/docs/license">Apache-2.0</Link>. Map boundaries from Natural Earth (public domain).
            {REPOSITORY_PUBLISHED && <> Source on <a className="wb-link" href={repoLink()} target="_blank" rel="noreferrer">GitHub</a>.</>}
          </p>
        </div>
        <nav aria-label="Explore" className="space-y-2">
          <p className="wb-eyebrow">Explore</p>
          {PRIMARY_LINKS.map(([key, to]) => (
            <Link key={key} to={to} className="block text-sm text-muted-foreground hover:text-foreground" data-testid={`footer-link-${key}`}>{t(`nav.${key}`)}</Link>
          ))}
        </nav>
        <nav aria-label="Project" className="space-y-2">
          <p className="wb-eyebrow">Project</p>
          {[...MORE_LINKS, ["contribute", "/contribute"]].map(([key, to]) => (
            <Link key={key} to={to} className="block text-sm text-muted-foreground hover:text-foreground" data-testid={`footer-link-${key}`}>{t(`nav.${key}`)}</Link>
          ))}
          <Link to="/docs/security" className="block text-sm text-muted-foreground hover:text-foreground" data-testid="footer-link-security">Security policy</Link>
          <Link to="/docs/code-of-conduct" className="block text-sm text-muted-foreground hover:text-foreground" data-testid="footer-link-coc">Code of conduct</Link>
        </nav>
      </div>
    </footer>
  );
};

export const Layout = () => {
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);
  return (
    <div className="flex min-h-screen flex-col">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-[60] focus:rounded focus:bg-primary focus:px-3 focus:py-2 focus:text-primary-foreground">Skip to content</a>
      <Navbar />
      <main id="main" className="flex-1">
        <Outlet />
      </main>
      <Footer />
    </div>
  );
};
