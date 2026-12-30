"""Catch preprocessing fitted on validation or test samples inside a fold."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "FoldFitSentinel"
TAGLINE = "Catch preprocessing fitted on validation or test samples inside a fold."


def _group_overlap(fold, train, evaluation, groups):
    from collections import defaultdict

    if (train | evaluation) - groups.keys():
        raise ValueError(f"missing group assignments in fold {fold}")
    left, right = defaultdict(list), defaultdict(list)
    for name in sorted(train):
        left[groups[name]].append(name)
    for name in sorted(evaluation):
        right[groups[name]].append(name)
    for group in sorted(left.keys() & right.keys()):
        yield {
            "fold": fold,
            "reason": "group_overlap",
            "group": group,
            "training_ids": left[group],
            "evaluation_ids": right[group],
        }


def analyze(data, base_dir):
    def ids(v):
        if (
            not isinstance(v, list)
            or any(not isinstance(i, str) or not i for i in v)
            or len(set(v)) != len(v)
        ):
            raise ValueError("invalid ID list")
        return set(v)

    groups = data.get("groups")
    if "groups" in data and (
        not isinstance(groups, dict)
        or any(not isinstance(x, str) or not x.strip() for pair in groups.items() for x in pair)
    ):
        raise ValueError("groups must map sample IDs to nonempty group IDs")
    held_out = {}
    req = ids(data["required_stages"])
    folds = {}
    errors = []
    seen = set()
    out = []
    if not req:
        raise ValueError("need stages")
    for f in rows(data, "folds"):
        k = f["id"]
        train = ids(f["train"])
        ev = ids(f["evaluation"])
        if not isinstance(k, str) or not k or k in folds or not train or not ev or train & ev:
            raise ValueError("invalid fold")
        folds[k] = train
        if groups is not None:
            errors.extend(_group_overlap(k, train, ev, groups))
            held_out[k] = {groups[x] for x in ev}
    if not folds:
        raise ValueError("need folds")
    for f in rows(data, "fits"):
        k = f["fold"]
        stage = f["stage"]
        samples = ids(f["ids"])
        if (
            not isinstance(k, str)
            or k not in folds
            or not isinstance(stage, str)
            or not stage
            or (k, stage) in seen
            or not samples
        ):
            raise ValueError("invalid fit")
        seen.add((k, stage))
        outside = sorted(samples - folds[k])
        out.append(
            {"fold": k, "stage": stage, "fit_count": len(samples), "outside_training": outside}
        )
        if groups is not None:
            out[-1]["evaluation_group_ids"] = sorted(
                name for name in samples if groups.get(name) in held_out[k]
            )
        if outside:
            errors.append({"fold": k, "stage": stage, "reason": "outside_training", "ids": outside})
    missing = sorted((k, s) for k in folds for s in req if (k, s) not in seen)
    return report(
        not errors and not missing,
        {
            "folds": len(folds),
            "fit_records": len(out),
            "violations": len(errors),
            "missing_stages": len(missing),
        },
        {
            "fits": out,
            "violations": errors,
            "missing": [{"fold": k, "stage": s} for k, s in missing],
        },
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, OverflowError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
