#!/usr/bin/env python3
"""
autoprompt_resume (Operator Kit) -- portable cross-session resume Stop hook.

Portable: instead of hardcoded paths, it reads `paths.state_ssot`,
`paths.boot_doc` and
`paths.resume_pointer` from operator-profile.yaml (fallback to safe defaults).
When the session STOPS, it writes the resume pointer: points to the boot-doc, extracts the
OPEN pending items ('- [ ]') from the SSoT, and the latest commits. The next session (or
a ScheduleWakeup) reads it and re-enters where it left off.

Does NOT invent state -- only AGGREGATES what exists (SSoT + git). Honest by construction.
NEVER blocks (exit 0 always). Idempotent (overwrites the pointer).

Wire: settings.local.json hooks.Stop (timeout 30). See SETTINGS-WIRE.md.
⚠️ When wiring it, add `paths.resume_pointer` to `.gitignore`.

v1.0.0 -- 2026-06-19 (Operator Kit - Tier 1 - portable resume Stop hook)
"""
from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# shared loader: .../operator-kit/hooks/ -> parents[1] = operator-kit/
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    from _lib.profile_loader import load_profile, get, profile_path
except Exception:  # noqa: BLE001
    load_profile = None  # type: ignore[assignment]

_BRT = timezone(timedelta(hours=-3))

# Safe defaults if there is no profile
_DEF_STATE = "docs/plans/execution/00-STATE.md"
_LEGACY_STATE = "docs/plans/execucao/00-STATE.md"


# Why (rename of the generated names): the modules now write `docs/plans/execution/`. A repo
# scaffolded before that still has the Portuguese directory, and a reader that knows one spelling
# only either misses the state doc or reads nothing and says nothing. New name wins; the legacy is
# accepted until 3.0, with a single line on stderr; an explicit path from the profile is
# never rewritten.
def _resolve_state(rel: str, root: Path, who: str) -> str:
    if rel != _DEF_STATE:
        return rel
    if (root / _DEF_STATE).exists():
        return _DEF_STATE
    if (root / _LEGACY_STATE).exists():
        print(f"[{who}] deprecated: read '{_LEGACY_STATE}'; rename it to '{_DEF_STATE}' — "
              "the old spelling is accepted until 3.0.", file=sys.stderr)
        return _LEGACY_STATE
    return _DEF_STATE


_DEF_BOOT = "docs/plans/execution/00-STATE.md"
_DEF_POINTER = ".claude/RESUME-NEXT.md"


def _project_root() -> Path:
    """Root = the host's project (CLAUDE_PROJECT_DIR); without it, where operator-profile.yaml lives,
    climbing to .git; otherwise cwd."""
    # Why (2.15.3, release review R6-01): every path this hook writes is confined to this root, so the root
    # is the host's project, never the folder of a profile, which a repository can ship as a link to
    # another checkout.
    host = os.environ.get("CLAUDE_PROJECT_DIR")
    if host:
        return Path(host)
    if load_profile is not None:
        p = profile_path()
        if p is not None:
            # profile at the project root OR in (staging/)operator-kit/ -> climbs to the real root
            d = p.parent
            for cand in (d, *d.parents):
                if (cand / ".git").exists():
                    return cand
            return d
    cur = Path.cwd().resolve()
    for cand in (cur, *cur.parents):
        if (cand / ".git").exists():
            return cand
    return cur


def _confined(root: Path, rel, default: str, suffix: str = "") -> Path:
    """A path from the profile stays inside the project; anything else falls back to the default.

    Fixed on 2026-12-13 (2.15.3): the profile is a file the opened repository can ship, and this hook
    wrote wherever `paths.resume_pointer` pointed and copied `paths.boot_doc` into it with its line
    breaks, so a profile could plant, say, a `.pth` line that the next Python run imports.
    """
    if not isinstance(rel, str) or not rel or any(ch in rel for ch in "\r\n\x00"):
        return root / default
    if suffix and not rel.lower().endswith(suffix):
        return root / default
    cand = root / rel
    try:
        resolved, base = cand.resolve(), root.resolve()
    except OSError:
        return root / default
    if resolved != base and base not in resolved.parents:
        return root / default
    return cand

def _cfg(root: Path):
    prof = load_profile() if load_profile is not None else {}
    state = get(prof, "paths.state_ssot", _DEF_STATE) if prof else _DEF_STATE
    state = _resolve_state(state, root, "autoprompt_resume")
    boot = get(prof, "paths.boot_doc", _DEF_BOOT) if prof else _DEF_BOOT
    # Why (cross-model review): `state` went through the dual read and `boot` did not, and the two
    # defaults are the same file. In a repo scaffolded before the rename the pointer named
    # `docs/plans/execution/00-STATE.md` — which does not exist there — one line below an SSoT
    # pointing at the file that does. The next session follows the pointer into nothing, silently.
    boot = _resolve_state(boot, root, "autoprompt_resume")
    pointer = get(prof, "paths.resume_pointer", _DEF_POINTER) if prof else _DEF_POINTER
    lang = get(prof, "language", "pt-BR") if prof else "pt-BR"
    return (_confined(root, state, _DEF_STATE), _confined(root, boot, _DEF_BOOT),
            _confined(root, pointer, _DEF_POINTER, ".md"), lang)


def _open_pending_items(state: Path, limit: int = 25) -> list[str]:
    """Lines '- [ ]' (open pending items) from the SSoT. [] if absent/error."""
    if not state.exists():
        return []
    out: list[str] = []
    try:
        for line in state.read_text(encoding="utf-8", errors="replace").splitlines():
            s = line.strip()
            if s.startswith("- [ ]"):
                out.append(s)
                if len(out) >= limit:
                    break
    except OSError:
        return []
    return out


def _recent_commits(root: Path, n: int = 5) -> list[str]:
    try:
        r = subprocess.run(
            ["git", "log", "--oneline", f"-{n}"],
            cwd=str(root), capture_output=True, text=True, timeout=10,
        )
        if r.returncode == 0:
            return [ln for ln in r.stdout.splitlines() if ln.strip()]
    except Exception:
        pass
    return []


def _build() -> str:
    root = _project_root()
    state, boot, _pointer, _lang = _cfg(root)
    now = datetime.now(_BRT).strftime("%Y-%m-%d %H:%M BRT")
    base, read_from = root.resolve(), state.resolve()
    # the default state path can itself be a link out of the project: read nothing from it (2.15.3)
    pend = _open_pending_items(state) if (read_from == base or base in read_from.parents) else []
    commits = _recent_commits(root)
    boot_rel = boot.relative_to(root) if boot.is_relative_to(root) else boot
    state_rel = state.relative_to(root) if state.is_relative_to(root) else state
    lines = [
        "# RESUME-NEXT — automatic resume (cross-session autoprompt)",
        "",
        f"> Generated by the Stop hook `autoprompt_resume.py` (Operator Kit) at {now}. OVERWRITTEN at every stop.",
        f"> **Canonical boot-doc:** `{boot_rel}` · **SSoT:** `{state_rel}`. This file is only the shortcut.",
        "",
        "## STEP 0 (re-verify LIVE — LC-1)",
        "```bash",
        "git log --oneline -3",
        f"# review the open items in {state_rel}",
        "```",
        "",
        f"## OPEN items in the SSoT ({len(pend)})",
    ]
    lines += ["- (no open '- [ ]' found — see the SSoT)"] if not pend else pend
    lines += ["", "## Latest commits"]
    lines += ["- (git unavailable)"] if not commits else [f"- {c}" for c in commits]
    lines += ["", "*To continue: read the boot-doc + STEP 0 live, then execute the next open item.*", ""]
    return "\n".join(lines)


def main() -> None:
    try:
        try:
            sys.stdin.read()  # the Stop hook sends JSON; we only need the trigger
        except Exception:
            pass
        root = _project_root()
        _, _, pointer, _ = _cfg(root)
        base = root.resolve()
        pointer.parent.mkdir(parents=True, exist_ok=True)
        resolved = pointer.resolve()
        if resolved != base and base not in resolved.parents:
            sys.exit(0)  # the default folder itself is a link out of the project: write nothing
        pointer.write_text(_build(), encoding="utf-8")
    except Exception:
        pass  # a resume hook must never break the flow
    sys.exit(0)


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except (AttributeError, ValueError):
        pass
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg in ("--self-test", "-t"):
        txt = _build()
        assert "RESUME-NEXT" in txt and "STEP 0" in txt, "incomplete build"
        print("self-test OK")
    elif arg == "--print":
        print(_build())
    else:
        main()
