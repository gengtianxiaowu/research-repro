"""Offline integration tests. Run with python -m unittest discover -s tests -v."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "research-repro"
SKILL = PLUGIN / "skills" / "research-repro"
DOCTOR = SKILL / "scripts" / "repro_doctor.py"
SCAFFOLD = SKILL / "scripts" / "scaffold.py"


class Trial(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cwd = Path(temp.name) / "离线 test"
        self.cwd.mkdir()

    def invoke(self, script, *args, code=0, path=""):
        env = dict(os.environ, PYTHONPATH=str(path), PYTHONUTF8="1", PYTHONNOUSERSITE="1")
        proc = subprocess.run([sys.executable, str(script), *args], env=env, cwd=self.cwd,
                              text=True, encoding="utf-8", capture_output=True, timeout=50)
        self.assertEqual(proc.returncode, code, proc.stderr + proc.stdout)
        return proc

    def test_chinese_status_in_captured_output(self):
        # Emulate a legacy Python pipe encoding, without enabling Python UTF-8 mode.
        env = dict(os.environ, PYTHONUTF8="0", PYTHONIOENCODING="gbk", PYTHONNOUSERSITE="1")
        for script, args, label in ((SCAFFOLD, ["动作预测 入门"], "动作预测 入门"),
                                    (DOCTOR, [], "内存")):
            process = subprocess.run([sys.executable, str(script), *args], cwd=self.cwd,
                                     env=env, capture_output=True, timeout=30)
            self.assertEqual(process.returncode, 0, process.stderr)
            self.assertIn(label, process.stdout.decode("utf-8"))
        self.assertTrue((self.cwd / "projects/动作预测 入门/README.md").is_file())

    def test_new_project_uses_cwd_and_keeps_unicode(self):
        for name in ("动作预测", "动作预测 第二组"):
            self.invoke(SCAFFOLD, name)
            project = self.cwd / "projects" / name
            self.assertIn(name, (project / "README.md").read_text(encoding="utf-8"))
            self.assertEqual(len(list(project.rglob("*.md"))), 9)
            for sub in ("notes", "code", "env", "outputs", "experiments"):
                self.assertTrue((project / sub).is_dir())
            self.assertTrue((project / "code-map.md").is_file())

    def test_never_overwrites(self):
        out = self.cwd / "实验记录"
        self.invoke(SCAFFOLD, "base", "--root", str(out))
        note = out / "base" / "repro-log.md"
        note.write_bytes(b"my data")
        self.invoke(SCAFFOLD, "base", "--root", str(out), code=1)
        self.invoke(SCAFFOLD, "base", "--root", str(out), "--force", code=2)
        self.assertEqual(note.read_bytes(), b"my data")

    def test_unsafe_names_are_rejected(self):
        for name in ("..", "../outside", "..\\outside", "/tmp", "C:temp", "CON.txt", "lpt1",
                     "NUL .txt", "foo.", "名字 ", ".git", " ", "a|b"):
            with self.subTest(name=name):
                self.invoke(SCAFFOLD, name, code=2)
        self.assertEqual(list(self.cwd.iterdir()), [])

    def fake_torch(self, code):
        path = self.cwd / "fake"
        path.mkdir(exist_ok=True)
        (path / "torch.py").write_text(code, encoding="utf-8")
        return path

    def test_default_does_not_import_torch_or_expose_paths(self):
        path = self.fake_torch("from pathlib import Path\nPath('imported').touch()\n")
        result = self.invoke(DOCTOR, "--json", path=path)
        self.assertFalse((self.cwd / "imported").exists())
        report = json.loads(result.stdout)
        self.assertEqual(report["torch_probe"]["status"], "skipped")
        self.assertTrue(report["cwd_non_ascii"])
        for value in (sys.executable, str(self.cwd), str(Path.home())):
            self.assertNotIn(value, str(report))

    def test_broken_import_is_contained(self):
        path = self.fake_torch("print('noise')\nraise OSError('private detail')\n")
        proc = self.invoke(DOCTOR, "--probe-torch", "--json", path=path, code=1)
        self.assertEqual(json.loads(proc.stdout)["torch_probe"], {"status": "error", "reason": "OSError"})
        self.assertNotIn("private detail", proc.stdout + proc.stderr)

    def test_cpu_is_valid_unless_cuda_required(self):
        path = self.fake_torch("from types import SimpleNamespace as NS\n__version__='cpu'\n"
                               "version=NS(cuda=None)\ncuda=NS(is_available=lambda:False)\n")
        for flag, code in (("--probe-torch", 0), ("--require-cuda", 1)):
            proc = self.invoke(DOCTOR, flag, "--json", path=path, code=code)
            self.assertFalse(json.loads(proc.stdout)["torch_probe"]["cuda_available"])

    def test_visible_gpu(self):
        path = self.fake_torch("from types import SimpleNamespace as NS\n__version__='fake'\n"
                               "version=NS(cuda='mock')\ncuda=NS(is_available=lambda:True, "
                               "device_count=lambda:1, get_device_properties=lambda i:"
                               "NS(name='test GPU', total_memory=5*2**30))\n")
        proc = self.invoke(DOCTOR, "--json", "--require-cuda", path=path)
        self.assertEqual(json.loads(proc.stdout)["torch_probe"]["devices"][0]["vram_gib"], 5)

    def test_offline_exercise(self):
        lesson = (SKILL / "references/week-one.md").read_text(encoding="utf-8")
        source = re.findall(r"```python\n(.*?)```", lesson, re.S)[0]
        script = self.cwd / "motion.py"
        script.write_text(source, encoding="utf-8")
        values = [float(line.split()[-1]) for line in self.invoke(script).stdout.splitlines()]
        self.assertEqual(values, [3, 0, 0, 3])

    def test_links_and_plugin_layout(self):
        market = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text(encoding="utf-8"))
        item = market["plugins"][0]
        self.assertEqual(ROOT / item["source"]["path"], PLUGIN)
        plugin = json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(item["name"], plugin["name"])
        self.assertEqual((ROOT / "LICENSE").read_bytes(), (SKILL / "LICENSE").read_bytes())
        for file in ROOT.rglob("*.md"):
            for link in re.findall(r"\]\(([^)]+)\)", file.read_text(encoding="utf-8")):
                if link.startswith(("https://", "#")):
                    continue
                dest = (file.parent / link.split("#")[0]).resolve()
                self.assertTrue(dest.exists(), (file, link))
                if SKILL in file.parents:
                    self.assertIn(SKILL, dest.parents)

    def test_both_archives_and_standalone_execution(self):
        output = self.cwd / "dist"
        for _ in range(2):
            self.invoke(ROOT / "tools" / "package.py", "--output", str(output))
            current = (output / "SHA256SUMS.txt").read_bytes()
            if _:
                self.assertEqual(current, previous)
            previous = current
        self.assertEqual(len(current.splitlines()), 2)
        for line in current.decode("ascii").splitlines():
            expected, name = line.split()
            path = output / name
            self.assertEqual(sha256(path.read_bytes()).hexdigest(), expected)
            with ZipFile(path) as bundle:
                plugin = "-plugin-" in name
                self.assertEqual("plugin.json" in bundle.namelist(), plugin)
                prefix = ("skills/" if plugin else "") + "research-repro/"
                for file in SKILL.rglob("*"):
                    if file.is_file() and "__pycache__" not in file.parts:
                        self.assertEqual(bundle.read(prefix + file.relative_to(SKILL).as_posix()),
                                         file.read_bytes())
                bundle.extractall(self.cwd / name)
            installed = self.cwd / name / prefix
            self.invoke(installed / "scripts" / "scaffold.py", f"demo-{plugin}")
            self.invoke(installed / "scripts" / "repro_doctor.py", "--json")
