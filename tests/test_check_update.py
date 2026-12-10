"""Update checks must be daily, fail open, and leave every installed file intact."""

import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "skills/skill-harvest/scripts/check_update.py"
SPEC = importlib.util.spec_from_file_location("check_update", SCRIPT)
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)
OLD = "a" * 40
NEW = "b" * 40


class UpdateCheckTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.skill = self.root / "installed-skill"
        self.skill.mkdir()
        (self.skill / "SKILL.md").write_text("Original workflow\n")
        self.baseline = checker.local_files(self.skill)
        self.cache = self.root / "cache"
        self.date = patch.object(checker, "today", return_value="2026-12-10")
        self.date_mock = self.date.start()
        self.addCleanup(self.date.stop)
        self.latest = OLD
        self.calls = []

        def fetch(url):
            self.calls.append(url)
            if "/commits?" in url:
                return [{"sha": self.latest}]
            manifest = dict(self.baseline)
            if NEW in url:
                manifest["SKILL.md"] = "c" * 40
            return {"tree": [{"path": checker.SKILL_PATH + "/" + name,
                              "type": "blob", "mode": "100644", "sha": sha}
                             for name, sha in manifest.items()]}

        self.fetch = patch.object(checker, "fetch_json", side_effect=fetch)
        self.fetch.start()
        self.addCleanup(self.fetch.stop)

    def run_check(self, **kwargs):
        return checker.check(self.skill, self.cache, **kwargs)

    def record(self):
        self.assertEqual(self.run_check(installed_revision=OLD)["status"], "baseline_recorded")
        self.calls.clear()

    def test_daily_cache_and_next_local_day(self):
        self.assertEqual(self.run_check()["status"], "up_to_date")
        first_calls = len(self.calls)
        self.assertTrue(self.run_check()["cached"])
        self.assertEqual(len(self.calls), first_calls)
        self.date_mock.return_value = "2026-12-11"
        self.assertFalse(self.run_check()["cached"])
        self.assertEqual(len(self.calls), first_calls + 1)

    def test_new_version_is_detected_without_writing_clean_install(self):
        self.record()
        self.latest = NEW
        result = self.run_check()
        self.assertEqual(result["status"], "update_available")
        self.assertEqual(result["local_state"], "clean")
        self.assertEqual(checker.local_files(self.skill), self.baseline)
        self.assertEqual(len(self.calls), 2)

    def test_readme_only_install_commit_does_not_report_a_skill_update(self):
        self.assertEqual(self.run_check(installed_revision="d" * 40)["status"], "baseline_recorded")
        self.assertEqual(self.run_check()["status"], "up_to_date")

    def test_customizations_including_added_files_survive(self):
        self.record()
        (self.skill / "SKILL.md").write_text("My custom workflow\n")
        (self.skill / "my-notes.md").write_text("Keep these notes\n")
        before = checker.local_files(self.skill)
        self.latest = NEW
        result = self.run_check()
        self.assertEqual(result["local_state"], "customized")
        self.assertEqual(result["changed_files"], ["SKILL.md", "my-notes.md"])
        self.assertEqual(checker.local_files(self.skill), before)
        self.assertEqual(result["status"], "update_available")

    def test_local_edits_are_detected_even_when_network_result_is_cached(self):
        self.run_check()
        (self.skill / "SKILL.md").write_text("Edited later today\n")
        result = self.run_check()
        self.assertTrue(result["cached"])
        self.assertEqual(result["local_state"], "customized")

    def test_network_failure_is_cached_but_manual_force_can_retry(self):
        with patch.object(checker, "fetch_json", side_effect=OSError("Offline")) as fetch:
            self.assertEqual(self.run_check()["status"], "check_failed")
            self.assertTrue(self.run_check()["cached"])
            self.assertEqual(fetch.call_count, 1)
        self.assertEqual(self.run_check(force=True)["status"], "up_to_date")

    def test_unknown_local_fork_is_not_blessed_or_overwritten(self):
        (self.skill / "SKILL.md").write_text("Untracked custom fork\n")
        before = checker.local_files(self.skill)
        result = self.run_check()
        self.assertEqual(result["status"], "baseline_missing")
        self.assertEqual(result["local_state"], "unknown")
        self.assertEqual(self.run_check(installed_revision=OLD)["status"], "baseline_rejected")
        self.assertEqual(checker.local_files(self.skill), before)

    def test_incomplete_upstream_tree_does_not_establish_a_baseline(self):
        with patch.object(checker, "fetch_json", side_effect=[
            [{"sha": OLD}], {"tree": [], "truncated": True}
        ]):
            self.assertEqual(self.run_check()["status"], "check_failed")
        self.assertEqual(self.run_check()["local_state"], "unknown")

    def test_shared_install_path_shares_cache_across_callers(self):
        self.run_check()
        calls = len(self.calls)
        alias = self.root / "another-project-entry"
        try:
            alias.symlink_to(self.skill, target_is_directory=True)
        except OSError:
            self.skipTest("This host does not allow creating symlinks")
        result = checker.check(alias, self.cache)
        self.assertTrue(result["cached"])
        self.assertEqual(len(self.calls), calls)


if __name__ == "__main__":
    unittest.main()
