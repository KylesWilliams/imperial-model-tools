# Imperial Model Tools

[![CI](https://github.com/KylesWilliams/imperial-model-tools/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/KylesWilliams/imperial-model-tools/actions/workflows/tests.yml)

**Development preview · v0.4.0 · MIT · Python 3.10+**

A dependency-free command-line toolkit for preparing Source engine models, including Garry's Mod assets. It bridges the gap between exported SMD/DMX files and the QC preparation workflow without bundling Valve tools or copyrighted game assets.

## Install

From the repository root: `python -m pip install -e .` (a virtual environment is recommended).

## Quick start

```sh
imperial-model validate examples/prop.json
imperial-model qc examples/prop.json -o examples/prop.qc
imperial-model inspect examples
imperial-model log compiler.log
```

The first three commands use the synthetic triangle fixture. The last requires your own StudioMDL log. QC output must be beside the manifest; existing files are not overwritten unless --force is specified.

## Manifest

Required: model (relative .mdl output path), mesh (.smd/.dmx input), materials (relative material directory). Optional: idle (animation source; defaults to mesh), surfaceprop, static_prop, collision, bodygroups (object mapping names to lists of mesh paths or null for blank).

```json
{"model":"imperial/guard.mdl","mesh":"guard.smd","materials":"models/imperial/guard","idle":"idle.smd","bodygroups":{"helmet":[null,"helmet.smd"]}}
```

## Scope and limitations

- Generates basic QC directives and validates paths/file presence; does not validate bone weights, geometry, animation compatibility, texture references or engine limits.
- Inspects local source/texture/compiled files and provides heuristic compiler-log suggestions.
- Does not convert FBX/OBJ/GLB, create a player-model skeleton, generate VTF/VMT, or optimize textures. A static prop QC is not a ready-to-use player model.
- Use a compatible exporter and the correct Source branch compiler separately.
- The triangle fixture is a CLI example, not a verified in-game model.

## Development

Run `python -m unittest discover -s tests -v` after installation.

Independent community project; not affiliated with Valve or Facepunch. No Imperial Medieval server files are included.

## Imperial Open Source

Companion standalone projects:
- [imperial-devkit](https://github.com/KylesWilliams/imperial-devkit)
- [imperial-ui](https://github.com/KylesWilliams/imperial-ui)

See [TESTING.md](TESTING.md) for verified CI results and outstanding engine acceptance tests. These libraries do not require or include the private Imperial game server.

## Animated model QC template

See [examples/player-template.json](examples/player-template.json) for a starting manifest for an animated character. Supply your own compatible rigged SMD/DMX reference mesh, idle and walk animations, and optional helmet bodygroup. The template intentionally contains no character assets. Generate QC with the existing qc command, then validate using the validate command. Extra sequences accept mesh, fps (1–240) and loop (boolean); include_models accepts game-relative .mdl paths for external animation models. Includes are not local source files, so their presence is not checked by validate. Confirm skeleton compatibility, required animation sets, collision, hitboxes and model registration separately. This is a QC starting point, not a fully rigged or verified GMod player model. The optional Blender audit panel below is available; export and rig automation remain planned.

## Skeleton compatibility audit

Run `imperial-model skeleton reference.smd walk.smd` to compare SMD node hierarchies by bone name and parent name. Reports missing/extra bones, parent differences, invalid references and cycles. Exit code 0 means the hierarchy matches; 1 means differences or invalid input. This checks hierarchy only, not transforms, weights, mesh topology, DMX files or engine compatibility. It never modifies either model.

## Optional Blender mesh audit

The single-file add-on [blender/imperial_model_audit.py](blender/imperial_model_audit.py) is a separate, local preflight tool. Install it through Blender's legacy add-on Install from Disk workflow where supported (target API: Blender 3.6+), enable Imperial Model Audit, select a mesh in Object Mode and open the 3D View sidebar > Imperial > Audit Active Mesh. The JSON report prints to Blender's system console or launch terminal; it is not uploaded.

The report counts original mesh vertices and polygons, material slots, bones and deform groups, and flags unweighted, non-normalized, invalid or high-influence vertices. The default four-influence threshold is an advisory configurable property, not a claim about a specific Source compiler limit. The report inspects original mesh data rather than evaluated modifier output. It does not change the scene, generate weights, retarget bones, convert GLB/FBX to SMD, or guarantee Source compatibility. Unit tests use mock Blender objects; actual installation, UI and runtime behavior have not been verified in Blender.

API references: https://docs.blender.org/api/current/bpy.types.Object.html and https://docs.blender.org/api/current/bpy.types.Bone.html.

## Optional local compiler

`imperial-model compile model.qc --compiler /path/to/studiomdl --game /path/to/garrysmod` previews the command without executing it. Add `--execute` to run the explicitly selected trusted compiler in the QC directory, with a configurable 1–1800 second timeout and JSON report of output, exit status and heuristic diagnostics. The game directory must contain gameinfo.txt. This is not a sandbox: the compiler can write or overwrite model outputs and read files referenced by QC. Use trusted inputs and an isolated game directory, back up existing assets, and never run as administrator. No automatic downloads, binary redistribution or compile-success certification; tests mock the process. Check actual compiled files and game behavior separately. See https://wiki.facepunch.com/gmod/Important_Filetypes.
