# FoldFitSentinel

**Catch preprocessing fitted on validation or test samples inside a fold.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Check each recorded fit step (scaler, feature selection, imputation, learned transform, etc.) against the exact permitted training IDs of its fold. Require configured preprocessing stages per fold and distinguish missing evidence from observed outside-fold fits.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
foldfitsentinel examples/clean.json
foldfitsentinel examples/flagged.json --json
```

Or run without installing: `python foldfitsentinel.py examples/clean.json`.

## Input contract

folds [{id,train:[sample IDs],evaluation:[sample IDs]}]; required_stages list unique strings; fits [{fold,stage,ids:[sample IDs]}]. Fit subsets permitted but nonempty. Each fold/stage must occur exactly once. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from foldfitsentinel import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
folds: 2
fit_records: 2
violations: 0
missing_stages: 0
exit: 0
```
### Flagged fixture

```text
folds: 2
fit_records: 1
violations: 1
missing_stages: 1
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Requires logged sample IDs used by fitted transforms; cannot infer hidden fit calls. Folds may share training samples. Not a geospatial group-split auditor or holdout-freeze tracker.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.

See [scikit-learn common pitfalls](https://scikit-learn.org/stable/common_pitfalls.html) for why preprocessing must learn only from the training subset. This auditor validates the exported fit-ID evidence from an existing pipeline.
