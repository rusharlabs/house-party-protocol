---
description: "Arms the /loop-gate: an autonomous loop that only accepts <promise> if the done_gate really passes"
argument-hint: "--goal G-X | --charter \"prompt\" --criteria \"cmd1\" [\"cmd2\" ...] [--max-iterations N] [--criterion-timeout S]"
allowed-tools: ["Bash(bash ${CLAUDE_PLUGIN_ROOT}/hooks/pyrun.sh --strict ${CLAUDE_PLUGIN_ROOT}/hooks/loop_gate.py start:*)"]
hide-from-slash-command-tool: "true"
---

# /loop-gate — the loop gate that does not accept a promise without proof

Arms the unified autonomous loop (engine + lock in the same process — see `hooks/loop_gate.py`).
Unlike a loop that trusts the text, the `<promise>` only releases the stop if `done_gate.py`
really passes, RE-EXECUTED inside the hook process — after your turn, out of your reach.
You cannot forge the exit code of a harness subprocess.

```!
bash "${CLAUDE_PLUGIN_ROOT}/hooks/pyrun.sh" --strict "${CLAUDE_PLUGIN_ROOT}/hooks/loop_gate.py" start --session "${CLAUDE_SESSION_ID}" $ARGUMENTS
```

Work on the task. When you try to stop (Stop), `loop_gate.py` will:
1. Look for `<promise>TEXT</promise>` in your last message.
2. If NOT found → re-feed the charter (you continue, without asking "may I proceed?").
3. If found → really run the criteria (`done_gate.gate`). It only PASSES if ALL exit 0.
4. If passed → release the stop, record `gate-passed` in the ledger, remove the state.
5. If failed → re-feed with the real failures and the instruction "do NOT emit `<promise>` until it REALLY passes".

CRITICAL RULE: only emit `<promise>DONE</promise>` when the statement is literally and
verifiably true. Emitting a false promise to escape the loop does not work —
the gate runs the criterion again; it does not believe the text. If the iteration ceiling (`--max-iterations`)
is reached before finishing, the loop releases on its own and records `paused-budget` in the ledger
(LC-5) — that is not an "I did not finish", it is a legitimate budget stop.

Each criterion may run for `--criterion-timeout` seconds (default 20). The Stop hook's own `timeout`
(120 s in `hooks/hooks.json`) must cover the sum of them — raise both for long criteria. For an
end-to-end or visual item the criterion is `python -m hpp evidence run ...` (requires the HPP core):
it re-executes the spec. `hpp evidence verify` alone is never the latch — it only re-hashes a record
that was written before, and a record is self-hashed, signed only when run with `--sign-key`.

Use `/cancel-loop-gate` to cancel manually. While a loop is armed in this project, `/loop-gate`
refuses to arm another (cancel it first), so nothing running inside the loop can swap the criteria
the Stop hook executes.
