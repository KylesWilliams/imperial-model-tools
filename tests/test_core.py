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

    def test_bundled_example(self):
        from imperial_model_tools.core import load_manifest
        example = Path(__file__).resolve().parents[1] / "examples" / "prop.json"
        config = load_manifest(example)
        self.assertEqual(validate(config, example.parent), [])
        qc, refs = build_qc(config)
        self.assertIn("$staticprop", qc)
        self.assertEqual(refs, ["triangle.smd"])

    def test_invalid_manifest_fields(self):
        for patch in ({"static_prop": "yes"}, {"bodygroups": []}, {"bodygroups": {"hat": []}}, {"surfaceprop": "bad name"}, {"collision": "../x.smd"}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                build_qc({**self.config, **patch})

    def test_empty_mesh(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "body.smd").touch()
            (base / "hat.smd").write_text("test")
            self.assertEqual(validate(self.config, base), ["Missing or empty mesh: body.smd"])

    def test_animation_sequences(self):
        config = {**self.config, "sequences": {"walk": {"mesh": "walk.smd", "fps": 24, "loop": True}},
                  "include_models": ["player/example_animations.mdl"]}
        qc, refs = build_qc(config)
        self.assertIn('$sequence "walk" "walk.smd" fps 24 loop', qc)
        self.assertIn('$includemodel "player/example_animations.mdl"', qc)
        self.assertIn("walk.smd", refs)
        self.assertNotIn("player/example_animations.mdl", refs)

    def test_invalid_animation_options(self):
        for patch in (
            {"sequences": {"IDLE": {"mesh": "x.smd"}}},
            {"sequences": {"walk": {"mesh": "x.smd", "fps": float("nan")}}},
            {"sequences": {"walk": {"mesh": "../x.smd"}}},
            {"sequences": {"walk": {"mesh": "x.smd", "loop": "yes"}}},
            {"include_models": ["../animations.mdl"]},
            {"static_prop": True, "include_models": ["animations.mdl"]},
        ):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                build_qc({**self.config, **patch})
