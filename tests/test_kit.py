"""python -m unittest discover tests"""

import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent


def call(script, *args, stdin=""):
    done = subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True, input=stdin.encode())
    return done.returncode, (done.stdout + done.stderr).decode("utf-8", "replace")


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="kho bài học "))  # a space and accents, as real folders have
        self.addCleanup(shutil.rmtree, self.tmp)
        self.vault = self.tmp / "vault"
        self.rules = self.tmp / "AGENTS.md"

    def setup_kit(self, *args, dest=None):
        return call(KIT / "setup.py", "--dest", dest or self.vault, *args)

    def tool(self, *args):
        return call(self.vault / "_tools/lessons.py", *args)

    def files(self):
        return {p.relative_to(self.tmp).as_posix(): p.read_bytes() for p in self.tmp.rglob("*") if p.is_file()}


class Setup(Case):
    def test_dry_run_writes_nothing(self):
        self.rules.write_text("mine\n")
        before = self.files()
        code, out = self.setup_kit("--instructions", self.rules, "--dry-run")
        self.assertEqual((code, self.files()), (0, before), out)
        self.assertFalse(self.vault.exists())

    def test_install_keeps_user_text_and_repeats_safely(self):
        mine = "# Quy tắc của tôi\r\n\r\nLuôn trả lời tiếng Việt.\r\n".encode()
        self.rules.write_bytes(mine)
        self.assertEqual(self.setup_kit("--instructions", self.rules)[0], 0)
        text = self.rules.read_bytes()
        self.assertTrue(text.startswith(mine))
        self.assertNotIn(b"\n", text.replace(b"\r\n", b""))
        self.assertEqual((self.tmp / "AGENTS.md.bak").read_bytes(), mine)
        before = self.files()
        self.assertIn("Nothing to change", self.setup_kit("--instructions", self.rules)[1])
        self.assertEqual(self.files(), before)
        self.assertEqual(self.tool("doctor")[0], 0)

    def test_command_in_block_runs(self):
        self.setup_kit("--instructions", self.rules)
        script = re.search(r'"([^"]+lessons\.py)"', self.rules.read_text(encoding="utf-8")).group(1)
        self.assertEqual(call(script, "search", "x")[0], 0)

    def test_changed_answer_replaces_block(self):
        self.setup_kit("--instructions", self.rules)
        self.setup_kit("--instructions", self.rules, "--capture", "on-request")
        text = self.rules.read_text(encoding="utf-8")
        self.assertEqual(text.count("lesson-vault:start"), 1)
        self.assertIn("only when the user asks", text)

    def test_uninstall_leaves_notes_and_text(self):
        self.rules.write_bytes(b"top\n")
        self.setup_kit("--instructions", self.rules)
        with self.rules.open("a", newline="\n") as handle:
            handle.write("\nadded later\n")
        self.assertEqual(call(KIT / "setup.py", "--uninstall", "--instructions", self.rules)[0], 0)
        self.assertEqual(self.rules.read_text().split(), ["top", "added", "later"])
        self.assertTrue((self.vault / "INDEX.md").exists())

    def test_update_keeps_notes_and_old_tool(self):
        self.setup_kit()
        note = self.vault / "01_Lessons/mine.md"
        note.write_text("note")
        (self.vault / "INDEX.md").write_text("my index")
        (self.vault / "_tools/lessons.py").write_text("old")
        self.assertEqual(self.setup_kit()[0], 0)
        self.assertEqual((note.read_text(), (self.vault / "INDEX.md").read_text()), ("note", "my index"))
        self.assertEqual((self.vault / "_tools/lessons.py.bak").read_text(), "old")

    def test_refuses_bad_places_and_writes_nothing(self):
        busy = self.tmp / "busy"
        busy.mkdir()
        (busy / "thesis.docx").write_text("x")
        self.rules.write_text("mine")
        latin = self.tmp / "latin.md"
        latin.write_bytes(b"caf\xe9")
        broken = self.tmp / "broken.md"
        broken.write_text("<!-- lesson-vault:start -->")
        before = self.files()
        for dest, rules in [(busy, self.rules), (Path(self.tmp.anchor), self.rules), (KIT / "x", self.rules),
                            (self.vault, self.tmp / "missing/CLAUDE.md"), (self.vault, busy), (self.vault, latin), (self.vault, broken)]:
            code, out = self.setup_kit("--instructions", self.rules, "--instructions", rules, dest=dest)
            self.assertEqual(code, 2, out)
        self.assertEqual(self.files(), before)

    def test_without_a_person_it_needs_dest(self):
        code, out = call(KIT / "setup.py")
        self.assertEqual(code, 2, out)
        self.assertIn("SETUP_FOR_AI.md", out)


class Lessons(Case):
    def setUp(self):
        super().setUp()
        self.setup_kit()

    def add(self, title="Mất dữ liệu = lưu hai lần", *more):
        return self.tool("add", "--title", title, "--rule", "Khoá trước khi lưu.", "--tags", "data,Save", *more)

    FULL = ("--context", "c", "--happened", 'said "no" at C:\\temp', "--cause", "x", "--fix", "y")

    def test_draft_to_lesson(self):
        self.assertEqual(self.add("Mất dữ liệu = lưu hai lần", *self.FULL)[0], 0)
        self.assertIn("No matching", self.tool("search", "du lieu")[1])
        self.assertIn("[draft", self.tool("search", "du lieu", "--drafts")[1])
        self.assertEqual(self.tool("approve", "mat-du-lieu", "--by", 'Lan "L" Trần')[0], 0)
        out = self.tool("search", "MAT DU LIEU", "--project", "other", "--tag", "save")[1]
        self.assertIn("RULE: Khoá trước khi lưu.", out)
        self.assertEqual(self.tool("doctor")[0], 0, self.tool("doctor")[1])

    def test_unfinished_draft_is_refused(self):
        self.add()
        code, out = self.tool("approve", "mat-du", "--by", "Lan")
        self.assertEqual(code, 1)
        self.assertIn("'Root cause' is empty", out)
        self.assertIn("TO FIX", self.tool("review")[1])

    def test_approve_needs_a_name(self):
        self.add("A", *self.FULL)
        self.assertNotEqual(self.tool("approve", "a")[0], 0)

    def test_measured_needs_evidence(self):
        self.assertEqual(self.add("B", "--confidence", "measured")[0], 2)
        self.assertEqual(self.add("B", "--confidence", "measured", "--evidence", r"E:\new\table.txt:3", *self.FULL)[0], 0)
        self.assertEqual(self.tool("approve", "b.md", "--by", "Lan")[0], 0)
        self.assertEqual(self.tool("doctor")[0], 0)

    def test_same_title_is_refused(self):
        self.add()
        self.assertEqual(self.add("mat du lieu = LUU hai lan")[0], 1)

    def test_doctor_finds_smuggled_note(self):
        shutil.copy(self.vault / "_templates/lesson.md", self.vault / "01_Lessons/x.md")
        code, out = self.tool("doctor")
        self.assertEqual(code, 1)
        self.assertIn("status 'draft'", out)

    def test_examples_are_valid(self):
        for name, folder in [("mistake-measured.md", "04_Mistakes"), ("lesson-rule-of-thumb.md", "01_Lessons")]:
            shutil.copy(KIT / "examples" / name, self.vault / folder)
        code, out = self.tool("doctor")
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
