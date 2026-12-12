import { Link, Outlet, Route, Routes } from "react-router-dom";
import { FolderKanban, CheckSquare, Users, Settings, LayoutDashboard } from "lucide-react";
import {
  AppShell,
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  EmptyState,
} from "@/components";
import { LoginPage } from "@/features/auth/LoginPage";
import { RegisterPage } from "@/features/auth/RegisterPage";
import { VerifyEmailPage } from "@/features/auth/VerifyEmailPage";
import { useAuth } from "@/features/auth/useAuth";

function DashboardShellPage() {
  const { user, isAuthenticated } = useAuth();

  return (
    <div className="space-y-6">
      <section aria-labelledby="welcome-heading">
        <Card>
          <CardHeader>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <CardTitle id="welcome-heading">
                  {isAuthenticated && user
                    ? `Welcome back, ${user.full_name}`
                    : "Welcome to TaskFlow"}
                </CardTitle>
                <CardDescription>Plan smarter. Work together. Deliver faster.</CardDescription>
              </div>
              <Badge tone={isAuthenticated ? "success" : "primary"}>
                {isAuthenticated ? "Signed in" : "Wave 1 Foundation"}
              </Badge>
            </div>
          </CardHeader>
          <CardContent className="flex flex-wrap items-center justify-between gap-4">
            <p className="max-w-2xl text-sm text-ink-secondary">
              {isAuthenticated && user
                ? `Signed in as ${user.email}. Session lifecycle and workspace workflows are ready for the next milestones.`
                : "The responsive application shell, registration, email verification, and sign-in flows are active."}
            </p>
            {!isAuthenticated && (
              <div className="flex flex-wrap items-center gap-2">
                <Link to="/login">
                  <Button variant="secondary" size="sm">
                    Sign in
                  </Button>
                </Link>
                <Link to="/register">
                  <Button size="sm">Create account</Button>
                </Link>
              </div>
            )}
          </CardContent>
        </Card>
      </section>

      <section
        aria-label="Core workflow areas"
        className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3"
      >
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2 text-brand">
              <CheckSquare className="h-4 w-4" aria-hidden="true" />
              <CardTitle>My Tasks</CardTitle>
            </div>
            <CardDescription>
              Assigned work, due today, upcoming, and overdue items.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Link to="/my-tasks">
              <Button variant="secondary" size="sm">
                Open My Tasks
              </Button>
            </Link>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2 text-brand">
              <FolderKanban className="h-4 w-4" aria-hidden="true" />
              <CardTitle>Projects</CardTitle>
            </div>
            <CardDescription>
              Project overviews, Kanban boards, and structured task lists.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Link to="/projects">
              <Button variant="secondary" size="sm">
                Open Projects
              </Button>
            </Link>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2 text-brand">
              <Users className="h-4 w-4" aria-hidden="true" />
              <CardTitle>Team</CardTitle>
            </div>
            <CardDescription>Workspace membership, invitations, and RBAC roles.</CardDescription>
          </CardHeader>
          <CardContent>
            <Link to="/team">
              <Button variant="secondary" size="sm">
                Open Team
              </Button>
            </Link>
          </CardContent>
        </Card>
      </section>
    </div>
  );
}

interface SectionEmptyPageProps {
  title: string;
  description: string;
  icon: typeof LayoutDashboard;
}

function SectionEmptyPage({ title, description, icon: Icon }: SectionEmptyPageProps) {
  return (
    <EmptyState
      title={title}
      description={description}
      icon={<Icon className="h-5 w-5" aria-hidden="true" />}
      action={
        <Link to="/">
          <Button variant="secondary" size="sm">
            Back to Dashboard
          </Button>
        </Link>
      }
    />
  );
}

function AppShellOutlet() {
  return (
    <AppShell>
      <Outlet />
    </AppShell>
  );
}

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/verify-email" element={<VerifyEmailPage />} />
      <Route element={<AppShellOutlet />}>
        <Route path="/" element={<DashboardShellPage />} />
        <Route
          path="/my-tasks"
          element={
            <SectionEmptyPage
              title="No tasks assigned yet"
              description="Your personal tasks across authorized projects will appear here once task management is enabled."
              icon={CheckSquare}
            />
          }
        />
        <Route
          path="/projects"
          element={
            <SectionEmptyPage
              title="No projects available"
              description="Projects in your active workspace will appear here once workspace and project management are enabled."
              icon={FolderKanban}
            />
          }
        />
        <Route
          path="/team"
          element={
            <SectionEmptyPage
              title="No workspace members yet"
              description="Workspace members, invitations, and role controls will appear here once workspace membership is enabled."
              icon={Users}
            />
          }
        />
        <Route
          path="/settings"
          element={
            <SectionEmptyPage
              title="Account and workspace settings"
              description="Profile, password, session, and workspace settings will appear here once account management is enabled."
              icon={Settings}
            />
          }
        />
        <Route
          path="*"
          element={
            <SectionEmptyPage
              title="Page not found"
              description="The page you requested does not exist or is not accessible in this workspace."
              icon={LayoutDashboard}
            />
          }
        />
      </Route>
    </Routes>
  );
}
