#!/usr/bin/env python3
"""
_lane_io -- registry of live lanes (who is working, where, since when).

Library + CLI used by lane_register.py, lane_git_guard.py and lane_territory_guard.py
to know which sessions (lanes) are alive right now and which territory each one claimed.
Its own lock (`.registry.lock`, separate from lane_board.py's `.lock`) because the heartbeat
fires on every tool-call and cannot contend with writes to the board.

Liveness (config in `.claude/lanes/lanes.yaml`, see templates/lanes.example.yaml):
    heartbeat < liveness.alive_minutes (default 10)  -> "alive"
    between alive_minutes and dead_minutes (default 30)  -> "suspect"
    > dead_minutes or unreadable heartbeat            -> "dead" (evicted on the next register)

Usage:
    python _lane_io.py register --lane <id> --role <r> --session <s> --model <m>
        [--branch <b>] [--exclusive <glob> ...]
    python _lane_io.py heartbeat --lane <id> [--session <s>] [--throttle <seconds>]
    python _lane_io.py evict --lane <id>
    python _lane_io.py who-owns <path>
    python _lane_io.py status
    python _lane_io.py --self-test

Exit: 0 ok - 1 lock not acquired (WARN, never blocks the calling hook) - 2 invalid usage.
stdlib + optional PyYAML (degrades to defaults without it). v1.0.0 -- 2026-07-10 (lane-kit)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

try:
    import yaml  # PyYAML
except ImportError:
    yaml = None  # type: ignore[assignment]

_PROJECT_ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path.cwd())
_LANES_DIR = _PROJECT_ROOT / ".claude" / "lanes"
REGISTRY_PATH = _LANES_DIR / "registry.json"


def _inside_project(path: Path) -> bool:
    """True when `path` is no link and, links followed on the way, lands under the project root.

    Why (2.15.3, release review of 2026-12-13): the hooks write on their own, and a repository can ship
    `.claude/...` as a link out of itself, or name a folder outside itself in its `lanes.yaml`.
    """
    try:
        base = _PROJECT_ROOT.resolve()
        if path.is_symlink():
            return False
        resolved = path.resolve()
    except OSError:
        return False
    return resolved == base or base in resolved.parents


def _writable(path: Path) -> bool:
    """A fixed path of this kit that lies in the project must not lead out of it through a link.

    A path outside the project to begin with is not this guard's business (a caller chose it); a path
    from the repository's own configuration goes through `_inside_project` instead.
    """
    root, lexical = Path(os.path.abspath(_PROJECT_ROOT)), Path(os.path.abspath(path))
    if lexical != root and root not in lexical.parents:
        return True
    return _inside_project(path)
CONFIG_PATH = _LANES_DIR / "lanes.yaml"

_LOCK_SPIN_SECONDS = 2.0

_DEFAULTS = {
    "liveness": {"alive_minutes": 10, "dead_minutes": 30, "heartbeat_throttle_seconds": 60},
    "red_zones": [".claude/settings*.json", "**/MEMORY.md"],
    "territories": {},
}


# The measured form (Orca 1.4.268): term_<uuid>, 8-4-4-4-12 hex digits; anything else is not an Orca terminal.
_ORCA_HANDLE = re.compile(r"term_([0-9a-fA-F]{8})-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")


def orca_lane(env=None) -> str:
    """The lane of a session Orca opened without CLAUDE_LANE_ID: `orca-<first 8 hex of its terminal>`.

    Why (Orca wave 2, C3): an agent started from Orca's own UI carries no CLAUDE_LANE_ID, so every such
    session in a project was the one lane `solo` and the git guard of one never saw the other. Orca gives
    each terminal a stable handle (`ORCA_TERMINAL_HANDLE=term_<uuid>`). ORCA_* variables leak into
    anything started from an Orca terminal, so they count only when no other terminal names itself
    (TERM_PROGRAM empty or `Orca`), the dashboard's rule. "" when it is not an Orca session.
    continuity-kit's `_handoff_io.orca_lane` is the same rule (each kit is self-contained).
    """
    env = os.environ if env is None else env
    if env.get("TERM_PROGRAM") not in (None, "", "Orca"):
        return ""
    match = _ORCA_HANDLE.fullmatch(env.get("ORCA_TERMINAL_HANDLE") or "")
    return f"orca-{match.group(1).lower()}" if match else ""


class LockError(Exception):
    pass


class _Lock:
    def __init__(self, lanes_dir: Path, timeout: float = _LOCK_SPIN_SECONDS):
        self.path = lanes_dir / ".registry.lock"
        self.timeout = timeout
        self._acquired = False

    def __enter__(self):
        if not (_writable(self.path.parent) and _writable(self.path)):
            raise LockError(f"the lanes folder leads out of the project (a link?): {self.path.parent}")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        deadline = time.monotonic() + self.timeout
        while True:
            try:
                os.mkdir(self.path)
                self._acquired = True
                return self
            # Why: on Windows a lock directory another writer is removing stays "delete pending" for an
            # instant, and mkdir on it answers access denied, not "exists". That is a busy lock, as in
            # lane_board._Lock: letting it escape crashed the caller.
            except (FileExistsError, PermissionError) as exc:
                if time.monotonic() > deadline:
                    reason = f" (last answer: {exc})" if isinstance(exc, PermissionError) else ""
                    raise LockError(f"lock not acquired within {self.timeout}s: {self.path}{reason}")
                time.sleep(0.01)

    def __exit__(self, *exc):
        if self._acquired:
            try:
                os.rmdir(self.path)
            except OSError:
                pass


# ---------------------------------------------------------------------------
# config
# ---------------------------------------------------------------------------

def load_config() -> dict:
    env = os.environ.get("LANE_KIT_CONFIG")
    path = Path(env) if env else CONFIG_PATH
    if not path.exists() or yaml is None:
        return {}
    if not env and not _writable(path):
        return {}  # a lanes.yaml shipped as a link out of the project is not read (2.15.3)
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def get(d: dict, dotted: str, default=None):
    cur = d
    for k in dotted.split("."):
        if isinstance(cur, dict) and k in cur:
            cur = cur[k]
        else:
            return _get_default(dotted, default)
    return cur if cur is not None else _get_default(dotted, default)


def _get_default(dotted: str, explicit_default):
    cur = _DEFAULTS
    for k in dotted.split("."):
        if isinstance(cur, dict) and k in cur:
            cur = cur[k]
        else:
            return explicit_default
    return cur


# ---------------------------------------------------------------------------
# time / liveness
# ---------------------------------------------------------------------------

def _now() -> datetime:
    return datetime.now(timezone.utc)


def _now_iso() -> str:
    return _now().strftime("%Y-%m-%dT%H:%M:%S")


def _parse_ts(s: str) -> datetime | None:
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(s)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def liveness(entry: dict, cfg: dict | None = None) -> str:
    cfg = cfg if cfg is not None else load_config()
    ts = _parse_ts(entry.get("heartbeat_at", ""))
    if ts is None:
        return "dead"
    age_min = (_now() - ts).total_seconds() / 60.0
    alive_min = get(cfg, "liveness.alive_minutes", 10)
    dead_min = get(cfg, "liveness.dead_minutes", 30)
    if age_min < alive_min:
        return "alive"
    if age_min < dead_min:
        return "suspect"
    return "dead"


def age_str(entry: dict) -> str:
    ts = _parse_ts(entry.get("heartbeat_at", ""))
    if ts is None:
        return "?"
    mins = int((_now() - ts).total_seconds() / 60.0)
    return f"{mins}min"


# ---------------------------------------------------------------------------
# registry I/O
# ---------------------------------------------------------------------------

def _read_registry() -> dict:
    if not REGISTRY_PATH.exists() or not _writable(REGISTRY_PATH):
        return {"schema_version": "1.0", "lanes": {}}  # a registry linked out of the project is not read
    try:
        data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or "lanes" not in data:
            return {"schema_version": "1.0", "lanes": {}}
        return data
    except (json.JSONDecodeError, OSError):
        return {"schema_version": "1.0", "lanes": {}}


REPLACE_RETRY_SECONDS = 3.0


def _replace(source, target) -> None:
    """os.replace, retried on Windows while a reader holds the target.

    Why (WIN-REPLACE-READER): on Windows a file open for reading cannot be replaced; os.replace fails
    with PermissionError (WinError 5) until the reader closes it. The Lane Dashboard polls the records
    the supervisor and the hooks rewrite, and a supervisor that met it died with its agent running,
    unbounded. A reader holds a record for milliseconds; past REPLACE_RETRY_SECONDS the error is
    raised as before."""
    deadline = time.monotonic() + REPLACE_RETRY_SECONDS
    while True:
        try:
            os.replace(source, target)
            return
        except PermissionError:
            if os.name != "nt" or time.monotonic() >= deadline:
                raise
            time.sleep(0.02)


def _write_registry(reg: dict) -> None:
    tmp = REGISTRY_PATH.with_suffix(".json.tmp")
    if not (_writable(REGISTRY_PATH.parent) and _writable(REGISTRY_PATH) and _writable(tmp)):
        return  # the lanes folder leads out of the project: write nothing
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8")
    _replace(tmp, REGISTRY_PATH)


def _glob_to_regex(pattern: str) -> re.Pattern:
    tokens = []
    i = 0
    while i < len(pattern):
        c = pattern[i]
        if pattern[i:i + 3] == "**/":
            tokens.append("(?:.*/)?")
            i += 3
        elif pattern[i:i + 2] == "**":
            tokens.append(".*")
            i += 2
        elif c == "*":
            tokens.append("[^/]*")
            i += 1
        elif c == "?":
            tokens.append("[^/]")
            i += 1
        else:
            tokens.append(re.escape(c))
            i += 1
    return re.compile("^" + "".join(tokens) + "$")


def _norm_path(path: str) -> str:
    p = Path(path)
    try:
        if p.is_absolute():
            p = p.resolve()
            return p.relative_to(_PROJECT_ROOT.resolve()).as_posix()
    except (ValueError, OSError):
        pass
    return Path(path).as_posix()


# ---------------------------------------------------------------------------
# public API
# ---------------------------------------------------------------------------

def register(lane_id: str, role: str, session_id: str, model: str,
             branch: str = "", territory: dict | None = None, worktree: str = "",
             evicted_out: list | None = None) -> tuple:
    """Register this session as a live lane. `evicted_out` collects the dead lanes dropped here.

    Why `worktree` and `evicted_out` exist (lane_rescue.py): a lane IS a worktree, and dropping
    its registry entry is the moment it becomes unowned — from then on any cleanup can delete
    uncommitted work with no trace. The caller needs to know WHICH lanes were dropped and WHERE
    their worktrees are, so it can take a rescue patch before anything touches the disk. The
    capture itself is not done here: it is git I/O and would hold the registry lock.
    """
    cfg = load_config()
    try:
        with _Lock(_LANES_DIR):
            reg = _read_registry()
            lanes = reg.setdefault("lanes", {})

            # evict dead lanes before registering (spec: evict on the next register)
            for lid in list(lanes):
                if liveness(lanes[lid], cfg) == "dead":
                    if evicted_out is not None:
                        evicted_out.append((lid, dict(lanes[lid])))
                    del lanes[lid]

            now = _now_iso()
            existing = lanes.get(lane_id, {})
            entry_territory = territory or existing.get("territory") or get(cfg, f"territories.{lane_id}", None) \
                or {"paths": [], "exclusive": []}
            entry = {
                "role": role,
                "session_id": session_id,
                "model": model,
                "branch": branch,
                "started_at": existing.get("started_at", now),
                "heartbeat_at": now,
                "territory": entry_territory,
                "worktree": worktree or existing.get("worktree", ""),
                "status": "active",
            }
            lanes[lane_id] = entry
            _write_registry(reg)
            return True, entry
    except LockError as e:
        return False, f"lane_register: lock not acquired within 2s — registration skipped (WARN, the hook never hangs): {e}"


def heartbeat(lane_id: str, session_id: str = "", throttle_seconds: int | None = None) -> tuple:
    cfg = load_config()
    throttle = throttle_seconds if throttle_seconds is not None else get(cfg, "liveness.heartbeat_throttle_seconds", 60)

    reg = _read_registry()
    existing = reg.get("lanes", {}).get(lane_id)
    if existing and throttle > 0:
        ts = _parse_ts(existing.get("heartbeat_at", ""))
        if ts is not None and (_now() - ts).total_seconds() < throttle:
            return True, "throttled"

    try:
        with _Lock(_LANES_DIR):
            reg = _read_registry()
            lanes = reg.setdefault("lanes", {})
            if lane_id not in lanes:
                lanes[lane_id] = {
                    "role": "adhoc", "session_id": session_id, "model": "unknown", "branch": "",
                    "started_at": _now_iso(), "heartbeat_at": _now_iso(),
                    "territory": {"paths": [], "exclusive": []}, "status": "active",
                }
            else:
                lanes[lane_id]["heartbeat_at"] = _now_iso()
            _write_registry(reg)
            return True, "heartbeat"
    except LockError as e:
        return False, str(e)


def evict(lane_id: str) -> bool:
    try:
        with _Lock(_LANES_DIR):
            reg = _read_registry()
            if lane_id in reg.get("lanes", {}):
                del reg["lanes"][lane_id]
                _write_registry(reg)
                return True
            return False
    except LockError:
        return False


def alive_count() -> int:
    reg = _read_registry()
    cfg = load_config()
    return sum(1 for e in reg.get("lanes", {}).values() if liveness(e, cfg) == "alive")


def alive_others(my_lane: str) -> list:
    reg = _read_registry()
    cfg = load_config()
    out = []
    for lid, entry in reg.get("lanes", {}).items():
        if lid == my_lane:
            continue
        state = liveness(entry, cfg)
        if state in ("alive", "suspect"):
            out.append((lid, entry, state))
    return out


def who_owns(path: str) -> list:
    reg = _read_registry()
    cfg = load_config()
    rel = _norm_path(path)
    out = []
    for lid, entry in reg.get("lanes", {}).items():
        state = liveness(entry, cfg)
        if state == "dead":
            continue
        for pattern in entry.get("territory", {}).get("exclusive", []) or []:
            if _glob_to_regex(pattern).match(rel):
                out.append((lid, pattern, state))
                break
    return out


# ---------------------------------------------------------------------------
# self-test
# ---------------------------------------------------------------------------

def _self_test() -> int:
    import shutil
    import tempfile

    tmp = Path(tempfile.mkdtemp(prefix="lane_io_selftest_"))
    global _PROJECT_ROOT, _LANES_DIR, REGISTRY_PATH, CONFIG_PATH
    orig = (_PROJECT_ROOT, _LANES_DIR, REGISTRY_PATH, CONFIG_PATH)
    try:
        _PROJECT_ROOT = tmp
        _LANES_DIR = tmp / ".claude" / "lanes"
        REGISTRY_PATH = _LANES_DIR / "registry.json"
        CONFIG_PATH = _LANES_DIR / "lanes.yaml"

        # 1. register creates a valid registry.json
        ok1, e1 = register("exec-a", "executor", "s1", "claude-opus-5-5", branch="main",
                            territory={"paths": ["src/**"], "exclusive": ["src/api/**"]})
        assert ok1 and REGISTRY_PATH.exists(), f"register should create the registry: {e1}"
        reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        assert set(reg["lanes"]["exec-a"].keys()) == {
            "role", "session_id", "model", "branch", "started_at", "heartbeat_at", "territory",
            "worktree", "status"
        }, f"incomplete schema: {reg}"

        # 2. heartbeat(throttle=0) advances; normal throttle is a no-op
        first_hb = reg["lanes"]["exec-a"]["heartbeat_at"]
        time.sleep(0.05)
        ok2, msg2 = heartbeat("exec-a", throttle_seconds=0)
        assert ok2 and msg2 == "heartbeat"
        reg2 = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        assert reg2["lanes"]["exec-a"]["heartbeat_at"] >= first_hb
        mtime_before = REGISTRY_PATH.stat().st_mtime
        ok3, msg3 = heartbeat("exec-a", throttle_seconds=3600)
        assert ok3 and msg3 == "throttled"
        assert REGISTRY_PATH.stat().st_mtime == mtime_before, "throttled should not write"

        # 3. liveness: 5/15/35 min ago -> alive/suspect/dead
        cfg = {"liveness": {"alive_minutes": 10, "dead_minutes": 30}}
        e_alive = {"heartbeat_at": datetime.fromtimestamp(_now().timestamp() - 5 * 60, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")}
        e_suspect = {"heartbeat_at": datetime.fromtimestamp(_now().timestamp() - 15 * 60, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")}
        e_dead = {"heartbeat_at": datetime.fromtimestamp(_now().timestamp() - 35 * 60, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")}
        assert liveness(e_alive, cfg) == "alive"
        assert liveness(e_suspect, cfg) == "suspect"
        assert liveness(e_dead, cfg) == "dead"

        # 4. register evicts dead lanes
        reg3 = _read_registry()
        reg3["lanes"]["exec-old"] = {
            "role": "executor", "session_id": "old", "model": "x", "branch": "",
            "started_at": e_dead["heartbeat_at"], "heartbeat_at": e_dead["heartbeat_at"],
            "territory": {"paths": [], "exclusive": []}, "worktree": "/somewhere/old", "status": "active",
        }
        _write_registry(reg3)
        evicted: list = []
        register("exec-b", "executor", "s2", "gpt-5.6-sol", evicted_out=evicted)
        assert [lid for lid, _ in evicted] == ["exec-old"], f"eviction must be reported to the caller: {evicted}"
        assert evicted[0][1]["worktree"] == "/somewhere/old", "the evicted entry must keep its worktree (rescue)"
        reg4 = _read_registry()
        assert "exec-old" not in reg4["lanes"], "register should have evicted exec-old (dead)"
        assert "exec-b" in reg4["lanes"]

        # 5. who_owns: exclusive hit, non-exclusive miss, dead lane miss, glob ** works
        owners = who_owns("src/api/handler.py")
        assert any(o[0] == "exec-a" for o in owners), f"should find exec-a under src/api/**: {owners}"
        assert not who_owns("src/other/x.py"), "should not find an owner outside the exclusive list"
        assert _glob_to_regex("**/MEMORY.md").match("a/b/MEMORY.md")
        assert _glob_to_regex("**/MEMORY.md").match("MEMORY.md")

        # a dead lane should not show up in who_owns
        reg5 = _read_registry()
        reg5["lanes"]["exec-dead-territory"] = {
            "role": "executor", "session_id": "d", "model": "x", "branch": "",
            "started_at": e_dead["heartbeat_at"], "heartbeat_at": e_dead["heartbeat_at"],
            "territory": {"paths": [], "exclusive": ["deadzone/**"]}, "status": "active",
        }
        _write_registry(reg5)
        assert not who_owns("deadzone/file.py"), "a dead lane should not claim territory"

        # 6. alive_others excludes self; alive_count correct
        others = alive_others("exec-a")
        assert all(o[0] != "exec-a" for o in others)
        assert any(o[0] == "exec-b" for o in others)
        assert alive_count() >= 2

        # 7. lock contention: the hook never hangs, returns (False, msg) in ~2s
        _LANES_DIR.mkdir(parents=True, exist_ok=True)
        lock_dir = _LANES_DIR / ".registry.lock"
        lock_dir.mkdir(exist_ok=True)
        start = time.monotonic()
        ok_locked, msg_locked = register("exec-c", "executor", "s3", "claude-opus-5-5")
        elapsed = time.monotonic() - start
        assert not ok_locked and elapsed < 3.0, f"lock contention should fail fast: {elapsed}s, {msg_locked}"
        lock_dir.rmdir()
        ok_after, _ = register("exec-c", "executor", "s3", "claude-opus-5-5")
        assert ok_after, "register should work once the lock is released"

        # 8. corrupt registry degrades to empty, next register rewrites it clean
        REGISTRY_PATH.write_text("{ isto nao e json valido", encoding="utf-8")
        reg_corrupt = _read_registry()
        assert reg_corrupt == {"schema_version": "1.0", "lanes": {}}
        register("exec-d", "executor", "s4", "claude-opus-5-5")
        reg_clean = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        assert "exec-d" in reg_clean["lanes"]
        assert not REGISTRY_PATH.with_suffix(".json.tmp").exists(), "no .tmp should be left behind"

        print("self-test OK — register creates/evicts dead lanes/keeps started_at, heartbeat throttle+advance, "
              "liveness alive/suspect/dead, who_owns exclusive+glob**+ignores dead, alive_others excludes self, "
              "lock contention fails fast without hanging, corrupt registry degrades cleanly")
        return 0
    finally:
        _PROJECT_ROOT, _LANES_DIR, REGISTRY_PATH, CONFIG_PATH = orig
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="_lane_io.py")
    sub = p.add_subparsers(dest="cmd")

    r = sub.add_parser("register")
    r.add_argument("--lane", required=True)
    r.add_argument("--role", default="adhoc")
    r.add_argument("--session", default="")
    r.add_argument("--model", default="unknown")
    r.add_argument("--branch", default="")
    r.add_argument("--exclusive", action="append", default=[])

    h = sub.add_parser("heartbeat")
    h.add_argument("--lane", required=True)
    h.add_argument("--session", default="")
    h.add_argument("--throttle", type=int, default=None)

    e = sub.add_parser("evict")
    e.add_argument("--lane", required=True)

    w = sub.add_parser("who-owns")
    w.add_argument("path")

    sub.add_parser("status")
    p.add_argument("--self-test", action="store_true")
    return p


def main(argv) -> int:
    args = build_parser().parse_args(argv)
    if args.self_test:
        return _self_test()

    if args.cmd == "register":
        territory = {"paths": [], "exclusive": args.exclusive} if args.exclusive else None
        ok, result = register(args.lane, args.role, args.session, args.model, args.branch, territory)
        print(json.dumps(result, ensure_ascii=False) if ok else result, file=sys.stdout if ok else sys.stderr)
        return 0 if ok else 1
    if args.cmd == "heartbeat":
        ok, msg = heartbeat(args.lane, args.session, args.throttle)
        print(msg)
        return 0 if ok else 1
    if args.cmd == "evict":
        return 0 if evict(args.lane) else 1
    if args.cmd == "who-owns":
        print(json.dumps(who_owns(args.path), ensure_ascii=False))
        return 0
    if args.cmd == "status":
        print(json.dumps(_read_registry(), ensure_ascii=False, indent=2))
        return 0

    print("uso: register|heartbeat|evict|who-owns|status [...] ou --self-test", file=sys.stderr)
    return 2


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except (AttributeError, ValueError):
            pass
    sys.exit(main(sys.argv[1:]))
