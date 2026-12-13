[English](README.md) · [Português](README.pt-BR.md)

# Continuity Kit

An agent session survives a stop/`/clear`/crash without losing the next step. The
handoff (schema `handoff-v2.0`) records a git block (branch/commit/staged) + a
`re_derive_cmd` (LC-1 — re-derive the state live, never trust what was left written)
+ a `verify_first_cmd` (LC-4 — before continuing an action the handoff describes,
check whether it was already done, never re-fire blindly). It also includes **doc-rollup**
(project history/evolution that consolidates itself, with built-in degradation above size
thresholds). It does not do multi-session/lanes — for that, see `lane-kit`, which complements
this kit: the two are recommended together, and neither requires the other. Each handoff belongs
to one lane, resolved in lane-kit's order: `CLAUDE_LANE_ID`, then the hook payload, then the Orca
terminal (`orca-<id>`), then `solo`.
A session started with `CLAUDE_LANE_ID=exec-a` is given the `exec-a` handoff, and the Stop guard
checks for, and writes, that lane's handoff. When that lane has no handoff of its own,
`handoff_inject.py` falls back to the newest handoff of any lane (the most recently modified
`HANDOFF-CURRENT-*.json` that parses), injects it, and records `consumed` under that handoff's
lane — so a lane session with no handoff yet is given another lane's.

## Prerequisites + external APIs

| Requirement | Minimum version | Required? |
|---|---|---|
| Python | 3.8 | yes |
| PyYAML | any | yes — `doc_rollup.py` exits 2 without it; `state_mirror.py` becomes a silent no-op without it |

External services: **none — stdlib + PyYAML, touches only the local filesystem + the target project's git.**

## Install as a plugin

```bash
/plugin marketplace add rusharlabs/house-party-protocol
/plugin install continuity-kit@house-party-protocol
```
Claude Code loads the plugin's `hooks/hooks.json` on its own, so the plugin wires three
entries through `${CLAUDE_PLUGIN_ROOT}` (each launched by `hooks/pyrun.sh`, which resolves
the project's Python; WARN-only, `timeout: 30`): `handoff_inject.py` on `SessionStart`
(injects the newest valid handoff, ≤4 KB, and records `consumed`), and `handoff_guard.py`
on `Stop` and on `PreCompact` (makes sure a fresh handoff exists, never blocking for real).
`hooks/session_boot.py` — a generic `SessionStart` that adds git HEAD/branch/tags and the
live sections of your state doc, then delegates to `handoff_inject.py` — is not wired by
the plugin; paste it yourself if you want it. Skills are auto-discovered.

On Codex CLI the same repository is a plugin marketplace of its own, and continuity-kit is one of
its plugins:

```bash
codex plugin marketplace add rusharlabs/house-party-protocol
codex plugin add continuity-kit@house-party-protocol
```
There the plugin registers the two skills, `doc-rollup` and `pre-clear`, and nothing else: its
`.codex-plugin/plugin.json` carries an empty `hooks` object, so the hooks above stay Claude
Code's, and the runtime (scripts and hooks) still comes through the verified copy below
(`--host codex`).

## Install by copy

In the emitted distribution this module lives in `continuity/continuity-kit-1.6.2/` (the
directory carries the version — state it once, in `KIT`). The installer is
`installers/kit-forge-1.5.8/kit_doctor.py` — the single installation engine of the whole
marketplace, see `INSTALL-CONTRACT.md` at the distribution root. Run it from the
distribution root; it plans first and writes only on a second, explicit `--apply`:

```bash
KIT=continuity/continuity-kit-1.6.2
cp -r "$KIT" ../your-repo/continuity-kit      # the copy itself (kit_doctor does not copy on claude-code)
python installers/kit-forge-1.5.8/kit_doctor.py install --kit "$KIT" --host claude-code --target ../your-repo
python installers/kit-forge-1.5.8/kit_doctor.py install --kit "$KIT" --host claude-code --target ../your-repo --apply
# Codex CLI: --host codex — the installer copies the module into .agents/hpp/continuity-kit
#            and each skill into .agents/skills/hpp-continuity-kit-<skill>; no cp -r needed
```

## What the installer detects

The `detect` stage classifies the target (read-only) with exactly these three labels:

```
greenfield    -> no prior config in the target; profile stage would copy rollup.example.yaml -> rollup.yaml; no previous handoff
in-progress   -> .claude/ exists, or settings(.local).json already has hooks/statusLine, or rollup.yaml is
                 already present, or the repo has more than 3 commits: reported, never overwritten (skip-exists)
re-run        -> this kit+target pair is already in the registry (~/.claude-kits/registry.json)
```

## What is safe to run again

The `profile` stage of `kit_doctor.py` **never overwrites** `rollup.yaml` if it already
exists (skip-exists, reported explicitly — not silently). The handoff content itself
(`.claude/handoff/HANDOFF-LEDGER.jsonl`) is append-only by design (each event becomes a
new line; nothing is rewritten). Running `kit_doctor.py install --apply` again is safe:
customisation in `rollup.yaml` survives.

The templates this kit ships were renamed to English — `00-READ-FIRST`,
`00-ISOLATION-AND-RECOVERY`, `wave-prd`, `wave-review` — and so was the directory they are
generated into (`docs/plans/execucao/` became `docs/plans/execution/`). **You do not have to
rename anything.** `session_boot.py` reads the new path first and falls back to the old one,
printing a single deprecation line on stderr and keeping the same exit code. Rename the
directory when it suits you; the old spelling is accepted until 3.0.

## Turn checkpoints — evidence that does not go through the index

| Script | What it writes | When it runs | Exit |
|---|---|---|---|
| `hooks/turn_checkpoint.py` | a commit object named `refs/hpp/checkpoints/<session>/turn/<n>` | every `Stop` / `PreCompact`, from `handoff_guard.py` | 0 ok (a no-op turn included) · 1 no checkpoint taken · 2 usage |

`git diff --numstat` stops being reportable the moment two sessions share one index: git
consults the index stat cache to decide whether to re-read a file, so the same command can
report nothing over a real edit and report deletions over files nobody touched. A checkpoint
sidesteps that entirely — it stages into a **private** `GIT_INDEX_FILE`, writes a tree and a
commit, and names it in its own ref namespace. `git diff <turn n-1> <turn n>` is then that
turn's change as a content-addressed fact. Your index, working tree, stash, HEAD and branches
are never touched, a turn that changed nothing creates no ref, only the last 50 turns per
session are kept, and any failure is silent: the turn ends either way. The handoff records the
ref in `git.checkpoint_ref` / `git.checkpoint_commit`, so the evidence has a name instead of
just a hash of file contents. Inspect with
`python continuity-kit/hooks/turn_checkpoint.py list --session <id>`.

## Manual wiring (human gate — never automatic)

> Editing `.claude/settings.local.json` is a human gate in this doctrine — automated
> sessions have an explicit lock against self-editing settings/hooks files. On the copy
> path there is no `${CLAUDE_PLUGIN_ROOT}`: paste the block below yourself, with the
> folder you copied the kit to — WARN-only + `timeout: 30`. Every command goes through
> `hooks/pyrun.sh`, the shim the plugin uses too: it runs `python3` or `python` as the system
> names it — a stock Mac has only `python3` — and the project's `.venv` Python only when you set
> `HPP_PYRUN_USE_VENV=1`.

```jsonc
// Paste block (HUMAN GATE — the classifier blocks self-editing of settings/hooks).
// ADDITIVE: merge into the "hooks" arrays that already exist in
// settings.json/settings.local.json — NEVER replace the whole file.
//
// Launcher: NEVER a bare "python" or "py" — a stock Mac has only python3. hooks/pyrun.sh
// resolves the interpreter (python3/python; the project .venv only with HPP_PYRUN_USE_VENV=1). Paths assume the kit was
// copied to continuity-kit/ at the project root.
{
  "hooks": {
    "SessionStart": [
      {
        "hooks": [
          { "type": "command", "command": "bash \"continuity-kit/hooks/pyrun.sh\" \"continuity-kit/hooks/handoff_inject.py\"", "timeout": 30 }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          { "type": "command", "command": "bash \"continuity-kit/hooks/pyrun.sh\" \"continuity-kit/hooks/handoff_guard.py\"", "timeout": 30 }
        ]
      }
    ],
    "PreCompact": [
      {
        "hooks": [
          { "type": "command", "command": "bash \"continuity-kit/hooks/pyrun.sh\" \"continuity-kit/hooks/handoff_guard.py\"", "timeout": 30 }
        ]
      }
    ]
  }
}
```

Post-wiring checklist (run the real round-trip, do not presume — LC-1):
```bash
python continuity-kit/hooks/_handoff_io.py --self-test
python continuity-kit/hooks/_handoff_io.py write --demo --lane solo
echo '{"hook_event_name":"SessionStart","session_id":"proof"}' | python continuity-kit/hooks/handoff_inject.py
tail -1 .claude/handoff/HANDOFF-LEDGER.jsonl   # confirm "event": "consumed"
```

## Proof / acceptance (real output, executed)

```bash
python hooks/_handoff_io.py --self-test
```
```
self-test OK — valid write+ledger, rejects without verify_first_cmd, rejects without re_derive_cmd, rejects secret, rejects degraded-auto without porcelain, render with LC-4, staleness, consume, degraded-auto
```
<!-- executado: 2026-09-21 · exit=0 -->

Extended proof (real round-trip through the hook interface — stdin JSON → stdout JSON, C1-C4:
round-trip, staleness, degraded-auto <8s, anti-replay LC-4):
```bash
bash evals/handoff-roundtrip-C1-C4.sh
```

## Undo

```
- Plugin:  /plugin uninstall continuity-kit@house-party-protocol
- Copy:    remove the continuity-kit/ folder from the project + revert the block pasted into
           settings.local.json by hand (removal is a human gate too)
- Handoff ledger: .claude/handoff/HANDOFF-LEDGER.jsonl is append-only — remove the whole
           file to reset the history (it does not affect the current handoff,
           .claude/handoff/HANDOFF-CURRENT-<lane_id>.json, which /pre-clear writes — or
           handoff_guard.py, as degraded-auto, on a second Stop without a fresh one)
- Legacy:  .claude/RESUME-NEXT.md is not written by this kit; handoff_inject.py only points
           at it when no JSON handoff exists yet
```

---

*For multi-session/lanes see `LANE-KIT.md` inside the `lane-kit` module — this kit is the single-lane foundation.*
