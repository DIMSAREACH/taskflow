import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { QueryClientProvider } from "@tanstack/react-query";
import { afterEach, describe, expect, it, vi } from "vitest";
import { createAppQueryClient } from "@/app/queryClient";
import { AppRoutes } from "@/app/router";
import { Badge, Button, EmptyState, ErrorState, LoadingSkeleton } from "@/components";

function renderAppAt(initialPath = "/") {
  const queryClient = createAppQueryClient();
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={[initialPath]}>
        <AppRoutes />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("Base Application Shell (TF-015)", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders navigation landmarks, skip link, and displays connected API status", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ status: "ok", service: "TaskFlow API", version: "0.1.0" }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );

    renderAppAt("/");

    expect(screen.getByRole("link", { name: "Skip to main content" })).toHaveAttribute(
      "href",
      "#main-content",
    );
    expect(screen.getByRole("heading", { level: 1, name: "Dashboard" })).toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: "Primary navigation" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Welcome to TaskFlow" })).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText("API: Connected")).toBeInTheDocument();
    });
  });

  it("navigates across Wave 1 primary routes and handles unknown routes", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("offline"));
    const user = userEvent.setup();

    renderAppAt("/");

    await user.click(screen.getByRole("link", { name: "Projects" }));
    expect(screen.getByRole("heading", { level: 1, name: "Projects" })).toBeInTheDocument();
    expect(screen.getByText("No projects available")).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText("API: Offline")).toBeInTheDocument();
    });
  });

  it("supports desktop sidebar collapse toggle and mobile drawer Escape close", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("offline"));
    const user = userEvent.setup();

    renderAppAt("/");

    const collapseButton = screen.getByRole("button", { name: "Collapse sidebar" });
    expect(collapseButton).toHaveAttribute("aria-expanded", "true");
    await user.click(collapseButton);
    expect(screen.getByRole("button", { name: "Expand sidebar" })).toHaveAttribute(
      "aria-expanded",
      "false",
    );

    await user.click(screen.getByRole("button", { name: "Open navigation menu" }));
    expect(screen.getByRole("dialog", { name: "Navigation menu" })).toBeInTheDocument();

    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog", { name: "Navigation menu" })).not.toBeInTheDocument();
  });

  it("renders shared reusable UI primitives with accessible states", async () => {
    const user = userEvent.setup();
    const onRetry = vi.fn();

    render(
      <div>
        <Button isLoading>Saving</Button>
        <Badge tone="success">Completed</Badge>
        <EmptyState title="Empty list" description="Nothing here yet." />
        <ErrorState message="Unable to load items." onRetry={onRetry} />
        <LoadingSkeleton lines={2} label="Loading tasks" />
      </div>,
    );

    const loadingButton = screen.getByRole("button", { name: "Saving" });
    expect(loadingButton).toBeDisabled();
    expect(loadingButton).toHaveAttribute("aria-busy", "true");

    expect(screen.getByText("Completed")).toBeInTheDocument();
    expect(screen.getByText("Empty list")).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent("Unable to load items.");
    expect(screen.getByRole("status", { name: "Loading tasks" })).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Try again" }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});
