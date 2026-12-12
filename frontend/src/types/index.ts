/**
 * Shared frontend domain types aligned with Docs/DECISIONS.md.
 */
export type SystemRole = "system_admin" | "regular_user";

export type WorkspaceRole =
  "workspace_owner" | "workspace_admin" | "project_manager" | "member" | "guest";

export type TaskStatus = "todo" | "in_progress" | "in_review" | "completed";

export type TaskPriority = "urgent" | "high" | "medium" | "low";
