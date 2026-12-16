# Testing and validation

## Verified CI baseline — 2026-12-16

Python 3.10, 3.12 and 3.13: editable installation and unittest discovery succeeded on all three matrix jobs.

[View the recorded successful GitHub Actions run](https://github.com/KylesWilliams/imperial-model-tools/actions/runs/49779833034). This result applies to that revision; consult Actions for the status of later changes.

## Runtime status

Not yet verified in the actual game or engine. The following checklist is pending, not a completed test report.

## Manual engine acceptance checklist

1. Use a clean directory containing the synthetic SMD fixture and manifest. Install with `python -m pip install -e .`.
2. Run `imperial-model validate examples/prop.json` and generate the QC with the command in README.
3. Confirm the QC contains the expected model path, material path, static-prop directive and idle sequence.
4. With a legitimate local Source SDK/compiler installation, supply a suitable material and compile using the correct game configuration.
5. Verify that the compiled model and materials load in Garry's Mod, inspect console warnings, and record game/compiler version and outcome.
6. Repeat with a user-owned collision mesh and a bodygroup manifest.

Do not upload proprietary game assets or private compiler paths. Passing CLI checks does not prove the generated model compiles or renders correctly.
