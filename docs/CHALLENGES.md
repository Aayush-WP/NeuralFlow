# NeuralFlow — Challenges, Debugging and Lessons

Record actual issues. Do not guess root causes or claim a fix is verified until tested.

Statuses: OPEN, INVESTIGATING, FIXED, DEFERRED, WONTFIX.

## CH-001 — WSL2 virtualization/service initialization failure

- Date discovered: 2026-12-09
- Status: FIXED
- Phase/component: Phase 0 / Windows WSL2 environment
- Reported by: User
- Environment and versions: Windows 11 Home Single Language, WSL 3.0.5, Windows build 26300.9974.
- Expected behaviour: WSL2 should initialize and launch an Ubuntu distribution.
- Actual behaviour: WSL initially reported a virtualization-related startup problem; the `vmcompute` service was unavailable.
- Reproduction steps: Attempt to initialize or launch WSL during initial setup.
- Error/logs: WSL reported virtualization was not enabled; `vmcompute` service was initially missing.
- Investigation: Hardware virtualization was enabled. WSL and VirtualMachinePlatform features were enabled. Windows servicing/reboot work was completed; `sfc /scannow` reported no integrity violations.
- Confirmed root cause: Not conclusively isolated.
- Fix: Completed Windows servicing/reboot work. The `vmcompute` service subsequently became available, and Ubuntu 24.04.5 installed successfully.
- Files changed: Windows/WSL configuration; outside repository.
- Implemented by: User, with ChatGPT-assisted troubleshooting.
- Verification/test: Ubuntu installed and launched under WSL2; Linux kernel reported as WSL2.
- Prevention or lesson: Verify Windows virtualization features, hypervisor availability and required services before diagnosing application-level WSL issues.
- Related commit/decision: None.

## CH-002 — Docker non-root access configuration

- Date discovered: 2026-12-09
- Status: FIXED
- Phase/component: Phase 0 / Docker environment
- Reported by: User
- Environment and versions: Ubuntu 24.04 under WSL2; Docker Engine 29.10.1.
- Expected behaviour: Run Docker commands without prefixing every command with `sudo`.
- Actual behaviour: Docker commands initially required elevated privileges.
- Reproduction steps: Run a Docker command as the normal Linux user before group membership was configured.
- Error/logs: Permission-related access to the Docker daemon socket.
- Investigation: Docker Engine was installed inside WSL. The user was added to the `docker` group.
- Confirmed root cause: The user's account did not initially have Docker group access.
- Fix: Ran `sudo usermod -aG docker $USER`, then refreshed group membership using `newgrp docker`.
- Files changed: Linux group membership; outside repository.
- Implemented by: User, with ChatGPT-assisted guidance.
- Verification/test: `groups` included `docker`; `docker run hello-world` succeeded without `sudo`.
- Prevention or lesson: Group membership changes require a refreshed login session or shell. Membership in the Docker group grants effectively root-level privileges.
- Related commit/decision: D-008.

## CH-003 — python-dotenv automatic discovery assertion in heredoc

- Date discovered: 2026-12-09
- Status: FIXED
- Phase/component: Phase 0 / Python configuration and connectivity test
- Reported by: User
- Environment and versions: Python 3.12.3; python-dotenv 1.2.4.
- Expected behaviour: Load environment variables from the project `.env` file in a Python connectivity test.
- Actual behaviour: Calling `load_dotenv()` without a path raised an `AssertionError`.
- Reproduction steps: Execute Python using a shell heredoc and call `load_dotenv()` without specifying a file path.
- Error/logs: `AssertionError` in `dotenv/main.py`, in `find_dotenv()`.
- Investigation: Automatic `.env` discovery attempted to inspect the Python call stack and failed in this execution context.
- Confirmed root cause: Automatic path discovery was incompatible with this heredoc execution context.
- Fix: Specify the path explicitly using `load_dotenv(dotenv_path=Path(".env"))`.
- Files changed: No permanent application file changed; temporary terminal test only.
- Implemented by: User executed the correction; ChatGPT supplied it.
- Verification/test: PostgreSQL `SELECT 1` and Valkey `PING` both succeeded from Python.
- Prevention or lesson: Prefer explicit environment-file paths in scripts and nonstandard execution contexts.
- Related commit/decision: None.

## CH-004 — Virtual environment deactivated after newgrp

- Date discovered: 2026-12-09
- Status: FIXED
- Phase/component: Phase 0 / Shell environment
- Reported by: User
- Environment and versions: Ubuntu 24.04 under WSL2; Python 3.12.3.
- Expected behaviour: Continue working with `.venv` active after refreshing Docker group membership.
- Actual behaviour: The new shell created by `newgrp docker` did not retain the previous virtual environment activation.
- Reproduction steps: Activate `.venv`, then execute `newgrp docker`.
- Error/logs: Shell prompt no longer showed the `.venv` environment.
- Investigation: `newgrp` started a new shell session.
- Confirmed root cause: The new shell did not inherit the previous shell's virtual environment activation state.
- Fix: Reactivate using `source .venv/bin/activate`.
- Files changed: None.
- Implemented by: User.
- Verification/test: Prompt showed `(.venv)` again; subsequent Python package commands worked.
- Prevention or lesson: After switching shells or refreshing login groups, verify the active Python interpreter and reactivate the virtual environment when necessary.
- Related commit/decision: None.

## CH-005 — PostgreSQL integration unavailable in coding shell

- Date discovered: 2026-12-09
- Status: FIXED
- Phase/component: Phase 1 M2 / integration verification
- Reported by: Codex
- Environment and versions: WSL project shell; Docker Compose configuration is present.
- Expected behaviour: PostgreSQL Compose service should be reachable for migration and readiness tests.
- Actual behaviour: At discovery, Docker commands could not connect because `/var/run/docker.sock` was unavailable to the coding shell.
- Reproduction steps: Run `docker compose ps` or execute the M2 integration test.
- Error/logs: `permission denied while trying to connect to the Docker API at unix:///var/run/docker.sock`; integration test skips after connection failure.
- Investigation: A retry with approved Docker daemon access listed both services as healthy.
- Confirmed root cause: The original coding shell lacked Docker daemon permissions; the existing service itself was healthy.
- Fix: Used approved Docker daemon access; no Docker reinstall or configuration change was needed.
- Files changed: None for the environment issue.
- Implemented by: Unknown / environment-dependent.
- Verification/test: `docker compose ps` showed PostgreSQL 17 healthy. `.venv/bin/python -m pytest tests/integration -q -rs` passed (7 tests); `.venv/bin/python -m pytest -q -rs` passed (42 tests, including integration).
- Prevention or lesson: Distinguish code verification from infrastructure verification and do not claim integration tests pass when the service is unavailable.
- Related commit/decision: D-015.

## CH-006 — FastAPI TestClient transport hangs in current environment

- Date discovered: 2026-12-09
- Status: FIXED
- Phase/component: Phase 1 M2 / unit-test HTTP transport
- Reported by: Codex
- Environment and versions: FastAPI 0.166.0, Starlette 1.10.0, HTTPX 0.29.0, AnyIO 4.16.0, Python 3.12.3; verified with `httpx2` 2.18.1.
- Expected behaviour: A minimal FastAPI `TestClient` request should return promptly.
- Actual behaviour: In the restricted coding sandbox, a minimal unrelated FastAPI app hangs when calling `TestClient.get()` before the route executes. The same test passes outside the sandbox.
- Reproduction steps: Create a one-route FastAPI app and call `TestClient(app).get("/x")`.
- Error/logs: Under sandbox execution, the request blocks in AnyIO's blocking portal. Starlette also warned that the HTTPX fallback is deprecated.
- Investigation: The request hung inside the sandbox even after installing Starlette's preferred `httpx2` client. The same `TestClient` requests passed when run with approved unsandboxed execution, identifying the sandbox as the source of the hang.
- Confirmed root cause: Restricted sandbox execution interfered with Starlette's blocking test-client portal; this was not an application route or dependency defect.
- Fix: Added `httpx2` as the test client dependency, and ran HTTP transport tests outside the sandbox.
- Files changed: `requirements.txt`, `tests/unit/test_http_api.py`.
- Implemented by: Codex / GPT-6.
- Verification/test: Actual `/healthz`, `/readyz`, and cancellation HTTP 409 requests passed outside the sandbox; the full suite passed (44 tests).
- Prevention or lesson: Run Starlette `TestClient` coverage outside this restricted sandbox when its blocking portal hangs.
- Related commit/decision: None.

## Reusable lessons

- CH-001: Check virtualization features and required Windows services before troubleshooting WSL distributions.
- CH-002: Refresh the shell after changing Linux group membership; understand Docker group privileges.
- CH-003: Use explicit `.env` paths when automatic discovery fails in scripts or heredocs.
- CH-004: Recheck virtual environment activation after starting a new shell.
- CH-005: Verify Docker daemon/socket access before reporting PostgreSQL integration results.
- CH-006: Treat HTTP client/ASGI transport compatibility as a separate test-infrastructure concern.

## Current implementation issues

No M2–M5 verification blockers remain. CH-005 PostgreSQL integration and CH-006 HTTP transport issues are resolved.

## Issue template

```text
## CH-XXX — Short issue title
- Date discovered:
- Status:
- Phase/component:
- Reported by:
- Environment and versions:
- Expected behaviour:
- Actual behaviour:
- Reproduction steps:
- Error/logs:
- Investigation:
- Confirmed root cause:
- Fix:
- Files changed:
- Implemented by:
- Verification/test:
- Prevention or lesson:
- Related commit/decision:
```

Add reusable lessons after resolution and link them to the challenge ID.
