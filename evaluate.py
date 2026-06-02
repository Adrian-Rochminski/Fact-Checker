"""
evaluate.py — Match results folder against LIAR2 and produce two summary JSONs.

Usage:
    python evaluate.py
    python evaluate.py --results /path/to/results --dataset /path/to/liar2_claims.json --out /path/to/output
"""
import argparse
import json
import pathlib
import re
from collections import Counter


LABELS = ["TRUE", "FALSE", "PARTIALLY_TRUE"]
COL_LABELS = ["TRUE", "FALSE", "PARTIALLY_TRUE", "MISLEADING", "UNVERIFIABLE", "OTHER"]


def normalise(s: str) -> str:
    return re.sub(r'\s+', ' ', s.strip().lower())


def load_matched(results_dir: pathlib.Path, dataset_path: pathlib.Path) -> list:
    with open(dataset_path) as f:
        dataset = json.load(f)
    claim_to_expected = {normalise(item["claim"]): item["expected"] for item in dataset}

    matched = []
    for fpath in sorted(results_dir.glob("*TEST.json")):
        try:
            with open(fpath) as f:
                data = json.load(f)
        except Exception:
            continue
        statements = data.get("statements", [])
        if not statements:
            continue
        predicted = statements[0].get("verdict", "").upper()
        if not predicted:
            continue
        claim_text = re.sub(r'^\[Claim date:[^\]]*\]\s*', '', data.get("url", "")).strip()
        expected = claim_to_expected.get(normalise(claim_text))
        if expected:
            matched.append({"expected": expected, "predicted": predicted, "claim": claim_text})
    return matched


def build_summary(records: list, label: str) -> dict:
    total = len(records)
    correct = sum(1 for r in records if r["predicted"] == r["expected"])

    by_label = {}
    for lbl in LABELS:
        sub = [r for r in records if r["expected"] == lbl]
        if not sub:
            continue
        c = sum(1 for r in sub if r["predicted"] == lbl)
        by_label[lbl] = {"total": len(sub), "correct": c, "accuracy": round(c / len(sub), 4)}

    confusion = {}
    for exp in LABELS:
        sub = [r for r in records if r["expected"] == exp]
        if not sub:
            continue
        row = {}
        for pred in COL_LABELS:
            if pred == "OTHER":
                cnt = sum(1 for r in sub if r["predicted"] not in COL_LABELS[:-1])
            else:
                cnt = sum(1 for r in sub if r["predicted"] == pred)
            row[pred] = cnt
        confusion[exp] = row

    return {
        "label": label,
        "total_claims": total,
        "correct": correct,
        "accuracy": round(correct / total, 4),
        "by_label": by_label,
        "predicted_distribution": dict(Counter(r["predicted"] for r in records).most_common()),
        "confusion_matrix": confusion,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", default="results")
    parser.add_argument("--dataset", default="tests/liar2_claims.json")
    parser.add_argument("--out",     default="tests/results")
    args = parser.parse_args()

    results_dir  = pathlib.Path(args.results)
    dataset_path = pathlib.Path(args.dataset)
    out_dir      = pathlib.Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    matched = load_matched(results_dir, dataset_path)
    print(f"Matched {len(matched)} claims")

    # Full (including MISLEADING)
    full = build_summary(matched, "all_predictions_including_misleading")
    out_full = out_dir / "eval_full.json"
    with open(out_full, "w") as f:
        json.dump(full, f, indent=2)
    print(f"Written {out_full}  (accuracy: {full['accuracy']*100:.2f}%)")

    # Excluding MISLEADING
    filtered = [r for r in matched if r["predicted"] != "MISLEADING"]
    excl = build_summary(filtered, "misleading_excluded")
    excl["excluded_misleading"] = len(matched) - len(filtered)
    out_excl = out_dir / "eval_no_misleading.json"
    with open(out_excl, "w") as f:
        json.dump(excl, f, indent=2)
    print(f"Written {out_excl}  (accuracy: {excl['accuracy']*100:.2f}%, "
          f"excluded {excl['excluded_misleading']} MISLEADING)")


if __name__ == "__main__":
    main()
