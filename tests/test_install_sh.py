"""Tests for scripts/install.sh (validation + a local pinned install)."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "install.sh"
HAVE_GIT = shutil.which("git") is not None


def run_install(env_extra, timeout=60):
    env = dict(os.environ)
    env.pop("SKILL_NAME", None)
    env.pop("REPO_REF", None)
    env.pop("REPO_URL", None)
    env.update(env_extra)
    return subprocess.run(["bash", str(SCRIPT)], capture_output=True,
                          text=True, timeout=timeout, env=env)


class InstallShTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.skills = self.dir / "skills"

    def tearDown(self):
        self.tmp.cleanup()

    def test_bash_syntax(self):
        proc = subprocess.run(["bash", "-n", str(SCRIPT)],
                              capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_inspect_before_run_and_pin_documented(self):
        text = SCRIPT.read_text()
        self.assertIn("INSPECT BEFORE YOU RUN", text)
        self.assertIn("REPO_REF", text)

    def test_invalid_skill_names_rejected(self):
        for name in ("../evil", "a/b", "..", ".", "a..b", "a b",
                     "a;rm -rf", "-leading-dash-ok?no", "a$(id)", ""):
            # empty falls back to the default name, so skip asserting on it
            if name == "":
                continue
            proc = run_install({"SKILLS_DIR": str(self.skills),
                                "SKILL_NAME": name,
                                "REPO_URL": "/nonexistent/repo"})
            self.assertNotEqual(proc.returncode, 0, name)
            self.assertIn("invalid SKILL_NAME", proc.stderr, name)
        # nothing was created outside (or inside) the skills dir
        self.assertFalse((self.dir / "evil").exists())
        self.assertFalse(self.skills.exists())

    def test_invalid_repo_refs_rejected(self):
        for ref in ("-x", "--upload-pack=touch /tmp/pwn", "../main",
                    "a..b", "a:b", "a//b", "main/", ""):
            if ref == "":
                continue  # empty falls back to default 'main'
            proc = run_install({"SKILLS_DIR": str(self.skills),
                                "REPO_REF": ref,
                                "REPO_URL": "/nonexistent/repo"})
            self.assertNotEqual(proc.returncode, 0, ref)
            self.assertIn("invalid REPO_REF", proc.stderr, ref)
        self.assertFalse(self.skills.exists())

    def test_invalid_repo_url_rejected(self):
        proc = run_install({"SKILLS_DIR": str(self.skills),
                            "REPO_URL": "--upload-pack=touch /tmp/pwn"})
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("invalid REPO_URL", proc.stderr)

    @unittest.skipUnless(HAVE_GIT, "git not installed")
    def test_symlink_destination_refused(self):
        outside = self.dir / "outside"
        outside.mkdir()
        self.skills.mkdir(parents=True)
        (self.skills / "re-apk-audit").symlink_to(outside)
        proc = run_install({"SKILLS_DIR": str(self.skills),
                            "REPO_URL": "/nonexistent/repo"})
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("symlink", proc.stderr)
        self.assertEqual(list(outside.iterdir()), [])

    @unittest.skipUnless(HAVE_GIT, "git not installed")
    def test_pinned_install_and_update_from_local_repo(self):
        src = self.dir / "src"
        src.mkdir()

        def git(*args):
            subprocess.run(["git", "-C", str(src),
                            "-c", "user.email=test@example.com",
                            "-c", "user.name=Test", *args],
                           check=True, capture_output=True, text=True,
                           timeout=60)

        try:
            git("init", "-q")
            (src / "SKILL.md").write_text("version one\n")
            git("add", "SKILL.md")
        except subprocess.CalledProcessError:
            self.skipTest("git cannot create a repo in this environment "
                          "(sandbox git wrapper); CI runs this test")
        git("commit", "-q", "-m", "v1")
        git("tag", "v1.0.0")
        branch = subprocess.run(
            ["git", "-C", str(src), "branch", "--show-current"],
            capture_output=True, text=True, timeout=30).stdout.strip()
        (src / "SKILL.md").write_text("version two\n")
        git("commit", "-q", "-am", "v2")

        # pinned to the tag: must get v1 content, not latest
        proc = run_install({"SKILLS_DIR": str(self.skills),
                            "REPO_URL": str(src), "REPO_REF": "v1.0.0"})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        dest = self.skills / "re-apk-audit"
        self.assertEqual((dest / "SKILL.md").read_text(), "version one\n")

        # update to the branch: must move to v2
        proc = run_install({"SKILLS_DIR": str(self.skills),
                            "REPO_URL": str(src), "REPO_REF": branch})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual((dest / "SKILL.md").read_text(), "version two\n")

        # local changes block an update instead of being clobbered
        (dest / "SKILL.md").write_text("my edits\n")
        proc = run_install({"SKILLS_DIR": str(self.skills),
                            "REPO_URL": str(src), "REPO_REF": "v1.0.0"})
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("local changes", proc.stderr)
        self.assertEqual((dest / "SKILL.md").read_text(), "my edits\n")


if __name__ == "__main__":
    unittest.main()
