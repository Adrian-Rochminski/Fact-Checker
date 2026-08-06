"""
Statystyki wyników fact-checkera z folderu results/
Oblicza: liczbę rekordów, accuracy ogólną, accuracy per klasa, confusion matrix
"""
import json
import glob
import argparse
from collections import Counter


def normalize_verdict(verdict: str) -> str:
    verdict_clean = verdict.lower().strip().replace("_", "-").replace(" ", "-")
    mappings = {
        "true": "true",
        "verified": "true",
        "correct": "true",
        "accurate": "true",
        "confirmed": "true",
        "mostly-true": "mostly-true",
        "mostly-correct": "mostly-true",
        "largely-true": "mostly-true",
        "half-true": "half-true",
        "partially-true": "half-true",
        "partly-true": "half-true",
        "mixed": "half-true",
        "partially-confirmed": "half-true",
        "partial": "half-true",
        "mostly-false": "mostly-false",
        "largely-false": "mostly-false",
        "mostly-incorrect": "mostly-false",
        "false": "false",
        "incorrect": "false",
        "wrong": "false",
        "misleading": "false",
        "debunked": "false",
        "unverifiable": "false",
        "unverified": "false",
        "opinion": "false",
        "insufficient": "false",
        "not-verifiable": "false",
        "pants-fire": "pants-fire",
        "pants-on-fire": "pants-fire",
        "error": "ERROR",
        "no-statements": "ERROR",
    }
    return mappings.get(verdict_clean, verdict_clean)


# Mapowanie 6-klasowej skali LIAR2 na znormalizowany 3-klasowy schemat
# zgodny z Tabelą label_mapping w pracy (true/mostly-true -> TRUE,
# half-true/mostly-false -> PARTIALLY_TRUE, false/pants-fire -> FALSE)
THREE_CLASS_MAP = {
    "true": "TRUE",
    "mostly-true": "TRUE",
    "half-true": "PARTIALLY_TRUE",
    "mostly-false": "PARTIALLY_TRUE",
    "false": "FALSE",
    "pants-fire": "FALSE",
    "ERROR": "ERROR",
}


def normalize_to_three_class(verdict_6class: str) -> str:
    """Mapuje znormalizowaną 6-klasową etykietę na 3-klasowy schemat ewaluacyjny."""
    return THREE_CLASS_MAP.get(verdict_6class, verdict_6class)


def load_ground_truth(dataset_path: str) -> dict:
    """Wczytuje ground truth z pliku liar2_claims.json -> {claim_key: expected_label}"""
    with open(dataset_path) as f:
        all_claims = json.load(f)
    lookup = {}
    for c in all_claims:
        key = f"[Claim date: {c['date']}] {c['claim']}"
        lookup[key] = c["expected"]
    return lookup


def load_results(results_dir: str, claim_lookup: dict) -> tuple[list, int]:
    """Wczytuje pliki JSON z results/ i dopasowuje do ground truth.

    Etykiety (zarówno przewidziane, jak i ground truth) są normalizowane
    najpierw do 6-klasowej skali LIAR2, a następnie mapowane do
    3-klasowego schematu ewaluacyjnego (TRUE / PARTIALLY_TRUE / FALSE).
    """
    result_files = glob.glob(f"{results_dir}/*_TEST.json")
    records = []
    not_found = 0
    for fpath in sorted(result_files):
        with open(fpath) as f:
            data = json.load(f)
        claim_key = data.get("url", "")
        if not data.get("statements"):
            not_found += 1
            continue
        predicted_raw = data["statements"][0]["verdict"]
        predicted = normalize_to_three_class(normalize_verdict(predicted_raw))
        expected = claim_lookup.get(claim_key)
        if expected is None:
            not_found += 1
            continue
        expected_norm = normalize_to_three_class(normalize_verdict(expected))
        records.append({
            "claim": claim_key,
            "expected": expected_norm,
            "predicted": predicted,
            "match": expected_norm == predicted,
        })
    return records, not_found


def print_confusion_matrix(records: list, all_classes: list) -> None:
    col_w = 16
    header = f"{'':16s}"
    for c in all_classes:
        header += f"{c[:col_w-1]:>{col_w}s}"
    print(header + "  <- Predicted")
    for true_cls in all_classes:
        row = f"{true_cls:16s}"
        for pred_cls in all_classes:
            count = sum(
                1 for r in records
                if r["expected"] == true_cls and r["predicted"] == pred_cls
            )
            row += f"{count:>{col_w}d}"
        print(row)
    print("^ Actual")


def main(results_dir: str, dataset_path: str) -> None:
    print("=" * 65)
    print("FACT CHECKER — ANALIZA WYNIKÓW (3-klasowy schemat)")
    print("=" * 65)
    print(f"Folder wyników : {results_dir}")
    print(f"Dataset        : {dataset_path}")
    print()

    claim_lookup = load_ground_truth(dataset_path)
    records, not_found = load_results(results_dir, claim_lookup)

    total = len(records)
    correct = sum(1 for r in records if r["match"])
    acc = correct / total if total > 0 else 0

    print(f"Rekordów wczytanych : {total}")
    if not_found:
        print(f"Pominięto (brak w datasecie / brak statements) : {not_found}")
    print(f"\nAccuracy ogólna : {correct}/{total} = {acc:.2%}")

    # Per-class accuracy
    all_expected_classes = sorted(set(r["expected"] for r in records))
    all_predicted_classes = sorted(set(r["predicted"] for r in records))
    all_classes = sorted(set(all_expected_classes) | set(all_predicted_classes))

    print("\n--- Accuracy per klasa (ground truth) ---")
    max_cls_len = max(len(c) for c in all_expected_classes)
    for cls in all_expected_classes:
        cls_records = [r for r in records if r["expected"] == cls]
        cls_correct = sum(1 for r in cls_records if r["match"])
        bar_len = int((cls_correct / len(cls_records)) * 20) if cls_records else 0
        bar = "█" * bar_len + "░" * (20 - bar_len)
        print(
            f"  {cls:{max_cls_len}s} : {cls_correct:3d}/{len(cls_records):3d}"
            f"  [{bar}]  {cls_correct/len(cls_records):.2%}"
        )

    # Confusion matrix
    print("\n--- Confusion Matrix ---")
    print_confusion_matrix(records, all_classes)

    # Distributions
    print("\n--- Rozkład klas ground truth ---")
    dist_gt = Counter(r["expected"] for r in records)
    for cls in all_expected_classes:
        bar_len = int((dist_gt[cls] / total) * 30)
        bar = "█" * bar_len
        print(f"  {cls:{max_cls_len}s} : {dist_gt[cls]:3d}  {bar}")

    print("\n--- Rozkład predykcji modelu ---")
    dist_pred = Counter(r["predicted"] for r in records)
    for cls in all_classes:
        bar_len = int((dist_pred.get(cls, 0) / total) * 30)
        bar = "█" * bar_len
        print(f"  {cls:{max_cls_len}s} : {dist_pred.get(cls, 0):3d}  {bar}")

    print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Statystyki wyników fact-checkera (3-klasowy schemat)")
    parser.add_argument(
        "--results-dir",
        default="results",
        help="Folder z plikami *_TEST.json (domyślnie: results/)",
    )
    parser.add_argument(
        "--dataset",
        default="tests/liar2_claims.json",
        help="Ścieżka do pliku z ground truth (domyślnie: tests/liar2_claims.json)",
    )
    args = parser.parse_args()
    main(args.results_dir, args.dataset)