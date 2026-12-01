import { useEffect, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { ChevronDown, Globe2, LogOut, Menu, Moon, ShieldCheck, Sun, UserRound } from "lucide-react";
import { Button } from "@/components/ui/button";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { useAuth } from "@/context/AuthContext";
import { useTheme } from "@/context/ThemeContext";
import { useT } from "@/i18n";
import { cn } from "@/lib/utils";

export const PRIMARY_LINKS = [
  ["dashboard", "/dashboard"], ["map", "/map"], ["services", "/services"], ["countries", "/countries"],
  ["history", "/history"], ["compare", "/compare"], ["alerts", "/alerts"],
];
export const MORE_LINKS = [["coverage", "/coverage"], ["methodology", "/methodology"], ["api", "/developers"], ["roadmap", "/roadmap"], ["docs", "/docs/readme"]];

const linkClass = ({ isActive }) =>
  cn("rounded-md px-2.5 py-1.5 text-sm transition-colors hover:bg-accent hover:text-foreground", isActive ? "text-foreground bg-accent/70" : "text-muted-foreground");

export const Brand = () => (
  <Link to="/" data-testid="nav-brand-logo" className="flex items-center gap-2.5">
    <span className="relative flex h-8 w-8 items-center justify-center rounded-lg border border-primary/40 bg-primary/10">
      <Globe2 className="h-4 w-4 text-primary" aria-hidden="true" />
    </span>
    <span className="flex flex-col leading-tight">
      <span className="font-display text-base font-bold tracking-tight">NetLens</span>
      <span className="whitespace-nowrap text-[10px] font-medium text-muted-foreground">Previously WebBorders</span>
    </span>
  </Link>
);

const ThemeToggle = () => {
  const { theme, toggle } = useTheme();
  return (
    <Button variant="ghost" size="icon" onClick={toggle} data-testid="theme-toggle-button" aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}>
      {theme === "dark" ? <Sun /> : <Moon />}
    </Button>
  );
};

const AccountMenu = () => {
  const { user, logout } = useAuth();
  const t = useT();
  const navigate = useNavigate();
  if (!user) {
    return (
      <div className="hidden items-center gap-1 sm:flex">
        <Button asChild variant="ghost" size="sm" data-testid="nav-link-login"><Link to="/login">{t("nav.login")}</Link></Button>
      </div>
    );
  }
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" size="sm" data-testid="nav-account-menu" className="gap-1.5"><UserRound /> <span className="hidden max-w-[10rem] truncate md:inline">{user.email}</span></Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        <DropdownMenuItem data-testid="nav-link-account" onSelect={() => navigate("/account")}><UserRound className="mr-2 h-4 w-4" /> {t("nav.account")}</DropdownMenuItem>
        {user.role === "admin" && <DropdownMenuItem data-testid="nav-link-admin" onSelect={() => navigate("/admin")}><ShieldCheck className="mr-2 h-4 w-4" /> {t("nav.admin")}</DropdownMenuItem>}
        <DropdownMenuSeparator />
        <DropdownMenuItem data-testid="nav-logout" onSelect={async () => { navigate("/"); await logout(); }}><LogOut className="mr-2 h-4 w-4" /> {t("nav.logout")}</DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
};

const MobileMenu = () => {
  const t = useT();
  const { user } = useAuth();
  const { pathname } = useLocation();
  const [open, setOpen] = useState(false);
  const links = [...PRIMARY_LINKS, ...MORE_LINKS, ["contribute", "/contribute"], ...(user ? [] : [["login", "/login"]])];
  useEffect(() => {
    setOpen(false);
  }, [pathname]);
  return (
    <Sheet open={open} onOpenChange={setOpen}>
      <SheetTrigger asChild>
        <Button variant="ghost" size="icon" className="lg:hidden" data-testid="nav-mobile-menu" aria-label="Open menu"><Menu /></Button>
      </SheetTrigger>
      <SheetContent side="right" className="w-72">
        <SheetHeader><SheetTitle>NetLens</SheetTitle></SheetHeader>
        <nav className="mt-6 flex flex-col gap-1">
          {links.map(([key, to]) => (
            <NavLink key={key} to={to} className={linkClass} onClick={() => setOpen(false)} data-testid={`mobile-nav-${key}`}>{t(`nav.${key}`)}</NavLink>
          ))}
        </nav>
      </SheetContent>
    </Sheet>
  );
};

export const Navbar = () => {
  const t = useT();
  const navigate = useNavigate();
  return (
    <header className="sticky top-0 z-50 border-b bg-background/85 backdrop-blur-xl">
      <div className="wb-container flex h-16 items-center justify-between gap-4">
        <div className="flex items-center gap-6">
          <Brand />
          <nav className="hidden items-center gap-0.5 lg:flex" aria-label="Main">
            {PRIMARY_LINKS.map(([key, to]) => (
              <NavLink key={key} to={to} className={linkClass} data-testid={`nav-link-${key}`}>{t(`nav.${key}`)}</NavLink>
            ))}
            <DropdownMenu>
              <DropdownMenuTrigger className="flex items-center gap-1 rounded-md px-2.5 py-1.5 text-sm text-muted-foreground hover:bg-accent hover:text-foreground" data-testid="nav-more-menu">
                {t("nav.more")} <ChevronDown className="h-3.5 w-3.5" />
              </DropdownMenuTrigger>
              <DropdownMenuContent align="start">
                {MORE_LINKS.map(([key, to]) => (
                  <DropdownMenuItem key={key} data-testid={`nav-link-${key}`} onSelect={() => navigate(to)}>{t(`nav.${key}`)}</DropdownMenuItem>
                ))}
              </DropdownMenuContent>
            </DropdownMenu>
          </nav>
        </div>
        <div className="flex items-center gap-1.5">
          <Button asChild size="sm" className="hidden sm:inline-flex" data-testid="nav-link-contribute"><Link to="/contribute">{t("nav.contribute")}</Link></Button>
          <ThemeToggle />
          <AccountMenu />
          <MobileMenu />
        </div>
      </div>
    </header>
  );
};
