# Series Optimization Roadmap

> **Scope:** Internal engineering record for the cross-repo optimization work on the `rusty-conduit-series` workspace and its five member repositories. For workspace setup and cross-repo rules, see [WORKSPACE.md](WORKSPACE.md) and [DOX.md](../DOX.md).
>
> **Status (2026-11-30):** Roadmap Phases 1–4b, the engine follow-ups `F-03` to `F-08`, and the `rusty-conduit-ssh` part of `F-01` are complete. `rusty-conduit-engine` `v0.8.0` (`702643d`) is released, and all four consumers pin `tag = "v0.8.0"`. What remains is the open follow-ups in [section 4](#4-open-follow-ups). The original findings, with file and line references from the review, are in Git history (`ff0f723`).

---

## 1. Invariants and Standing Decisions

### Product invariants (must not regress)
1. **No hidden data, DNS, or connection caches.** Never cache HTTP responses, DNS lookups, or upstream client connections. `CertCache` stays the only cache in `rusty-conduit-engine`.
2. **Pure-Rust cryptography.** Keep `rustls` (`ring`), `rcgen`, and `russh` on every target. `openssl-sys` and `aws-lc-sys` must never enter `Cargo.lock`.
3. **Engine-first release discipline.** Any engine change to observable behavior or public API is recorded in `rusty-conduit-engine/docs/DIVERGENCE-LEDGER.md`, verified with `--locked` and `--no-default-features`, tagged, and then pinned uniformly across all four consumers.

### Decisions that stand
1. **Shared CLI, test, and importer code lives behind opt-in engine features, not in a sixth repository.** `cli-support` (`fdlimit`, `preflight`, `shutdown_signal`, `app_version!`, shared `[mitm]` / `[logging]` file sections), `test-support`, and `import` (the AirSwitch / ZeroOmega / SwitchyOmega `.bak` importer). Default engine builds stay free of CLI dependencies, and the engine has no normal `clap` or `toml` dependency: `cli-support` needs only `rlimit`, `libc`, and tokio `signal`, and its `shared_cli_flags!` macro expands against each CLI's own `clap` (`clap` is an engine dev-dependency, for the macro's test).
2. **Passive upstream cooldown on failover chains**, 3 s by default, `0s` disables. A failed primary in a multi-target chain is skipped during the window, with one probe once it ends. Single-target routes never skip, and nothing is cached.
3. **The GUI runs only the v2 Proxy/Tunnel stack.** The one-way v1 → v2 data migration (`migrate_v2.rs`, `migration.rs`) stays, so old saves still load.
4. **The GUI's Rust ↔ TypeScript IPC contract is hand-written and checked**, not generated (no `specta` or `ts-rs`). `src-tauri/ui/src/lib/commands.ts` maps every command to its result type; a Rust test keeps it in step with the command registry; CI type-checks real IPC responses against it.

### Declined during execution (do not re-propose without new evidence)
| Proposal (original ID) | Why it was declined |
| :--- | :--- |
| Bounded `mpsc::channel<Bytes>` for the GUI's `NestedTransport` (`P-15`) | A bounded writer deadlocks the SSH hop chain. |
| Pre-resolved `TunnelForwardDialer` (`P-15`) | Running Proxies would keep stale Tunnel settings after an edit. |
| Cached `Socks5Dialer` in the GUI's `OpenSshDialer` (`P-15`) | Dropped in Phase 4b planning. |
| `tauri.conf.json` `beforeDevCommand` / `beforeBuildCommand` (`M-05`) | `release.yml` builds the frontend in its own step, and `npm run dev` is the browser mock mode. |
| Capture the port when `OpenSshSupervisor::start` gets `socks_port == 0` (`B-03`) | Unreachable: `TunnelManager` always resolves a real port first. |
| `aho-corasick` dependency and pre-resolved per-rule counters (`P-09`) | No new dependencies; keyword rules keep their substring scan; the counter change was skipped as not worth it. |

---

## 2. Completed Work

| Phase | Items | Landed in |
| :--- | :--- | :--- |
| 1 — Build profiles and standalone fixes | `P-01`, `P-02`, `B-02`, `B-04`, `B-05`, `B-09` (banners, contract tests), `B-10`, `B-11`, `B-12`, `M-06`; Linux part of `B-03`; `P-12` (`libc::kill`, reconnect jitter); `M-05` (GUI Rust cache, CLI crypto gate) | `rusty-conduit` `fcc6cd4`, `rusty-conduit-ssh` `4753a67`, `rusty-conduit-switch` `60eb328`, `rusty-conduit-gui` `f0e5d01`, workspace `943c64d` |
| 2 — Engine resilience, latency, throughput | `B-01`, `B-06`, `P-03`–`P-08`, `P-10` | engine `39548ae` |
| 3a — Engine API and router indexing | `M-01` (`cli-support`, `test-support`), `M-02` engine side (`Serialize`, `import`), `B-08`, `P-09`, `B-07` engine support, compile-once routing | engine `55330cd`, `05485a4`, `c2f1f8b`, `71d62a7`; tag `v0.7.0` |
| 3b — Consumers adopt the engine | `P-11`, `B-07`, `M-01` deduplication, `M-02` in the GUI (engine routing types, engine importer, `notify` watcher) | `rusty-conduit` `7b77f3e`, `rusty-conduit-ssh` `b1d2a90`, `rusty-conduit-switch` `623d43b`, `rusty-conduit-gui` `ab9cb52` |
| 4a — Retire the GUI's v1 runtime | `M-03` | `rusty-conduit-gui` `30b55e7` |
| 4b — GUI IPC and runtime | `P-13`, `P-14`, `P-15` (relay caps and timeouts, typed `NotConnected`), `M-04` | `rusty-conduit-gui` `171db3c` |
| Engine follow-ups | `F-03` (`shared_cli_flags!`), `F-04` (engine `reverse` module), `F-05` (`#[non_exhaustive]` option structs), `F-06` (compiled filter on direct dials), `F-07` (`PinnedRouting`), `F-08` (table-wide rule index), and dropping `with_mitm`'s unused flag; Divergence Ledger `M-23`–`M-28` | engine `702643d`, tag `v0.8.0`; consumers adopt it in goal `20261129-adopt-engine-v0-8-0` |
| `F-01`, CLI part | `rusty-conduit-ssh` parent-death guard (`src/parent_death.rs`): Linux `PR_SET_PDEATHSIG`, macOS forked watchdog, Windows kill-on-close Job Object; `tests/parent_death.rs` verified on all three platforms | `rusty-conduit-ssh` `36c09bd` (goal `20261130-parent-death-watchdogs`) |

Each repository's completed Goal Ledger, kept in its history, has the per-phase evidence and review.

---

## 3. How to Pick Up a Follow-up

Run `scripts/bootstrap.sh --check` first. Start one Goal Ledger per repository that owns the change, and commit only in that repository. Any future engine change goes through the engine-first release discipline above. `F-01` and `F-02` need Windows and macOS builds and tests that the usual development machine cannot run; plan them around CI runners on those platforms.

### Operational notes (from the roadmap sessions)
- **Starting a repository:** `scripts/bootstrap.sh --check` from the workspace root, then the `goal-ledger-resume` skill in the member repository (or draft a new ledger there).
- **Executor:** the `herdr-subagent` skill with opencode. Ornith apex (`remote-lm/ornith-1.5-35b-a3b-apex-mtp`) is opencode's default model: `herdr-subagent.sh spawn <name> opencode --cwd <member repo>`. Neon medium needs `--env 'OPENCODE_CONFIG_CONTENT={"model":"cliproxyapi/neon",...}' -- --standalone`.
- **Coaching a small executor:** the planner implements and checks each phase in a scratch worktree (`git worktree add --detach /tmp/<scratch>`, its own `CARGO_TARGET_DIR`, a symlinked `node_modules`), saves the diff as a patch, and writes each sub-task as `git apply --include=<path> <patch>` plus a check. Review is `git diff <executor close commit> <scratch commit> -- . ':!.goal-ledger'` (empty means identical) plus re-running the phase's `## Verify`. One sub-task per turn; review every turn. Seen so far: miscounted test lines, duplicated ledger blocks, `Owner` values the validator rejects, missed errors in unexpected files, an amended close commit, and log lines inserted above earlier entries.
- **opencode in a member repository:** its shell may start in the workspace root even with `--cwd`, and then reads the workspace's own ledger. Tell it to start every command with `cd <member repo> && ` and to use absolute paths.
- **Waiting on a delegate:** wait on the exact report path that `herdr-subagent.sh prompt` prints, never a glob or the newest file; an older report makes the wait return at once.
- **Merge pattern:** `goal-ledger(complete)` on the goal branch, then `git merge --squash` into `main` as one commit with the `Goal-ID` trailer, then delete the goal branch. Push only when asked, and never automate a squash of a pushed branch.
- **GUI:** never run `cargo fmt`. `src-tauri/ui/dist/` is tracked, so rebuild and commit it with source changes. Full gate from the repo root:
  ```sh
  cargo clippy --workspace --all-targets --locked -- -D warnings && cargo test --workspace --locked && python3 scripts/check-pure-rust-crypto.py && uv run -q --no-project --with pyyaml python3 scripts/validate-release-config.py && RUSTFLAGS="--cfg conduit_check_tauri_tray" cargo check -p rusty-conduit-gui --tests --features tauri/tray-icon --locked && CONDUIT_IPC_FIXTURES_DIR="$PWD/src-tauri/ui/src/lib" cargo test -p rusty-conduit-gui --lib --locked commands::tests::every_ && (cd src-tauri/ui && npm run check && npm test && npm run build) && git diff --exit-code -- src-tauri/ui/dist
  ```
- **GUI manual UI checks without a browser tool:** headless Chrome with `--remote-debugging-port=9333` and a Node CDP script against `npx vite --port 5199` (mock mode). Read text with `textContent`, because CSS uppercases `innerText`. To count IPC calls, install a recording `window.__TAURI_INTERNALS__` before load whose `invoke` forwards to `mockInvoke` from `/src/lib/mock.ts`.
- **Checking consumers against an unreleased engine:** in a scratch consumer worktree, put the patch in an untracked `.cargo/config.toml` (`[patch."https://github.com/jpbaking/rusty-conduit-engine"]` with `rusty-conduit-engine = { path = "…/rusty-conduit-engine" }`). `cargo --config <patch> clippy` loses the patch, because `clippy` is an external subcommand. Run the gate without `--locked` there and save the diff without `Cargo.lock`.
- **Claude Code delegates:** a `claude` herdr delegate stops at a folder-trust prompt in a folder it has not been trusted in; trust the member repo once before delegating.
- **Windows checks from macOS:** `ring` cannot be cross-checked for MSVC without the Windows SDK headers, so use MinGW: `brew install mingw-w64`, `rustup target add x86_64-pc-windows-gnu`, then `cargo clippy --all-targets --locked --target x86_64-pc-windows-gnu -- -D warnings`. This type-checks Windows-only code (`windows-sys` is the same API on both targets); running it still needs a Windows host or CI.
- **Linux checks from macOS:** `docker run --rm -v <workspace>:/ws -w /ws/<repo> -e CARGO_TARGET_DIR=/tmp/target rust:1-bookworm sh -c 'rustup component add clippy && ...'`. The GUI crate needs WebKitGTK, so only its non-Tauri crates build there.

---

## 4. Open Follow-ups

| ID | Priority | Repo | Origin | Summary |
| :--- | :--- | :--- | :--- | :--- |
| `F-01` | Medium | `rusty-conduit-gui` | `B-03` | macOS and Windows parent-death watchdogs for `ssh` children (the CLI part is done) |
| `F-02` | Medium | `rusty-conduit-gui` | `B-03` | Owner-only DACLs on Windows agent pipes and runtime directories |
| `F-09` | Low | `rusty-conduit-ssh` | `P-12` | Brief hold during reconnects instead of failing dials |
| `F-10` | Low | 3 CLIs | `M-05` | Docker BuildKit cache mounts and builder/runtime distro alignment |
| `F-11` | Low | `rusty-conduit-gui` | `M-05` | Prebuilt `tauri-cli` in the release workflow |
| `F-12` | Low | 3 CLIs | `M-05` | Shared CI and release workflow templates |

### `F-01` — macOS and Windows parent-death watchdogs for `ssh` children
- **State:** Done in `rusty-conduit-ssh` (`src/parent_death.rs`, see section 2). In the GUI, `conduit-openssh` (`src/orphan.rs`) still guards only Linux and sweeps stale `rc-*` runtime directories at startup. On macOS and Windows, a GUI `ssh` child still outlives a parent killed by `SIGKILL`, a crash, or the OOM killer, keeps its remote `-R` ports, and makes the next start fail with `ExitOnForwardFailure=yes`.
- **Approach:** Reuse the CLI's proven designs. macOS: fork a watchdog between fork and exec (close fds >= 3 first, because std's exec-status pipe is among them; `setsid`; `kqueue` `NOTE_EXIT` on the parent and on `ssh`; `SIGTERM`, then `SIGKILL`). The forked watchdog carries the program's name, so `pkill -9` by name kills it too. Windows: a kill-on-close Job Object the process joins at startup. Cover both with a kill-the-parent test like the CLI's `tests/parent_death.rs`; the GUI's CI already runs on `windows-latest` and `macos-latest`.

### `F-02` — Owner-only DACLs on Windows agent pipes and runtime directories
- **State:** The GUI's `IsolatedAgentServer` creates its Windows named pipes with default `NULL` security attributes (`crates/conduit-openssh/src/agent_server.rs`), so other local accounts may be able to connect to the per-Tunnel SSH agent. Runtime directories have the same gap.
- **Why deferred:** Same as `F-01`: no Windows build or test environment.
- **Approach:** Create pipes and runtime directories with a security descriptor that grants access only to the current user's SID. Add a Windows test that a second account (or a restricted token) is refused.

### `F-09` — Brief hold during reconnects in `rusty-conduit-ssh`
- **State:** While the `ssh` child reconnects, `Socks5UpstreamDialer::connect` (`src/net.rs`) fails immediately, so requests during a short reconnect get errors. This optional part of `P-12` was not started.
- **Approach:** Wait for `TunnelState::Ready`, bounded by the request's connect timeout, before failing. Keep the current immediate failure when the tunnel is stopped rather than reconnecting.

### `F-10` — Docker BuildKit cache mounts and builder/runtime distro alignment
- **State:** The CLI Dockerfiles build in `rust:1-bookworm` and run on `ubuntu:26.04`, without BuildKit cargo cache mounts.
- **Why deferred:** Low value today. The CI Docker job already uses the GitHub Actions layer cache, and binaries built against bookworm's older glibc run on the newer runtime.
- **Trigger:** Revisit if engine tag bumps make Docker builds slow (cold rebuilds of the dependency tree), or if the glibc gap ever breaks a binary.

### `F-11` — Prebuilt `tauri-cli` in the GUI release workflow
- **State:** `rusty-conduit-gui/.github/workflows/release.yml` still runs a pinned `cargo install tauri-cli`. `Swatinem/rust-cache` caches `~/.cargo/bin`, so it is cheap after the first run.
- **Trigger:** Switch to `taiki-e/install-action` or `@tauri-apps/cli` from `node_modules` if cache misses make releases slow.

### `F-12` — Shared CI and release workflow templates for the CLIs
- **State:** Not started. Each CLI now enforces the tag-vs-`Cargo.toml` guard and the pure-Rust crypto check in its own workflows, so a shared template would reduce maintenance only.
- **Approach:** A reusable workflow (`workflow_call`) in one repository, called by the three CLIs, covering lint, test, the crypto check, the tag guard, and `CARGO_NET_GIT_FETCH_WITH_CLI=true`.
