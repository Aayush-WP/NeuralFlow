# NeuralFlow — Changelog

Newest entries first. Record meaningful code, configuration, and architecture changes.

## [Unreleased]

### Added
- Initial project documentation kit.
- Initial proposed architecture and phase tracking.
- WSL2 Ubuntu development environment setup.
- Python virtual environment and dependency configuration.
- Docker Compose configuration for PostgreSQL 17 and Valkey 8.
- Environment variable templates and local configuration.
- Pytest and Ruff project configuration.

### Changed
- Updated repository file structure documentation to reflect actual files.
- Updated project status to reflect Phase 0 completion.

### Fixed
- None.

### Removed
- None.

## 2026-12-09 — Phase 0 environment and infrastructure setup

- Change:
  - Installed and configured Ubuntu 24.04.5 under WSL2.
  - Installed Git, Python development tools, Docker Engine and Docker Compose.
  - Created `.venv` and installed dependencies from `requirements.txt`.
  - Added `compose.yaml` with PostgreSQL 17 and Valkey 8.
  - Added `.env.example` and local `.env` configuration.
  - Added `pyproject.toml` with pytest and Ruff settings.
  - Updated project status and repository structure documentation.
- Reason:
  - Establish a reproducible local development environment before application implementation.
- Files:
  - `.gitignore`
  - `.env.example`
  - `compose.yaml`
  - `requirements.txt`
  - `pyproject.toml`
  - `docs/PROJECT_STATUS.md`
  - `docs/FILE_STRUCTURE.md`
- Implemented by: Joint (AI-assisted guidance; user executed setup and created configuration files).
- Reviewed by: User.
- Verification:
  - Docker containers report healthy.
  - PostgreSQL accepts connections and Python executes `SELECT 1`.
  - Valkey responds to `PING` through CLI and Python client.
  - `pip check` passes.
  - `ruff check .` passes.
  - `ruff format --check .` passes.
  - `.env` and `.venv/` are Git-ignored.
- Commit/PR: Pending.

## Entry template

```text
## YYYY-MM-DD — Short change title
- Change:
- Reason:
- Files:
- Implemented by: User / ChatGPT / [agent name] / Joint
- Reviewed by:
- Verification:
- Commit/PR:
```

This summarizes meaningful changes; Git history remains the detailed source of code changes.
