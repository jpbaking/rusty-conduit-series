# Series Optimization Roadmap

> **Scope:** Internal engineering record for the cross-repo optimization work on the `rusty-conduit-series` workspace and its five member repositories. For workspace setup and cross-repo rules, see [WORKSPACE.md](WORKSPACE.md) and [DOX.md](../DOX.md).
>
> **Status (2026-11-30):** Roadmap Phases 1–4b and every follow-up, `F-01` to `F-12`, are complete. `rusty-conduit-engine` `v0.8.0` (`702643d`) is released, and all four consumers pin `tag = "v0.8.0"`. No follow-up remains open ([section 4](#4-open-follow-ups)).
>
> **Not pushed yet:** `F-10` is on each repo's local `main` only: engine `c9d353d`, `rusty-conduit` `5403d6d`, `rusty-conduit-ssh` `a7c9883`, `rusty-conduit-switch` `282132d`. Push the engine first, then the three CLIs (their CI calls the engine at `c9d353d`), then this workspace.
>
> **Pushed (2026-11-30):** `F-09`, `F-11`, and `F-12` are on GitHub (engine `171df61`, `rusty-conduit` `d97249b`, `rusty-conduit-ssh` `299cc8a`, `rusty-conduit-switch` `2133189`, `rusty-conduit-gui` `c0c61c1`), and CI passed in every repo, including the three CLIs' first runs through the shared `cli-ci.yml`. When the shared workflows change again, push the engine before bumping the CLI pins.
>
> **Unreleased:** `rusty-conduit-ssh` is three commits past `v2.4.0` (`F-01`; `F-09` with `F-12`; `F-10`), and `rusty-conduit-gui` is two commits past `v0.2.0-beta.9` (`F-01`/`F-02`, then `F-11`). `F-11` and `F-12` change only CI and release workflows, so `rusty-conduit`, `rusty-conduit-switch`, and the engine need no release for them. `F-10` changes no code either, but the next release of each CLI is the first whose Linux binaries are built on Ubuntu 22.04 and run without a glibc warning on Debian 12 and Ubuntu 22.04 (`v2.4.0` warns there on every launch). Releasing (version bump, tag, release workflow) is a separate decision for the user; check `git log <latest tag>..main` in each repo first, in case more has landed since. The first tagged release of each CLI is also the first real run of the shared `cli-release.yml`. The original findings, with file and line references from the review, are in Git history (`ff0f723`).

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
4. **One CI and release pipeline for the three CLIs, hosted in the engine.** `rusty-conduit-engine/.github/workflows/cli-ci.yml` and `cli-release.yml` are `workflow_call`-only; each CLI's `ci.yml` and `release.yml` call them at one full commit SHA, the same in all three (`scripts/check-workspace.py` checks it). A pipeline change lands in the engine, is pushed, and then the pin is bumped in all three CLIs together; it needs no engine release. The GUI keeps its own workflows.
5. **The GUI's Rust ↔ TypeScript IPC contract is hand-written and checked**, not generated (no `specta` or `ts-rs`). `src-tauri/ui/src/lib/commands.ts` maps every command to its result type; a Rust test keeps it in step with the command registry; CI type-checks real IPC responses against it.

### Declined during execution (do not re-propose without new evidence)
| Proposal (original ID) | Why it was declined |
| :--- | :--- |
| Bounded `mpsc::channel<Bytes>` for the GUI's `NestedTransport` (`P-15`) | A bounded writer deadlocks the SSH hop chain. |
| Pre-resolved `TunnelForwardDialer` (`P-15`) | Running Proxies would keep stale Tunnel settings after an edit. |
| Cached `Socks5Dialer` in the GUI's `OpenSshDialer` (`P-15`) | Dropped in Phase 4b planning. |
| `tauri.conf.json` `beforeDevCommand` / `beforeBuildCommand` (`M-05`) | `release.yml` builds the frontend in its own step, and `npm run dev` is the browser mock mode. |
| Capture the port when `OpenSshSupervisor::start` gets `socks_port == 0` (`B-03`) | Unreachable: `TunnelManager` always resolves a real port first. |
| `aho-corasick` dependency and pre-resolved per-rule counters (`P-09`) | No new dependencies; keyword rules keep their substring scan; the counter change was skipped as not worth it. |
| `taiki-e/install-action` for the GUI's Tauri CLI (`F-11`) | It has no `tauri-cli` manifest, and Tauri's binstall metadata expects a `.tgz` for `aarch64-apple-darwin` while the release ships a `.zip`, so `macos-latest` would compile from source. The npm `@tauri-apps/cli` is used instead. |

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
| `F-01`, CLI | `rusty-conduit-ssh` parent-death guard (`src/parent_death.rs`): Linux `PR_SET_PDEATHSIG`, macOS forked watchdog, Windows kill-on-close Job Object; `tests/parent_death.rs` verified on all three platforms | `rusty-conduit-ssh` `36c09bd` (goal `20261130-parent-death-watchdogs`) |
| `F-09` | `rusty-conduit-ssh`: while the supervisor reconnects, a dial waits for `Ready` within its connect timeout (wait and SOCKS handshake share one deadline) and fails at once once the supervisor has stopped; unit and integration tests; advanced guide table | `rusty-conduit-ssh` `299cc8a` (goal `20261130-reconnect-hold-and-shared-workflows`) |
| `F-11` | `rusty-conduit-gui`: `@tauri-apps/cli` `2.12.6` pinned exactly as a UI dev dependency; `release.yml` and `docs/RELEASING.md` run `src-tauri/ui/node_modules/.bin/tauri` instead of `cargo install tauri-cli` | `rusty-conduit-gui` `c0c61c1` (goal `20261130-tauri-cli-from-npm`) |
| `F-12` | Engine `cli-ci.yml` / `cli-release.yml` (binary name as the only input, `CARGO_NET_GIT_FETCH_WITH_CLI`, per-job permissions); the three CLIs call them at `171df61`; `check-workspace.py` checks the pins agree | engine `171df61` (goal `20261130-cli-workflow-templates`), `rusty-conduit` `d97249b`, `rusty-conduit-ssh` `299cc8a`, `rusty-conduit-switch` `2133189` (goal `20261130-shared-cli-workflows` in each CLI) |
| `F-10` | Preventive. The shared `cli-release.yml` builds Linux binaries on `ubuntu-22.04` / `ubuntu-22.04-arm` and fails if one needs a glibc newer than `GLIBC_FLOOR` 2.35 (the `v2.4.0` binaries need 2.39 and warn on every launch on Debian 12 and Ubuntu 22.04; a 22.04 build needs 2.34). Each CLI Dockerfile compiles dependencies into a BuildKit cache mount and copies them into the layer (an engine bump: 8.8 s instead of 14.7 s locally; CI unchanged, since it starts with an empty mount). The builder/runtime distro split was left as is: building on older bookworm and running on newer Ubuntu is the safe direction, and the published image packages the release binaries | engine `c9d353d` (goal `20261130-glibc-floor`), `rusty-conduit` `5403d6d`, `rusty-conduit-ssh` `a7c9883`, `rusty-conduit-switch` `282132d` (goal `20261130-docker-cache-and-glibc-floor` in each CLI) |
| `F-01` GUI, `F-02` | `conduit-openssh`: macOS forked watchdog in `orphan::guard_command` for the main `ssh` (Windows already used per-child Job Objects); `orphan::parent_kill_tests` on all three platforms; new `src/win_acl.rs` creates Windows agent pipes and runtime directories with a protected, current-user-only DACL, with read-back tests | `rusty-conduit-gui` `c484300` (goal `20261130-gui-orphan-guard-and-pipe-acls`) |

Each repository's completed Goal Ledger, kept in its history, has the per-phase evidence and review.

---

## 3. How to Pick Up a Follow-up

Run `scripts/bootstrap.sh --check` first. Start one Goal Ledger per repository that owns the change, and commit only in that repository. Any future engine change goes through the engine-first release discipline above.

### Operational notes (from the roadmap sessions)
- **Starting a repository:** `scripts/bootstrap.sh --check` from the workspace root, then the `goal-ledger-resume` skill in the member repository (or draft a new ledger there).
- **Executor:** the `herdr-subagent` skill with opencode. Nemotron (`remote-lm/nvidia-nemotron-3.5-bolt-74b-a9b-24gb`) is opencode's default model: `herdr-subagent.sh spawn <name> opencode --cwd <member repo>`. Other models (Ornith apex `remote-lm/ornith-1.5-35b-a3b-apex-mtp`, Neon `cliproxyapi/neon`) need `--env 'OPENCODE_CONFIG_CONTENT={"model":"<provider>/<model>"}' -- --standalone`.
- **Coaching a small executor:** the planner implements and checks each phase in a scratch worktree (`git worktree add --detach /tmp/<scratch>`, its own `CARGO_TARGET_DIR`, a symlinked `node_modules`), saves the diff as a patch, and writes each sub-task as `git apply --include=<path> <patch>` plus a check. Review is `git diff <executor close commit> <scratch commit> -- . ':!.goal-ledger'` (empty means identical) plus re-running the phase's `## Verify`. One sub-task per turn; review every turn. Seen so far: miscounted test lines, duplicated ledger blocks, `Owner` values the validator rejects, missed errors in unexpected files, an amended close commit, and log lines inserted above earlier entries (Ornith); skipped begin and close commits, `Status: completed`, a blank line inside the trailer block, empty `## Evidence`, and writing the phase mirror into the planner-only `Goal status` line (Nemotron). Nemotron's file changes always matched the scratch commit. What fixed its bookkeeping: prepared commit message files (`git commit -F <file>`), and a prompt that names each ledger edit, including "never edit `Goal status`; the mirror is your line under `## Phases`". Run the validator after every phase, not only at Gate D.
- **Docker cache mounts:** a mount's contents are not part of BuildKit's layer cache key, and CI never restores them, so test the CI path by pointing the mount at an unused `id` (an empty mount) rather than pruning the builder. Run `docker buildx du --verbose` to see mounts (type `exec.cachemount`).
- **Testing on old glibc:** `docker run --rm --platform linux/amd64 -v <dir>:/w debian:bookworm /w/<binary> --version`; check a binary's needs with `readelf -V -W <binary> | grep 'Name: GLIBC_'`.
- **Linting workflows:** `docker run --rm -v "$PWD:/repo" --workdir /repo rhysd/actionlint:1.7.7 .github/workflows/*.yml`. Version 1.7.7 does not know the `windows-11-arm` runner label, so add `-ignore 'label "windows-11-arm" is unknown'` where it is used; the GUI's `release.yml` also needs `-ignore SC2086` for its intentional `$RUST_TARGETS` / `$STAGE_ARGS` word splitting.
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
- **Windows checks from macOS:** `ring` cannot be cross-checked for MSVC without the Windows SDK headers, so use MinGW: `brew install mingw-w64`, `rustup target add x86_64-pc-windows-gnu`, then `cargo clippy --all-targets --locked --target x86_64-pc-windows-gnu -- -D warnings`. This type-checks Windows-only code (`windows-sys` is the same API on both targets); running it still needs a Windows host or CI. Tests that compare SIDs must canonicalize them first: SDDL prints well-known accounts as aliases (GitHub's Windows runner is the built-in Administrator, `LA`).
- **Windows phases:** push the goal branch with approval and open a draft PR, so GitHub's `windows-latest` job runs the new code before the Windows host does. The Windows host's agent starts in the workspace root and has no Goal Ledger skills, so its prompt must say to ignore the workspace ledger, `cd` into the member repo for every command, follow the phase file by hand (begin marker and close commit included), and not push; the user pushes its commits back.
- **Linux checks from macOS:** `docker run --rm -v <workspace>:/ws -w /ws/<repo> -e CARGO_TARGET_DIR=/tmp/target rust:1-bookworm sh -c 'rustup component add clippy && ...'`. The GUI crate needs WebKitGTK, so only its non-Tauri crates build there.

---

## 4. Open Follow-ups

None. New work starts as a new follow-up ID (`F-13` onward) with its repo, origin, and trigger, in the same table format.
