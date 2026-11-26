"""The project journey uses real committed inputs and never silently writes a cache."""
from __future__ import annotations

import json
import hashlib
import os
import subprocess

import pytest

from hpp.atlas import render_atlas
from hpp.cli import main
from hpp.journey import project_journey, read_document


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True).stdout.decode().strip()


@pytest.fixture
def project(tmp_path):
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.name", "Example")
    git(tmp_path, "config", "user.email", "example@example.invalid")
    # Why: the no-writes test snapshots the whole tree, `.git` included; a background
    # maintenance started by the commit below would write there on its own clock.
    git(tmp_path, "config", "maintenance.auto", "false")
    git(tmp_path, "config", "gc.auto", "0")
    (tmp_path / "app.py").write_text("def total():\n    return 1\n", encoding="utf-8")
    (tmp_path / ".gitignore").write_text(".hpp/\n", encoding="utf-8")
    git(tmp_path, "add", "app.py", ".gitignore")
    message = tmp_path / "commit.txt"
    message.write_text("Initial fixture\n", encoding="utf-8")
    git(tmp_path, "commit", "-q", "-F", str(message))
    message.unlink()
    return tmp_path


def test_cli_inventory_and_graph_default_no_writes(project, capsys):
    before = set(project.rglob("*"))
    assert main(["inventory", "--target", str(project)]) == 0
    inventory = json.loads(capsys.readouterr().out)
    assert inventory["schema"] == "hpp.inventory/v1"
    assert inventory["commit"] == git(project, "rev-parse", "HEAD")
    assert main(["codegraph", "build", "--target", str(project)]) == 0
    graph = json.loads(capsys.readouterr().out)
    assert graph["instrument"]["status"] == "measured"
    assert set(project.rglob("*")) == before
    assert not (project / ".hpp").exists()


def _background_jobs_of_a_commit(root, tmp_path):
    """The git commands a `git commit` in `root` starts as children, read from its trace2 log.

    Why (2026-11-22): on macOS with Python 3.13 the CI saw `.git/objects/maintenance.lock` appear
    between the two snapshots of the no-writes test. Since 2.29, `git commit` starts
    `git maintenance run --auto --detach` (older versions start `git gc --auto`), which outlives
    the commit and takes that lock. Waiting for it is a race; the trace shows the start itself.
    """
    (root / "later.py").write_text("x = 1\n", encoding="utf-8")
    git(root, "add", "later.py")
    message = tmp_path / "later-commit.txt"
    message.write_text("Later commit\n", encoding="utf-8")
    trace = tmp_path / "trace2.json"
    env = {**os.environ, "GIT_TRACE2_EVENT": str(trace)}
    subprocess.run(["git", "-C", str(root), "commit", "-q", "-F", str(message)],
                   check=True, capture_output=True, env=env)
    if not trace.exists():
        # Why (review P1-01): trace2 exists since git 2.22; without it there is nothing to read.
        pytest.skip("this git writes no trace2 log (before 2.22)")
    starts = [json.loads(line) for line in trace.read_text(encoding="utf-8").splitlines()
              if '"child_start"' in line]
    return [event["argv"][1:3] for event in starts if event.get("event") == "child_start"]


def _locking_jobs(jobs):
    """The children that can outlive the commit and write under `.git`."""
    return [job for job in jobs if job and job[0] == "maintenance"]


def test_an_old_git_gc_child_that_exits_at_once_is_not_a_locking_job():
    # Why (review P1-01): before 2.29 `git commit` starts `git gc --auto` on every commit, and
    # with `gc.auto 0` that child exits at once without a lock; counting it failed the test on
    # an old git for the wrong reason. `git maintenance run` is the job that takes the lock.
    assert _locking_jobs([["gc", "--auto"]]) == []
    assert _locking_jobs([["maintenance", "run"]]) == [["maintenance", "run"]]


def test_fixture_commits_start_no_background_git_job(project, tmp_path_factory):
    jobs = _background_jobs_of_a_commit(project, tmp_path_factory.mktemp("trace"))
    assert not _locking_jobs(jobs), jobs


def test_CONTROLE_the_trace_sees_the_background_job_when_maintenance_is_on(tmp_path):
    # Why: an instrument that never sees the job would pass the test above on any fixture.
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    git(repo, "config", "user.name", "Example")
    git(repo, "config", "user.email", "example@example.invalid")
    git(repo, "config", "maintenance.auto", "true")
    jobs = _background_jobs_of_a_commit(repo, tmp_path)
    assert [job for job in jobs if job and job[0] in ("maintenance", "gc")], jobs


def test_explicit_cache_advances_journey_then_dirty_marks_stale(project, capsys):
    assert project_journey(project)["next_command"] == "hpp init --target ."
    (project / ".hpp").mkdir()
    (project / ".hpp/profile.json").write_text('{"schema":"hpp.init/v1"}', encoding="utf-8")
    assert project_journey(project)["next_command"] == "hpp inventory --target . --out"
    assert main(["inventory", "--target", str(project), "--out"]) == 0
    capsys.readouterr()
    assert project_journey(project)["next_command"] == "hpp codegraph build --target . --out"
    assert main(["codegraph", "build", "--target", str(project), "--out"]) == 0
    capsys.readouterr()
    assert project_journey(project)["next_command"] == "hpp lanes propose --target ."
    (project / "app.py").write_text("changed = True\n", encoding="utf-8")
    status = project_journey(project)
    assert status["inventory"]["status"] == "stale"
    assert status["codegraph"]["status"] == "stale"
    assert status["next_command"] == "hpp inventory --target . --out"


def test_lanes_default_is_only_a_proposal(project, capsys):
    assert main(["lanes", "propose", "--target", str(project)]) == 0
    proposal = json.loads(capsys.readouterr().out)
    assert proposal["schema"] == "hpp.lane-proposal/v1"
    assert not (project / ".hpp").exists()
    assert not (project / ".claude").exists()


def test_wrong_kind_cannot_complete_an_inventory_stage(project):
    fake = {"schema": "hpp.codegraph/v1", "commit": git(project, "rev-parse", "HEAD")}
    report = project_journey(project, inventory=fake)
    assert report["inventory"]["status"] == "invalid"


def test_project_atlas_includes_coverage_and_stale_marker(project, capsys):
    assert main(["codegraph", "build", "--target", str(project), "--out"]) == 0
    capsys.readouterr()
    page = render_atlas(project)
    assert 'id="project"' in page
    assert 'id="project-code"' in page
    assert "fresh" in page
    assert "symbols" in page or "coverage" in page
    for args in (["inventory", "--inspect"], ["codegraph", "show"]):
        assert main([*args, "--target", str(project)]) == 0
        value = json.loads(capsys.readouterr().out)
        canonical = json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
        assert hashlib.sha256(canonical.encode("ascii")).hexdigest() in page
    (project / "app.py").write_text("changed = True\n", encoding="utf-8")
    assert "stale" in render_atlas(project)


def test_invalid_and_oversized_measurement_is_not_accepted(tmp_path):
    source = tmp_path / "input.json"
    source.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="object"):
        read_document(source)
    source.write_bytes(b" " * (4 * 1024 * 1024 + 1))
    with pytest.raises(ValueError, match="exceeds"):
        read_document(source)


def test_external_failure_cannot_be_cached(project, capsys):
    assert main(["codegraph", "build", "--target", str(project), "--indexer-command",
                 '["nonexistent-indexer-example"]', "--out"]) == 2
    assert "failure" in capsys.readouterr().err
    assert not (project / ".hpp").exists()


def test_measurement_symlink_is_refused(tmp_path):
    real = tmp_path / "real.json"
    real.write_text("{}", encoding="utf-8")
    link = tmp_path / "linked.json"
    try:
        link.symlink_to(real)
    except OSError:
        pytest.skip("symlink creation is unavailable")
    with pytest.raises(ValueError, match="link"):
        read_document(link)
