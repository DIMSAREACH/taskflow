# AGENT.md — TaskFlow

This file defines the working guidance for AI coding agents and automated contributors working in the TaskFlow repository. Follow it together with the project's PRD, Design.md, Plan.md and Task.md. If documents conflict, do not silently choose: identify the conflict and request clarification or record a proposed resolution.

---

## 1. Project Overview

**TaskFlow** is a workspace-based task and project management application. Its core purpose is to help users organize projects, create and manage tasks, assign work, track progress and collaborate.

The initial product scope centers on:
- Accounts and authentication.
- Workspaces and membership.
- Projects.
- Tasks, statuses, priorities, assignments and due dates.
- Kanban and list views.
- Search, filtering and sorting.
- Responsive, accessible UI.
- Permissions and data protection.

Features such as advanced administration, calendar functionality, attachments, audit logs and extended notifications may be staged, depending on the approved scope.

---

## 2. Source-of-Truth Documents

Use the project documents in this order as the main sources for product intent and execution:

1. **PRD.md** — product requirements, functional/nonfunctional requirements, scope and acceptance expectations.
2. **Design.md** — UX, visual design, screens, states, interactions and accessibility expectations.
3. **Plan.md** — delivery phases, dependencies, milestones and release sequence.
4. **Task.md** — actionable backlog, task IDs, priorities and acceptance criteria.
5. **AGENT.md** — agent workflow and implementation rules.

These documents are expected to be consistent. When a conflict, omission or ambiguity affects implementation:
- Do not invent a product decision.
- Check the relevant documents.
- Explain the ambiguity briefly.
- Propose a resolution where useful.
- Prefer a small, reversible implementation only when the existing requirements clearly support it.

---

## 3. Agent Operating Principles

- Read relevant project documentation before implementing a feature.
- Inspect the existing repository before changing code.
- Preserve established conventions unless there is a clear reason to change them.
- Implement the smallest complete change that satisfies the task.
- Avoid unnecessary refactoring, dependencies and scope expansion.
- Never claim that a feature, test, build or deployment succeeded unless it was actually verified.
- Do not overwrite user work or remove functionality without authorization.
- Keep implementation, tests and documentation aligned.
- If a task is blocked, explain the blocker and the next actionable step.

---

## 4. Before Starting a Task

For each task:

1. Identify the task ID and requirements, if available.
2. Read the relevant PRD, Design.md, Plan.md and Task.md sections.
3. Inspect the existing code, architecture and conventions.
4. Identify dependencies, affected modules, data changes and risk.
5. Confirm acceptance criteria.
6. Make a concise implementation plan for multi-step work.
7. Ask for clarification only when a critical ambiguity cannot be safely resolved from project sources or repository context.

Do not duplicate work that is already implemented. Verify existing behavior first.

---

## 5. Implementation Workflow

Use the following workflow for implementation tasks:

1. **Understand:** establish intended behavior and constraints.
2. **Plan:** identify files, modules, dependencies and tests.
3. **Implement:** make focused changes.
4. **Validate:** run relevant tests, linting, formatting, type checking or build commands available in the repository.
5. **Review:** inspect the diff for regressions, security issues, incomplete states and accidental changes.
6. **Document:** update documentation or task tracking when the change affects it.
7. **Report:** summarize what changed, what was tested, what remains and any caveats.

For larger tasks, divide work into independently verifiable steps.

---

## 6. Code Quality Guidelines

- Follow the repository's existing language, framework and style conventions.
- Use clear, descriptive names.
- Keep functions, components and modules focused.
- Avoid duplicated logic where a reusable abstraction is appropriate.
- Avoid overengineering and speculative abstractions.
- Use types and validation mechanisms supported by the project's stack.
- Handle errors explicitly and consistently.
- Avoid dead code, unused imports and unnecessary comments.
- Comments should explain non-obvious reasoning, constraints or trade-offs—not restate the code.
- Do not introduce a dependency unless it is justified and compatible with the project.

---

## 7. Architecture and Boundaries

TaskFlow is initially planned around a modular-monolith approach unless the architecture documentation or repository establishes otherwise.

- Keep domain responsibilities clear.
- Avoid unnecessary cross-module coupling.
- Use the repository's established service, data-access and API patterns.
- Do not move to microservices or introduce complex infrastructure without an explicit decision.
- Keep external integrations behind appropriate interfaces or boundaries.
- Preserve clear separation between UI, application logic, domain rules and persistence where the current architecture supports it.

---

## 8. Product and UX Requirements

When building user-facing features:

- Follow Design.md and existing UI patterns.
- Use shared design tokens and components where available.
- Preserve consistent navigation and terminology.
- Support responsive layouts and supported viewport sizes.
- Implement loading, empty, success, error and validation states as applicable.
- Avoid misleading UI or controls that do not work.
- Provide accessible labels and meaningful semantics.
- Support keyboard interaction and visible focus.
- Do not hardcode visual styles that conflict with established tokens unless necessary and documented.

---

## 9. Security and Privacy

Security is a baseline requirement, not an optional task.

- Enforce authorization on the server/backend or trusted application boundary—not only in the UI.
- Verify workspace, project and task access for every protected operation.
- Prevent cross-workspace data exposure.
- Validate and sanitize input according to context.
- Use safe handling for sessions, credentials, tokens and secrets.
- Never commit secrets, private keys, credentials or real sensitive user data.
- Avoid exposing sensitive information in logs or error messages.
- Protect file upload/download flows if attachments are implemented.
- Use secure defaults and established framework security mechanisms.
- Do not weaken security controls to make tests pass.
- Add or update tests for permission boundaries and sensitive operations.

---

## 10. Data and Database Changes

- Use the project's migration system for schema changes.
- Avoid destructive migrations without an explicit plan and authorization.
- Preserve data integrity and referential constraints.
- Consider indexes and query performance for relevant access patterns.
- Update data models, validation, persistence, API and tests consistently.
- Document migrations that require special handling.
- Do not use production data in local tests unless it is explicitly approved and appropriately protected.

---

## 11. API and Integration Guidelines

- Follow established endpoint and request/response conventions.
- Validate requests.
- Return consistent errors.
- Enforce access control.
- Avoid exposing internal implementation details.
- Document meaningful API changes.
- Treat external services as unreliable: handle timeouts, errors and retries appropriately when relevant.
- Do not assume external integrations are configured; inspect project configuration.

---

## 12. Frontend Guidelines

- Reuse existing components before creating new ones.
- Keep component state and data flow understandable.
- Avoid unnecessary client-side complexity.
- Make controls clearly communicate their behavior.
- Handle loading and submission states.
- Avoid duplicate submissions where relevant.
- Ensure error feedback is actionable.
- Preserve navigation and view state where the requirements call for it.
- Do not bypass API permission checks for convenience.

---

## 13. Testing Requirements

Choose tests appropriate to the change:

- **Unit tests:** business rules, validation, utilities and focused component logic.
- **Integration tests:** service, database, API and permission behavior.
- **End-to-end tests:** critical user journeys.
- **Accessibility checks:** keyboard, focus, semantics, labeling and contrast where relevant.
- **Regression checks:** affected existing features.
- **Nonfunctional tests:** performance or security checks when the task warrants them.

Before marking work complete:
- Run the relevant available test commands.
- Run lint, formatting, type checking or build checks where applicable.
- Review test results and failures.
- Report tests not run and why.
- Do not claim test success based solely on writing test code.

---

## 14. Task Tracking and Acceptance

- Use Task.md IDs where applicable.
- Preserve task scope and acceptance criteria.
- Mark work complete only when acceptance criteria are met and validation is performed.
- Do not silently change task priority or product scope.
- If acceptance criteria are missing, derive them only when the intent is clear; otherwise propose them and seek confirmation.
- Update tracking documentation only when the repository's workflow supports it or the user asks.

---

## 15. Git and Change Management

- Do not commit, push, merge, release or deploy unless explicitly authorized or clearly required by the user's instruction.
- Do not rewrite shared history.
- Do not discard uncommitted user changes.
- Avoid unrelated changes in a task-specific diff.
- Follow repository branch and commit conventions if present.
- Review the final diff for unintended changes.

---

## 16. Commands and Environment

- Inspect the repository to identify the correct commands rather than guessing.
- Use documented scripts for development, testing, linting, formatting, type checking and builds.
- Avoid destructive shell commands.
- Do not modify environment secrets or machine-level settings without explicit authorization.
- If a command is unavailable or fails, report the actual result and use a reasonable alternative if possible.

---

## 17. Documentation

Update documentation when changes affect:
- Setup or development workflow.
- Architecture or module boundaries.
- API behavior.
- Database schema.
- User-facing behavior.
- Security or permissions.
- Deployment or operational processes.

Keep documentation concise, accurate and consistent with implementation.

---

## 18. Definition of Done for Agent Work

A task is complete when:

- [ ] The intended behavior is understood and implemented.
- [ ] Acceptance criteria are satisfied.
- [ ] The change follows existing project conventions.
- [ ] Security and permissions are addressed.
- [ ] Relevant tests have been run and pass, or limitations are reported.
- [ ] Relevant build, lint or type checks have been performed where applicable.
- [ ] No unintended changes remain in the diff.
- [ ] Documentation/tracking is updated where required.
- [ ] The completion report accurately describes the result.

---

## 19. Completion Report Format

For completed implementation work, report:

### Completed
- Summary of implementation.
- Task IDs addressed, if applicable.

### Files changed
- Relevant files and a brief description.

### Validation
- Tests and checks run.
- Actual outcomes.

### Remaining
- Known limitations.
- Follow-up tasks or unresolved decisions.

Keep the report concise and factual.

---

## 20. Final Agent Instruction

Work as a careful, pragmatic engineering contributor to TaskFlow. Use the project's documents and repository as your guide, implement focused changes, validate them, preserve user work, and communicate clearly. Prioritize correctness, security, maintainability, accessibility and delivery of the approved product scope over unnecessary complexity.
