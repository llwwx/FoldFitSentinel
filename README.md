<div align="center">

<img src="assets/banner.svg" alt="FoldFitSentinel · Shared scene A crosses the train and evaluation split" width="100%">

**Trace preprocessing fits back to training samples and catch shared source groups across train and evaluation folds.**

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/FoldFitSentinel/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

Two non-overlapping patch IDs can still point to a single scene. Audit the source groups before trusting a scaler fitted only on training IDs.

## One minute · Distinct patches can still share a scene

The scaler only sees training IDs, but `patch1` and held-out `patch3` both come from `scene-A`. Add a top-level `groups` map to detect the shared source.

Run from the checkout with Python 3.11+. No install needed.

```bash
python foldfitsentinel.py examples/shared_scene.json --json
```

[Input](examples/shared_scene.json) · [Full report](examples/shared_scene.report.json) · Exit `1` · `details.violations[0]`

```json
{
  "fold": "f1",
  "reason": "group_overlap",
  "group": "scene-A",
  "training_ids": [
    "patch1"
  ],
  "evaluation_ids": [
    "patch3"
  ]
}
```

Map every training and evaluation sample to a nonempty group ID, such as a scene, patient or acquisition. Shared groups produce one violation per fold and group, even if a fit skipped the affected samples. Each fit lists affected sample IDs under `evaluation_group_ids`. Outside-training checks remain active. Group names are compared exactly within a fold. They cannot establish geographic independence.

<img src="assets/demo.svg" alt="shared_scene.json · FoldFitSentinel terminal output and exit 1" width="100%">

## Why FoldFitSentinel?

- A scaler sees evaluation IDs.
- One fold skips a stage.
- A fit record refers to the wrong partition.

<img src="assets/concept.svg" alt="Shared scene A crosses the train and evaluation split" width="100%">

`patch1` and `patch2` are valid training IDs. Only `patch1` shares a group with the held-out `patch3`. The diagram shows **group membership**, independent of spatial distance.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python foldfitsentinel.py examples/clean.json
python -m pip install .
foldfitsentinel examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
foldfitsentinel examples/flagged.json
```

## How it works

Compare the sample IDs logged by each fitted scaler, imputer, feature selector or other learned transform with its fold’s training IDs. A nonempty training subset is allowed. Missing records for required stages and observed fits outside training appear separately. Both fail the audit.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from foldfitsentinel import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["fits"][0]["ids"] = ["c"]
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "folds": 2,
  "fit_records": 2,
  "violations": 1,
  "missing_stages": 0
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
foldfitsentinel examples/clean.json --json > report.json
```

## Input and output

Each entry in `folds` needs a unique `id` and disjoint nonempty `train` and `evaluation` lists. List at least one stage in `required_stages`. Each `fits` record gives a known `fold`, a `stage` and nonempty `ids`. Each fold–stage pair can appear only once. Use unique nonempty strings within each ID or stage list.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `folds` | array (2) | array (2) |
| `required_stages` | array (1) | array (1) |
| `fits` | array (2) | array (1) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `folds` | `2` | `2` |
| `fit_records` | `2` | `1` |
| `violations` | `0` | `1` |
| `missing_stages` | `0` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
foldfitsentinel [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Different folds may share training samples. This check depends on exported IDs and cannot recover hidden fit calls, infer spatial overlap or detect changes to a frozen holdout.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
