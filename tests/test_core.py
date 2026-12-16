import tempfile
import unittest
from pathlib import Path
from imperial_model_tools.core import build_qc, validate, inspect_tree, analyze_log
from imperial_model_tools.cli import main


class TestTools(unittest.TestCase):
    def setUp(self):
        self.config = {"model": "imperial/prop.mdl", "mesh": "body.smd", "materials": "models/imperial", "bodygroups": {"hat": [None, "hat.smd"]}}

    def test_qc(self):
        text, refs = build_qc(self.config)
        self.assertIn('$modelname "imperial/prop.mdl"', text)
        self.assertIn('    blank', text)
        self.assertEqual(refs, ["body.smd", "hat.smd"])

    def test_reject_unsafe_paths(self):
        for path in ("../body.smd", "/tmp/body.smd", "a/../body.smd", 'x".smd', "a//b.smd"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                build_qc({**self.config, "mesh": path})

    def test_validate(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            self.assertEqual(len(validate(self.config, base)), 2)
            for name in ("body.smd", "hat.smd"):
                (base / name).write_text("test")
            self.assertEqual(validate(self.config, base), [])
            self.assertEqual(len(inspect_tree(base)["source_meshes"]), 2)

    def test_log(self):
        rows = analyze_log("OK\nERROR: cannot open body.smd\nWARNING: test")
        self.assertEqual([x["line"] for x in rows], [2, 3])

    def test_cli_overwrite(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            manifest = base / "model.json"
            manifest.write_text(json.dumps(self.config))
            output = base / "model.qc"
            args = ["qc", str(manifest), "-o", str(output)]
            self.assertEqual(main(args), 0)
            self.assertEqual(main(args), 1)
            self.assertEqual(main(args + ["--force"]), 0)
