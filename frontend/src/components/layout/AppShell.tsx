import { useEffect, useState, type ReactNode } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  CheckSquare,
  FolderKanban,
  LayoutDashboard,
  LogOut,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  Settings,
  Users,
  X,
} from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { useAuth } from "@/features/auth/useAuth";
import { fetchHealth } from "@/lib/api";
import { env } from "@/lib/env";

interface NavItem {
  label: string;
  to: string;
  icon: typeof LayoutDashboard;
}

const NAV_ITEMS: NavItem[] = [
  { label: "Dashboard", to: "/", icon: LayoutDashboard },
  { label: "My Tasks", to: "/my-tasks", icon: CheckSquare },
  { label: "Projects", to: "/projects", icon: FolderKanban },
  { label: "Team", to: "/team", icon: Users },
  { label: "Settings", to: "/settings", icon: Settings },
];

function getPageTitle(pathname: string): string {
  const exact = NAV_ITEMS.find((item) => item.to === pathname);
  if (exact) {
    return exact.label;
  }
  const prefix = NAV_ITEMS.find((item) => item.to !== "/" && pathname.startsWith(item.to));
  return prefix ? prefix.label : env.VITE_APP_NAME;
}

export interface AppShellProps {
  children: ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  const location = useLocation();
  const navigate = useNavigate();
  const { user, isAuthenticated, logout } = useAuth();
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [isSigningOut, setIsSigningOut] = useState(false);

  const handleSignOut = async () => {
    setIsSigningOut(true);
    try {
      await logout();
      navigate("/login", { replace: true });
    } finally {
      setIsSigningOut(false);
    }
  };

  const healthQuery = useQuery({
    queryKey: ["system", "health"],
    queryFn: fetchHealth,
    staleTime: 60_000,
    retry: false,
  });

  useEffect(() => {
    setMobileMenuOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (!mobileMenuOpen) {
      return;
    }
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMobileMenuOpen(false);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [mobileMenuOpen]);

  const pageTitle = getPageTitle(location.pathname);

  const renderNavLinks = (collapsed: boolean) => (
    <nav aria-label="Primary navigation" className="flex-1 space-y-1 px-2 py-3">
      {NAV_ITEMS.map(({ label, to, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          end={to === "/"}
          title={collapsed ? label : undefined}
          className={({ isActive }) =>
            `flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors ${
              isActive
                ? "bg-brand-soft text-brand"
                : "text-ink-secondary hover:bg-slate-100 hover:text-ink-primary"
            } ${collapsed ? "justify-center px-2" : ""}`
          }
        >
          <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
          {!collapsed && <span className="truncate">{label}</span>}
        </NavLink>
      ))}
    </nav>
  );

  return (
    <div className="flex min-h-screen bg-canvas text-ink-primary">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-brand focus:px-4 focus:py-2 focus:text-sm focus:font-medium focus:text-white focus:shadow-lg"
      >
        Skip to main content
      </a>

      {/* Desktop persistent sidebar (>= 1024px) */}
      <aside
        aria-label="Workspace sidebar"
        className={`hidden shrink-0 flex-col border-r border-line bg-surface transition-[width] duration-150 lg:flex ${
          sidebarCollapsed ? "w-16" : "w-64"
        }`}
      >
        <div className="flex h-[60px] items-center justify-between border-b border-line px-3">
          {!sidebarCollapsed && (
            <div className="flex items-center gap-2 overflow-hidden">
              <span
                aria-hidden="true"
                className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-brand text-sm font-bold text-white"
              >
                TF
              </span>
              <span className="truncate text-base font-semibold tracking-tight text-ink-primary">
                {env.VITE_APP_NAME}
              </span>
            </div>
          )}
          <button
            type="button"
            onClick={() => setSidebarCollapsed((prev) => !prev)}
            aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
            aria-expanded={!sidebarCollapsed}
            className="inline-flex h-8 w-8 items-center justify-center rounded-md text-ink-muted hover:bg-slate-100 hover:text-ink-primary"
          >
            {sidebarCollapsed ? (
              <PanelLeftOpen className="h-4 w-4" aria-hidden="true" />
            ) : (
              <PanelLeftClose className="h-4 w-4" aria-hidden="true" />
            )}
          </button>
        </div>

        {!sidebarCollapsed && (
          <div className="border-b border-line px-3 py-2.5">
            <p className="text-[11px] font-medium uppercase tracking-wider text-ink-muted">
              Workspace
            </p>
            <p className="mt-0.5 truncate text-sm font-medium text-ink-primary">
              No workspace selected
            </p>
          </div>
        )}

        {renderNavLinks(sidebarCollapsed)}
      </aside>

      {/* Mobile / Tablet slide-over navigation drawer (< 1024px) */}
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 z-40 flex lg:hidden"
          role="dialog"
          aria-modal="true"
          aria-label="Navigation menu"
        >
          <div
            className="fixed inset-0 bg-slate-900/40"
            aria-hidden="true"
            onClick={() => setMobileMenuOpen(false)}
          />
          <div className="relative z-10 flex w-72 max-w-[85vw] flex-col bg-surface shadow-xl">
            <div className="flex h-[60px] items-center justify-between border-b border-line px-4">
              <div className="flex items-center gap-2">
                <span
                  aria-hidden="true"
                  className="flex h-8 w-8 items-center justify-center rounded-md bg-brand text-sm font-bold text-white"
                >
                  TF
                </span>
                <span className="text-base font-semibold text-ink-primary">
                  {env.VITE_APP_NAME}
                </span>
              </div>
              <button
                type="button"
                onClick={() => setMobileMenuOpen(false)}
                aria-label="Close navigation menu"
                className="inline-flex h-8 w-8 items-center justify-center rounded-md text-ink-muted hover:bg-slate-100 hover:text-ink-primary"
              >
                <X className="h-5 w-5" aria-hidden="true" />
              </button>
            </div>
            {renderNavLinks(false)}
          </div>
        </div>
      )}

      {/* Main layout column */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-[60px] items-center justify-between gap-4 border-b border-line bg-surface px-4 lg:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open navigation menu"
              aria-expanded={mobileMenuOpen}
              className="inline-flex h-9 w-9 items-center justify-center rounded-md border border-line text-ink-secondary hover:bg-slate-100 hover:text-ink-primary lg:hidden"
            >
              <Menu className="h-5 w-5" aria-hidden="true" />
            </button>
            <h1 className="truncate text-lg font-semibold text-ink-primary">{pageTitle}</h1>
          </div>

          <div className="flex items-center gap-3">
            {healthQuery.isPending && (
              <Badge tone="neutral" aria-live="polite">
                API: Checking
              </Badge>
            )}
            {healthQuery.isSuccess && (
              <Badge tone="success" aria-live="polite">
                API: Connected
              </Badge>
            )}
            {healthQuery.isError && (
              <Badge tone="warning" aria-live="polite">
                API: Offline
              </Badge>
            )}
            {isAuthenticated && user ? (
              <div className="flex items-center gap-2">
                <Badge tone="primary" aria-label={`Signed in as ${user.full_name}`}>
                  {user.full_name}
                </Badge>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={handleSignOut}
                  isLoading={isSigningOut}
                  aria-label="Sign out"
                >
                  <LogOut className="h-4 w-4" aria-hidden="true" />
                  <span className="hidden sm:inline">Sign out</span>
                </Button>
              </div>
            ) : (
              <Link to="/login" className="text-sm font-medium text-brand hover:text-brand-hover">
                Sign in
              </Link>
            )}
          </div>
        </header>

        <main id="main-content" className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 lg:px-6">
          {children}
        </main>
      </div>
    </div>
  );
}
