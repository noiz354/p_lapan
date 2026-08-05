# Automated Regulatory Compliance Tracker & Updater — Code Review

> **Project ID**: `008` &nbsp;|&nbsp; **Domain**: Enterprise Agentic Systems & Autonomous Workflow Engines &nbsp;|&nbsp; **Strategic Theme**: The Synthesist
> **Category**: Code Review (rank 6, Standard)
> **Tagline**: Evaluate existing code

## 1. Project Context

- **Title**: Automated Regulatory Compliance Tracker & Updater
- **ID**: `008`
- **Domain**: Enterprise Agentic Systems & Autonomous Workflow Engines
- **Target User Base**: Banking institutions, healthcare providers
- **Estimated Development Cost**: $2.0M – $4.0M
- **Impact & Core Innovation**: Agent network scanning global regulatory feeds, updating policy documents, and adjusting workflow logic.
- **Expected ROI & Financial Payback**: Prevents compliance fines; estimated 220% ROI over 12 months.

## 2. Category Focus: Code Review

Read and evaluate existing code or PRs against quality, security, performance, and architectural criteria; produce actionable findings.

For this project, code review means: **read proposed or existing code against a quality bar and produce actionable findings. The reviewer is not the author.**

## 3. Review Axes

1. **Correctness** — does the code do what it claims, on the inputs it will actually receive?
2. **Security** — authn/authz, secrets handling, injection, supply chain, model safety.
3. **Performance** — algorithmic complexity, hot-path allocations, GPU/CPU efficiency.
4. **Reliability** — error handling, retries, idempotency, partial-failure semantics.
5. **Maintainability** — readability, naming, test coverage, refactor pressure.
6. **Compliance & policy** — license, data residency, audit logging, model card completeness.
7. **Architecture fit** — does it match the design in `design.md`? if not, update both.

## 4. Tasks for Claude Code

- [ ] Read the PR description, the design doc, and the relevant category briefs before reading code.
- [ ] Walk the code path that matters most (the riskiest one), not the largest one.
- [ ] For each finding, write: location, what's wrong, why it matters, and a concrete suggested fix.
- [ ] Separate blocking findings (must fix before merge) from non-blocking suggestions.
- [ ] Verify the PR has tests; flag missing test coverage explicitly.
- [ ] Verify observability is in place for any new code path that affects SLOs.
- [ ] Approve only when the blocking list is empty or explicitly waived with rationale.

## 5. Deliverables

- PR review with categorized findings (blocking / non-blocking / question / nit).
- Follow-up issues for any non-blocking work.
- Approve / Request Changes decision with rationale.

## 6. Acceptance Criteria

- All blocking findings have a concrete fix or an explicit waiver.
- The PR has tests proportional to risk.
- Observability and roll-back considerations are addressed in the PR description.
- The review does not silently expand scope (flag scope creep, do not accept it).

## 7. Out of Scope (for this category)

- Writing the fix yourself (see `code-writing.md` or `debugging.md`).
- Redesigning the system (see `design.md`).

---

> **How to use this file**: Open this brief in Claude Code and ask it to perform the work described in the section relevant to your immediate need. The 12 category files together form the complete work program for this project; pick the one matching the work you are doing right now.
