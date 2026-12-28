# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [2.5.1] - 2026-12-28

### Fixed
- A command stopped by a signal keeps its exit code (130, 143, 149) when the message about it cannot be
  written because the reader of stderr has gone (`command 2>&1 | head -1`). It ended with 1.
- `install_signal_handlers()` leaves a signal alone that the caller had set to be ignored, so Ctrl+C
  no longer ends a command that a script started in the background.

### Documentation
- The system module reference names the `bitranox:coding-clean-architecture` and
  `bitranox:coding-python-clean-architecture` skills as its architecture rules, in place of a path
  that existed only on the maintainer's machine.

## [2.5.0] - 2026-11-16

### Added
- `is_gone_reader_error(exc, *, windows=...)` tells a failed write or flush whose reader went away
  (`EPIPE` everywhere, a bare `EINVAL` on Windows, where the C runtime reports a closed pipe that way)
  from a real failure.

### Fixed

- `notebooks/Quickstart.ipynb` installs the checkout it runs in, so CI's "Execute notebooks" job
  tests the commit under test. It used to install `git+https://github.com/...` every time, which is
  the pushed default branch, so a pull request's notebook run tested the code already there.
  Outside a checkout (a downloaded notebook) it still installs from GitHub.
- `run_cli` returns `config.broken_pipe_exit_code` (141) when the reader of stdout went away, and
  prints nothing. Before, `| head`-style pipelines got 1 for anything printed with `click.echo` (click's
  own `main()` turns `EPIPE` into `SystemExit(1)`), and 120 with an "Exception ignored ...
  BrokenPipeError" line for output smaller than the stream buffer, whose only write was the final
  flush, which swallowed the error. Now a `SystemExit` raised while handling such an error maps to
  141, and the final flush points a stream that fails at the null device and turns a successful run
  into 141. A command's own failure keeps its exit code. On Windows, where a closed pipe reports
  `EINVAL`, a run exited 120 or 22 with `OSError: [Errno 22]` lines, and a command's own exit code
  was lost to 120; it now behaves as on Linux. Plain click (not rich_click) raises that
  `SystemExit` outside the handler, with no error attached, so a `click.echo` in a plain click
  command still exits 1 there.

## [2.4.1] - 2026-10-12

### Added
- Python 3.15 is a supported version: declared in the classifiers, so CI and `make test-all` run it.
- `uv.lock` is committed, and `[tool.uv] exclude-newer` sets a cooldown that keeps releases younger
  than it out of the lock. CI installs exactly the locked tree on push and pull request; the nightly
  scheduled run still resolves afresh to catch upstream breakage early.

### Changed
- The install section explains why installing with uv protects against supply-chain attacks and why
  a plain `pip install` from PyPI does not.
- `rtoml` floor raised to 0.14.0 (dev extra), the first release with Python 3.15 wheels.

## [2.4.0] - 2026-10-05

### Fixed
- `cli_session()` now resolves exit codes the way `run_cli()`'s default handler does. Its handler went straight to a traceback summary plus `get_system_exit_code()`, skipping the resolver chain, so under a session a Click usage error (bad flag, unknown command) exited `1` and printed `NoSuchOption: ...` instead of exiting `2` with Click's usage message, a `ClickException` with its own `exit_code` lost it, and the `signal_specs` passed to the session runner were ignored. The session's `summary_limit`/`verbose_limit` still apply to an exception nothing else claims. CLIs built on `cli_session` now report a usage error as `2`, like Click and like `run_cli`.

### Added
- `SessionRunner`, a `Protocol` typing the callable `cli_session()` yields. The previous annotation was a union whose first member took only the command, so a type checker rejected `run(cmd, argv=[...])` and callers had to `cast` the session.

### Changed
- `README.md` is ASCII-only, and its `cli_session` section says how the session's handler resolves exit codes.
- Raised the dev tool floors.

## [2.3.4] - 2026-07-29

### Fixed
- `run_cli()` now returns the exit code a command chose with `ctx.exit(...)` instead of always reporting `0` on the non-exception path. Click is invoked with `standalone_mode=False`, which makes it *return* that code rather than raising it, and `_run_command_with_handler` discarded the value before returning a hardcoded `0`. Only the exception path could therefore produce a non-zero status, so a command that completed normally while reporting a negative *answer* - a host that did not respond, a search that found nothing, anything distinguishing "ran fine, result is no" from "failed" - silently exited `0`. `ClickCommand.main` is annotated `-> object` to match what Click actually returns. A command that simply completes still yields `0`, since Click returns `None` there.

  No released behaviour changes for existing users: a sweep of every project in this tree found no other consumer calling `ctx.exit()` with a non-zero code, no test pinned the previous behaviour, and the documented `run_cli` contract in the README already described executing the command with `standalone_mode=False` without mentioning that its result was dropped.

## [2.3.3] - 2026-07-24

### Fixed
- `print_info()` now writes via `sys.stdout.write()` instead of `print()`, and `print_exception_message()`'s `trace_back` / `length_limit` / `stream` parameters are keyword-only, along with several private `application/runner.py` helpers (`_resolve_traceback_choice`, `_render_exception_view`, `_session_config_manager`, `_install_signal_handlers_when_requested`) - closing the ruff PLR0917/FBT001 boolean-positional-argument findings that a newer ruff started reporting. All call sites (in this repo and downstream) already passed these by keyword, so this is not a breaking change.
- Replaced `typing.Callable`/`Iterable`/`Sequence`/`ContextManager` imports with their `collections.abc`/`contextlib` equivalents (ruff UP035), sorted `__all__` lists (RUF022), quoted `typing.cast()` type arguments (TC006), and moved a handful of type-checking-only imports behind `TYPE_CHECKING` (TC003) across `src` and `tests`.
- Replaced ambiguous en-dash characters in docstrings with ASCII hyphens (RUF002).

### Changed
- Added an explicit, curated `[tool.ruff.lint].select` (the fleet-standard rule set) to `pyproject.toml` instead of relying on ruff's default rule set, which had grown to roughly 900 rules on the installed ruff release and was about to make CI red on unrelated, previously-unenforced rule families. Added matching `per-file-ignores` for tests, the CLI layer, `notebooks/Quickstart.ipynb`, and `application/runner.py`'s intentionally-wide dependency-injection seams (`PLR0913`).
- Documented the three narrow places where suppressing a lint finding is correct rather than fixing it: the `SigIntInterrupt`/`SigTermInterrupt`/`SigBreakInterrupt` exception names stay as-is (`# noqa: N818`) because renaming them would break every downstream `except Sig...Interrupt`; `getattr(signal, "SIGBREAK"/"CTRL_BREAK_EVENT")` and `getattr(exc, "winerror")` stay as `getattr()` (`# noqa: B009`) because typeshed only declares those attributes on Windows/`OSError`, so direct attribute access fails pyright strict on other platforms/types; and the `echo=lambda ...` test double stays a lambda (`# noqa: PLW0108`) because `messages.append` alone cannot accept the `err` keyword the echo protocol requires.

## [2.3.2] - 2026-06-14

### Changed
- Added a `cli/typed_click.py` facade that wraps rich-click's `option` / `version_option` decorators behind explicit, fully-known signatures. This keeps the CLI layer clean under pyright 1.1.410 strict mode (which reports `reportUnknownMemberType` for rich-click's re-exported click decorators) without disabling the rule - the single `# pyright: ignore` is isolated to the facade boundary.

## [2.3.1] - 2026-04-24

### Fixed
- Replaced `Iterator[...]` with `Generator[...]` in return annotations of `@contextmanager`-decorated functions (`config_overrides`, `cli_session`, `_apply_overrides_without_restore`, `_temporary_rich_click_configuration`) to satisfy pyright 1.1.409's new deprecation check that was breaking CI.

### Security
- Refreshed pip-audit `ignore-vulns`: dropped entries whose packages are now at fixed versions; added dev/env-only exclusions for authlib (GHSA-jj8c-mmj3-mmgv), cryptography (CVE-2026-39892), lxml (CVE-2026-41066), Pillow (CVE-2026-40192), python-multipart (CVE-2026-40347), and uv (GHSA-pjjw-68hj-v9mw). None of these packages are runtime dependencies of `lib_cli_exit_tools`.

### Changed
- Bumped dev dependency minimums in `pyproject.toml` and refreshed the BMK Makefile wrapper to 2.9.1 (persistent `uv tool install`).

## [2.3.0] - 2026-02-13

### Added
- `ExitCodeStyle` enum (`str, Enum`) replacing `Literal["errno", "sysexits"]` string literals, re-exported through the public API facade.
- New `cli/` package structure splitting the monolithic `cli.py` into `group.py`, `commands.py`, and `styling.py` with backward-compatible re-exports.

### Changed
- Replaced `Mapping[str, object]` with typed `SessionOverrides` in `cli_session` and internal helpers for stricter type safety.
- Removed `_CONFIG_TRACEBACK` / `_CONFIG_TRACEBACK_FORCE_COLOR` string constants in favour of direct `SessionOverrides` key access.
- Migrated `scripts/` to external submodule; build automation now uses `uvx bmk`.
- Updated GitHub Actions CI/CD workflows and removed legacy backup workflow files.

### Security
- Added CVE-2026-1703, CVE-2026-25990, and CVE-2026-26007 to pip-audit ignore list (transitive dev dependencies, not runtime).

## [2.2.4] - 2026-01-26

### Changed
- Updated dependencies.
- Excluded `scripts/` from pyright, pytest, and CI/CD test collection.
- Ctrl-C in scripts now exits with code 130 (POSIX SIGINT convention) instead of Click's default exit code 1.

## [2.2.3] - 2025-12-17

### Fixed
- Corrected README examples to use `rich_click` instead of plain `click` for consistency with library internals.
- Fixed Example 2 (cli_session) to avoid nested `run_cli` calls.
- Fixed Example 3 (multi-command CLI) so `--traceback` flag actually controls traceback display.
- Added missing blank line in Example 4 (custom signal handlers).
- Updated `print_exception_message` API reference signature to show `trace_back=None` default.

### Changed
- Updated CLAUDE.md with correct `docs/system-design/` path and added missing `python_data_architecture_enforcement.md` guideline.
- Removed irrelevant Documentation & Translations section from CLAUDE.md.
- Updated INSTALL.md to list all three console script entry points consistently.

### Security
- Added filelock CVE-2025-68146 to pip-audit ignore list (transitive dev dependency, fix pending upstream).

## [2.2.2] - 2025-12-12

### Changed
- Replaced `tomllib`/`tomli` with `rtoml` for TOML parsing across the entire codebase and CI/CD pipelines. This provides a single, fast Rust-based implementation without version-conditional imports.

## [2.2.1] - 2025-12-11

### Added
- "Why lib_cli_exit_tools?" section in README highlighting five key benefits: correct exit codes, portable signal handling, clean error output, pipeline-friendly behaviour, and zero boilerplate.
- CLI Reference section in README with global options table and command descriptions.

### Changed
- Replaced all `--verbose` references in README examples with `--traceback` to match actual CLI option.
- Updated `cli_session` documentation to include missing `restore` parameter.
- Converted config field reference to table format with types and defaults.

### Fixed
- Added missing `traceback_force_color` configuration field to documentation.

## [2.2.0] - 2025-12-11

### Changed
- Lowered minimum Python version from 3.13 to 3.10 for broader compatibility.
- Updated ruff target-version to py310 to match the new baseline.

### Security
- Added setuptools vulnerability IDs (PYSEC-2022-43012, CVE-2024-6345, PYSEC-2025-49) to pip-audit ignore list. These are build-time dependencies managed by the CI environment, not runtime dependencies.

## [2.1.1] - 2025-12-08

### Changed
- Enforced strict data architecture by introducing TypedDict classes (`RichClickSnapshot`, `CliContextState`, `ConfigSnapshot`, `SessionOverrides`) to eliminate raw dictionary access patterns.
- Added `_is_posix_platform()` helper function to centralise platform detection and avoid string literal comparisons.
- Replaced assert-based type guards with explicit conditional checks to satisfy Bandit security scanning.

### Refactored
- Comprehensive test suite refactoring following clean architecture principles:
  - Each test now verifies exactly one behaviour with descriptive naming.
  - Added OS-specific markers (`@pytest.mark.posix_only`, `@pytest.mark.windows_only`, `@pytest.mark.os_agnostic`) for platform-aware test execution.
  - Centralised shared fixtures in `conftest.py` including `cli_runner`, `strip_ansi`, `reset_config`, and `sysexits_mode`.
  - Prefer real behaviour tests over mocks where possible, particularly for signal handling.
  - Organised tests into logical sections with clear header comments.

## [2.1.0] - 2025-10-13

### Changed
- `scripts.build` now calls `sync_metadata_module()` before invoking `python -m build`, ensuring wheels and sdists ship freshly generated metadata.
- Added an explicit CLI test covering the `--version` flag so console-script aliases stay aligned with generated constants.
- Updated README, INSTALL instructions, and the Quickstart notebook to document `lib-cli-exit-tools` as the canonical console entry point alongside its aliases.

## [2.0.0] - 2025-10-12

### Changed
- Modernised runtime and automation tooling to rely on native Python 3.13 APIs, including updated signal adapters and simplified exception rendering.
- Raised development dependency floors (codecov-cli, import-linter, bandit, pip-audit, pyright, pytest, pytest-asyncio, ruff, textual) to the latest stable releases.
- Refined documentation to reflect the current behaviour-focused test suite and active automation scripts.
- Brought script modules and metadata fallbacks back into coverage reporting and removed ad-hoc sys.path manipulation from the automation launcher.
- Adopted PEP 604 union typing throughout the CLI runner and facade helpers to underline the Python 3.13-only baseline and to keep function signatures declarative.
- Updated packaging metadata to require `build>=1.3.0`, `pytest-cov>=7.0.0`, `twine>=6.2.0`, and `hatchling>=1.27.0`, matching the latest stable releases verified via `pip index`.
- Restored real signal integration coverage and Hypothesis-backed exit-code property tests to guard regression-prone paths.

### Removed
- Retired Conda/Homebrew/Nix packaging automation and updated documentation to reflect the PyPI-only distribution path.
- Dropped legacy ImportError-based script fallbacks now that automation entry points run as a proper package.

### Documentation
- Highlighted the Python 3.13 baseline, dependency refresh, and updated CI action set in the README.
- Documented the revived signal integration suite and property-based tests in the system module reference.


## [1.6.0] - 2025-10-08

### Added
- Property-based (Hypothesis) tests covering `SystemExit` payload handling and configurable broken-pipe exit codes.
- POSIX integration test that drives a subprocess through a SIGINT to assert real signal handling behaviour.

### Changed
- Local `make test` runs skip packaging-sync enforcement unless running in CI or with `ENFORCE_PACKAGING_SYNC=1`, reducing friction for contributors.
- CLI rich-click styling now preserves coloured tracebacks when stderr supports UTF/TTY output even if stdout is piped.
- Centralised public API exports so `lib_cli_exit_tools` and its facade share a single authoritative symbol list.

### Security
- Suppress pip-audit false positive for GHSA-4xh5-x5gv-qwph until an official fixed pip build is published.

## [1.5.0] - 2025-10-08

### Added
- Configuration helpers `config_overrides` and `reset_config` so embedders can
  safely tweak and restore global CLI settings without bespoke fixtures.
- Expanded OS-aware test coverage (sysexits mappings, signal restoration, CLI
  behaviours) and rewritten specs that no longer rely on private helpers.
- CI job that executes the Quickstart notebook on Python 3.13 and validations that ensure packaging metadata stays in sync at tag time.
- Automation that keeps Conda, Homebrew, and Nix specs aligned with `pyproject.toml`, including a dedicated `--sync-packaging` mode.
- Regression tests covering `SystemExit` variants, tolerant output rendering, English signal messages, and ValueError mappings on Windows.

### Changed
- Hardened `get_system_exit_code` handling for non-integer payloads and switched OS detection to `os.name`.
- Updated `_print_output` to decode both `bytes` and `str`, trimming assertions in favour of resilient diagnostics.
- Standardised signal messages ("Aborted (SIGINT).", etc.) and cached metadata lookups in `__init__conf__`.
- Enforced an 85% coverage threshold (in line with `pyproject.toml` and Codecov settings) and removed spurious coverage pragmas to reflect the new test suite.
- Repartitioned the library into `core`, `adapters`, and `application` layers with `lib_cli_exit_tools` acting as the facade.
- `run_cli` now accepts injectable `exception_handler` and `signal_installer` hooks, and rich-click configuration is applied lazily from `main()`.

### Fixed
- Restored Pyright compatibility by typing metadata helpers against a minimal protocol.
- Removed a Ruff F401 false positive on the Quickstart notebook via per-file ignore.

### Documentation
- Expanded the README with packaging sync guidance and notebook usage notes.
- Clarified release steps in CONTRIBUTING and refreshed developer docs.

## [1.4.0] - 2025-09-26

### Changed
- Refactored packaging automation and broadened the pytest suite to cover new CLI flows.

## [1.3.1] - 2025-09-26

### Fixed
- Adjusted coloured traceback behaviour to address regressions introduced in 1.3.0.

## [1.3.0] - 2025-09-25

### Added
- Introduced Rich-powered traceback rendering for CLI failures.

## [1.2.0] - 2025-09-25

### Changed
- Switched the CLI stack to rich-click and delivered associated fixes.

## [1.1.1] - 2025-09-18

### Added
- Documentation and doctest updates for newly exposed helpers.

## [1.1.0] - 2025-09-16

### Added
- `lib_cli_exit_tools.run_cli` helper to reduce Click boilerplate (see `cli.py`).

## [1.0.3] - 2025-09-16

### Added
- `make menu` target for the Textual-powered maintenance UI.

## [1.0.2] - 2025-09-15

### Changed
- Miscellaneous internal improvements.

## [1.0.1] - 2025-09-15

### Changed
- Miscellaneous internal improvements.

## [1.0.0] - 2025-09-15

### Added
- Initial public release.

## [0.1.1] - 2025-09-15

### Added
- Placeholder for early internal work.

## [0.1.0] - 2025-09-14

### Added
- Unified package naming, tightened public API exports, and added tests for exit-code mapping and CLI behaviour.

## [0.0.1] - 2025-09-13

### Added
- Initial internal release.
