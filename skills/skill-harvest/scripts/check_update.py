#!/usr/bin/env python3
"""Check RuleGarden once per local calendar day; never modify installed skills."""

import argparse
import datetime
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import urllib.request


REPOSITORY = "Canace22/RuleGarden"
SKILL_PATH = "skills/skill-harvest"
API = "https://api.github.com/repos/" + REPOSITORY


def today():
    return datetime.datetime.now().astimezone().date().isoformat()


def default_cache_dir():
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library/Caches"
    else:
        base = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
    return base / "rulegarden"


def fetch_json(url):
    request = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json", "User-Agent": "RuleGarden-update-check"
    })
    with urllib.request.urlopen(request, timeout=5) as response:
        data = response.read(2_000_001)
    if len(data) > 2_000_000:
        raise ValueError("GitHub response too large")
    return json.loads(data)


def revision(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{40}", value):
        raise ValueError("Expected a full Git commit SHA")
    return value


def latest_revision():
    commits = fetch_json(API + "/commits?sha=main&path=" + SKILL_PATH + "&per_page=1")
    return revision(commits[0]["sha"])


def upstream_files(commit):
    tree = fetch_json(API + "/git/trees/" + revision(commit) + "?recursive=1")
    if tree.get("truncated"):
        raise ValueError("Incomplete GitHub tree")
    files = {}
    for entry in tree["tree"]:
        if not entry["path"].startswith(SKILL_PATH + "/") or entry["type"] == "tree":
            continue
        if entry["type"] != "blob" or entry["mode"] not in ("100644", "100755"):
            raise ValueError("Unsupported upstream file type")
        files[entry["path"][len(SKILL_PATH) + 1:]] = revision(entry["sha"])
    if "SKILL.md" not in files:
        raise ValueError("Missing upstream SKILL.md")
    return files


def local_files(skill_dir):
    files = {}
    for path in sorted(skill_dir.rglob("*")):
        if path.is_symlink():
            raise ValueError("Linked files need manual review")
        if path.is_file():
            data = path.read_bytes()
            files[path.relative_to(skill_dir).as_posix()] = hashlib.sha1(
                b"blob " + str(len(data)).encode() + b"\0" + data
            ).hexdigest()
    if "SKILL.md" not in files:
        raise ValueError("Missing installed SKILL.md")
    return files


def local_changes(state, files):
    baseline = state.get("installed_files")
    if not baseline:
        return {"local_state": "unknown", "changed_files": []}
    changed = sorted(name for name in files.keys() | baseline.keys()
                     if files.get(name) != baseline.get(name))
    return {"local_state": "customized" if changed else "clean", "changed_files": changed}


def save_state(path, state):
    # Atomic replacement prevents a partially written cache after interruption.
    fd, temporary = tempfile.mkstemp(prefix="state-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(state, stream, ensure_ascii=False, indent=2)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def check(skill_dir, cache_dir, force=False, installed_revision=None):
    skill_dir = skill_dir.resolve()
    key = hashlib.sha256(os.path.normcase(str(skill_dir)).encode()).hexdigest()[:24]
    directory = cache_dir / key
    directory.mkdir(parents=True, exist_ok=True)
    state_path = directory / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
    if not isinstance(state, dict) or (
        "installed_files" in state and not isinstance(state["installed_files"], dict)
    ) or ("result" in state and not isinstance(state["result"], dict)):
        raise ValueError("Invalid local state")
    files = local_files(skill_dir)

    if installed_revision:
        commit = revision(installed_revision)
        baseline = upstream_files(commit)
        if files != baseline:
            return {"status": "baseline_rejected", "cached": False,
                    "local_state": "unknown", "message": "Files differ; installation was preserved"}
        known_latest = state.get("result", {}).get("latest_revision")
        known_files = (state.get("latest_files") if state.get("latest_files_revision") == known_latest
                       else state.get("installed_files") if state.get("installed_revision") == known_latest
                       else None)
        state.update(installed_revision=commit, installed_files=baseline)
        if known_latest:
            unchanged = known_latest == commit or known_files == baseline
            state["result"] = {"status": "up_to_date" if unchanged else "update_available",
                               "installed_revision": commit, "latest_revision": known_latest}
        save_state(state_path, state)
        return {"status": "baseline_recorded", "installed_revision": commit, "cached": False,
                **local_changes(state, files)}

    date = today()
    attempt = directory / ("attempt-" + date)
    if not force:
        try:
            # Claim the day before networking, including failures and concurrent callers.
            attempt.touch(exist_ok=False)
        except FileExistsError:
            result = (state.get("result", {}) if state.get("checked_date") == date else {})
            result = result or {"status": "check_pending"}
            return {**result, "cached": True, "check_date": date, **local_changes(state, files)}
    else:
        attempt.touch(exist_ok=True)
    for previous in directory.glob("attempt-*"):
        if previous != attempt:
            previous.unlink()

    try:
        latest = latest_revision()
        remote_files = state.get("installed_files")
        if state.get("installed_revision") != latest or not remote_files:
            remote_files = (state.get("latest_files")
                            if state.get("latest_files_revision") == latest else None)
            if not isinstance(remote_files, dict) or not remote_files:
                remote_files = upstream_files(latest)
            state.update(latest_files_revision=latest, latest_files=remote_files)
        if not state.get("installed_files"):
            # Bootstrap only an exact match; never bless an unknown local fork.
            if files == remote_files:
                state.update(installed_revision=latest, installed_files=remote_files)
        installed = state.get("installed_revision")
        # An installer may have recorded a later README-only repository commit.
        status = ("up_to_date" if state.get("installed_files") == remote_files else
                  "update_available" if installed else "baseline_missing")
        result = {"status": status, "installed_revision": installed, "latest_revision": latest}
    except (OSError, http.client.HTTPException, ValueError, KeyError, IndexError, TypeError):
        result = {"status": "check_failed", "message": "Check unavailable; continue using local skill"}
    state["result"] = result
    state["checked_date"] = date
    save_state(state_path, state)
    return {**result, "cached": False, "check_date": date, **local_changes(state, files)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill-dir", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--cache-dir", type=Path, default=default_cache_dir())
    parser.add_argument("--force", action="store_true", help="Manually check again today")
    parser.add_argument("--record-install", metavar="COMMIT", help="Verify and record an installed commit")
    args = parser.parse_args()
    try:
        result = check(args.skill_dir, args.cache_dir, args.force, args.record_install)
    except (OSError, http.client.HTTPException, ValueError, TypeError):
        result = {"status": "check_failed", "cached": False,
                  "message": "Local check unavailable; installation was preserved"}
    print(json.dumps(result, ensure_ascii=False))
    # Optional update detection must not block the actual skill workflow.
    return 0


if __name__ == "__main__":
    sys.exit(main())
