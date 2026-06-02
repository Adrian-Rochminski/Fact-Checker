"""
Analyze test results accuracy against LIAR test claims
Computes accuracy, confusion matrix, and generates comparison plots
"""

import json
from pathlib import Path
from collections import defaultdict
from typing import Dict, List, Any, Tuple
import matplotlib.pyplot as plt
import numpy as np
from difflib import SequenceMatcher

RESULTS_DIR = Path(__file__).parent.parent / "results"
TEST_CLAIMS_FILE = Path(__file__).parent / "liar_test_claims.json"


def load_test_claims() -> List[Dict[str, Any]]:
    """Load expected test claims"""
    if TEST_CLAIMS_FILE.exists():
        with open(TEST_CLAIMS_FILE, "r") as f:
            return json.load(f)
    return []


def load_test_results() -> List[Dict[str, Any]]:
    """Load all TEST result files"""
    results = []
    for file in RESULTS_DIR.glob("*_TEST.json"):
        with open(file, "r") as f:
            data = json.load(f)
            data["filename"] = file.name
            results.append(data)
    return results


def normalize_verdict(verdict: str) -> str:
    """Normalize verdict for comparison"""
    if not verdict:
        return "UNKNOWN"
    
    v = verdict.upper().replace("-", "_").replace(" ", "_")
    
    mappings = {
        "TRUE": "TRUE",
        "VERIFIED": "TRUE",
        "CORRECT": "TRUE",
        "ACCURATE": "TRUE",
        "FALSE": "FALSE",
        "INCORRECT": "FALSE",
        "WRONG": "FALSE",
        "PARTIALLY_TRUE": "PARTIALLY_TRUE",
        "PARTIALLY": "PARTIALLY_TRUE",
        "PARTLY_TRUE": "PARTIALLY_TRUE",
        "HALF_TRUE": "PARTIALLY_TRUE",
        "MISLEADING": "MISLEADING",
        "UNVERIFIABLE": "UNVERIFIABLE",
        "OPINION": "UNVERIFIABLE",
        "INSUFFICIENT": "UNVERIFIABLE",
    }
    
    return mappings.get(v, v)


def find_matching_claim(statement: str, test_claims: List[Dict]) -> Dict:
    """Find the best matching test claim for a statement"""
    best_match = None
    best_score = 0
    
    for claim in test_claims:
        claim_text = claim.get("claim", "")
        # Calculate similarity
        score = SequenceMatcher(None, statement.lower(), claim_text.lower()).ratio()
        
        if score > best_score:
            best_score = score
            best_match = claim
    
    return best_match, best_score


def compute_accuracy(results: List[Dict], test_claims: List[Dict]) -> Dict[str, Any]:
    """Compute accuracy by matching results to expected claims"""
    matches = []
    unmatched = []
    
    for result in results:
        for stmt in result.get("statements", []):
            statement_text = stmt.get("statement", "")
            actual_verdict = normalize_verdict(stmt.get("verdict", ""))
            confidence = stmt.get("confidence", 0)
            
            # Find matching claim
            matched_claim, score = find_matching_claim(statement_text, test_claims)
            
            if matched_claim and score > 0.6:  # Threshold for matching
                expected_verdict = normalize_verdict(matched_claim.get("expected", ""))
                is_correct = actual_verdict == expected_verdict
                
                matches.append({
                    "statement": statement_text,
                    "expected": expected_verdict,
                    "actual": actual_verdict,
                    "confidence": confidence,
                    "correct": is_correct,
                    "match_score": score,
                    "metadata": matched_claim.get("metadata", {}),
                })
            else:
                unmatched.append({
                    "statement": statement_text,
                    "actual": actual_verdict,
                    "confidence": confidence,
                })
    
    return {
        "matches": matches,
        "unmatched": unmatched,
        "total_matched": len(matches),
        "total_unmatched": len(unmatched),
    }


def build_confusion_matrix(matches: List[Dict]) -> Tuple[np.ndarray, List[str]]:
    """Build confusion matrix from matches"""
    verdicts = ["TRUE", "FALSE", "PARTIALLY_TRUE", "MISLEADING", "UNVERIFIABLE"]
    
    # Create index mapping
    idx = {v: i for i, v in enumerate(verdicts)}
    
    # Initialize matrix
    matrix = np.zeros((len(verdicts), len(verdicts)), dtype=int)
    
    for match in matches:
        expected = match["expected"]
        actual = match["actual"]
        
        if expected in idx and actual in idx:
            matrix[idx[expected], idx[actual]] += 1
    
    return matrix, verdicts


def print_accuracy_report(accuracy_data: Dict):
    """Print detailed accuracy report"""
    matches = accuracy_data["matches"]
    
    print("=" * 60)
    print("ACCURACY ANALYSIS")
    print("=" * 60)
    
    total = len(matches)
    correct = sum(1 for m in matches if m["correct"])
    
    print(f"\n📊 Matched statements: {total}")
    print(f"✓ Correct predictions: {correct}")
    print(f"✗ Incorrect predictions: {total - correct}")
    print(f"📈 Overall Accuracy: {correct/total*100:.1f}%" if total > 0 else "N/A")
    
    # Accuracy by expected verdict
    print("\n" + "-" * 40)
    print("ACCURACY BY EXPECTED VERDICT")
    print("-" * 40)
    
    by_expected = defaultdict(lambda: {"correct": 0, "total": 0})
    for m in matches:
        by_expected[m["expected"]]["total"] += 1
        if m["correct"]:
            by_expected[m["expected"]]["correct"] += 1
    
    for verdict in ["TRUE", "FALSE", "PARTIALLY_TRUE", "MISLEADING", "UNVERIFIABLE"]:
        data = by_expected[verdict]
        if data["total"] > 0:
            acc = data["correct"] / data["total"] * 100
            print(f"{verdict:15} {data['correct']:3}/{data['total']:3} ({acc:5.1f}%)")
    
    # Accuracy by actual verdict (precision)
    print("\n" + "-" * 40)
    print("PRECISION BY PREDICTED VERDICT")
    print("-" * 40)
    
    by_actual = defaultdict(lambda: {"correct": 0, "total": 0})
    for m in matches:
        by_actual[m["actual"]]["total"] += 1
        if m["correct"]:
            by_actual[m["actual"]]["correct"] += 1
    
    for verdict in ["TRUE", "FALSE", "PARTIALLY_TRUE", "MISLEADING", "UNVERIFIABLE"]:
        data = by_actual[verdict]
        if data["total"] > 0:
            prec = data["correct"] / data["total"] * 100
            print(f"{verdict:15} {data['correct']:3}/{data['total']:3} ({prec:5.1f}%)")
    
    # Confidence analysis
    print("\n" + "-" * 40)
    print("CONFIDENCE ANALYSIS")
    print("-" * 40)
    
    correct_confs = [m["confidence"] for m in matches if m["correct"]]
    incorrect_confs = [m["confidence"] for m in matches if not m["correct"]]
    
    if correct_confs:
        print(f"Correct predictions avg confidence: {np.mean(correct_confs):.2f}")
    if incorrect_confs:
        print(f"Incorrect predictions avg confidence: {np.mean(incorrect_confs):.2f}")


def plot_confusion_matrix(matrix: np.ndarray, labels: List[str], output_dir: Path):
    """Plot confusion matrix"""
    fig, ax = plt.subplots(figsize=(10, 8))
    
    # Create heatmap
    im = ax.imshow(matrix, cmap='Blues')
    
    # Add labels
    ax.set_xticks(np.arange(len(labels)))
    ax.set_yticks(np.arange(len(labels)))
    ax.set_xticklabels(labels, rotation=45, ha='right')
    ax.set_yticklabels(labels)
    
    # Add text annotations
    for i in range(len(labels)):
        for j in range(len(labels)):
            text = ax.text(j, i, matrix[i, j], ha="center", va="center", 
                          color="white" if matrix[i, j] > matrix.max()/2 else "black")
    
    ax.set_xlabel("Predicted Verdict", fontsize=12)
    ax.set_ylabel("Expected Verdict", fontsize=12)
    ax.set_title("Confusion Matrix: Expected vs Predicted Verdicts", fontsize=14, fontweight='bold')
    
    plt.colorbar(im, ax=ax)
    plt.tight_layout()
    plt.savefig(output_dir / "confusion_matrix.png", dpi=150)
    plt.close()
    print("✓ Saved confusion_matrix.png")


def plot_accuracy_by_verdict(matches: List[Dict], output_dir: Path):
    """Plot accuracy breakdown by verdict"""
    verdicts = ["TRUE", "FALSE", "PARTIALLY_TRUE", "MISLEADING", "UNVERIFIABLE"]
    
    # Calculate recall (by expected)
    recall_data = {"verdict": [], "recall": [], "count": []}
    by_expected = defaultdict(lambda: {"correct": 0, "total": 0})
    for m in matches:
        by_expected[m["expected"]]["total"] += 1
        if m["correct"]:
            by_expected[m["expected"]]["correct"] += 1
    
    for v in verdicts:
        d = by_expected[v]
        if d["total"] > 0:
            recall_data["verdict"].append(v)
            recall_data["recall"].append(d["correct"] / d["total"] * 100)
            recall_data["count"].append(d["total"])
    
    # Calculate precision (by actual)
    prec_data = {"verdict": [], "precision": [], "count": []}
    by_actual = defaultdict(lambda: {"correct": 0, "total": 0})
    for m in matches:
        by_actual[m["actual"]]["total"] += 1
        if m["correct"]:
            by_actual[m["actual"]]["correct"] += 1
    
    for v in verdicts:
        d = by_actual[v]
        if d["total"] > 0:
            prec_data["verdict"].append(v)
            prec_data["precision"].append(d["correct"] / d["total"] * 100)
            prec_data["count"].append(d["total"])
    
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    
    # Recall plot
    x = range(len(recall_data["verdict"]))
    bars1 = axes[0].bar(x, recall_data["recall"], color='#3498db', alpha=0.7)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(recall_data["verdict"], rotation=45, ha='right')
    axes[0].set_ylabel("Recall (%)")
    axes[0].set_title("Recall by Expected Verdict")
    axes[0].set_ylim(0, 100)
    axes[0].axhline(50, color='red', linestyle='--', alpha=0.5)
    
    # Add count labels
    for bar, count in zip(bars1, recall_data["count"]):
        axes[0].text(bar.get_x() + bar.get_width()/2, bar.get_height() + 2, 
                    f'n={count}', ha='center', va='bottom', fontsize=9)
    
    # Precision plot
    x = range(len(prec_data["verdict"]))
    bars2 = axes[1].bar(x, prec_data["precision"], color='#2ecc71', alpha=0.7)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(prec_data["verdict"], rotation=45, ha='right')
    axes[1].set_ylabel("Precision (%)")
    axes[1].set_title("Precision by Predicted Verdict")
    axes[1].set_ylim(0, 100)
    axes[1].axhline(50, color='red', linestyle='--', alpha=0.5)
    
    for bar, count in zip(bars2, prec_data["count"]):
        axes[1].text(bar.get_x() + bar.get_width()/2, bar.get_height() + 2, 
                    f'n={count}', ha='center', va='bottom', fontsize=9)
    
    plt.tight_layout()
    plt.savefig(output_dir / "accuracy_by_verdict.png", dpi=150)
    plt.close()
    print("✓ Saved accuracy_by_verdict.png")


def plot_confidence_vs_accuracy(matches: List[Dict], output_dir: Path):
    """Plot confidence vs correctness"""
    fig, ax = plt.subplots(figsize=(10, 6))
    
    correct = [(m["confidence"], 1) for m in matches if m["correct"]]
    incorrect = [(m["confidence"], 0) for m in matches if not m["correct"]]
    
    if correct:
        ax.hist([c[0] for c in correct], bins=20, alpha=0.6, label='Correct', color='#2ecc71')
    if incorrect:
        ax.hist([i[0] for i in incorrect], bins=20, alpha=0.6, label='Incorrect', color='#e74c3c')
    
    ax.set_xlabel("Confidence Score")
    ax.set_ylabel("Count")
    ax.set_title("Confidence Distribution: Correct vs Incorrect Predictions")
    ax.legend()
    
    plt.tight_layout()
    plt.savefig(output_dir / "confidence_vs_accuracy.png", dpi=150)
    plt.close()
    print("✓ Saved confidence_vs_accuracy.png")


def save_detailed_results(matches: List[Dict], output_dir: Path):
    """Save detailed comparison results"""
    output = []
    for m in sorted(matches, key=lambda x: x["statement"]):
        output.append({
            "statement": m["statement"][:100] + "..." if len(m["statement"]) > 100 else m["statement"],
            "expected": m["expected"],
            "actual": m["actual"],
            "correct": m["correct"],
            "confidence": m["confidence"],
            "speaker": m.get("metadata", {}).get("speaker", "unknown"),
        })
    
    with open(output_dir / "accuracy_comparison.json", "w") as f:
        json.dump(output, f, indent=2)
    print("✓ Saved accuracy_comparison.json")


def main():
    print("Loading test claims...")
    test_claims = load_test_claims()
    
    if not test_claims:
        print("No test claims found! Run hf_datasets.py first.")
        return
    
    print(f"Found {len(test_claims)} test claims")
    
    print("\nLoading test results...")
    results = load_test_results()
    
    if not results:
        print("No test results found!")
        return
    
    print(f"Found {len(results)} test result files")
    
    print("\nComputing accuracy...")
    accuracy_data = compute_accuracy(results, test_claims)
    
    print(f"\nMatched {accuracy_data['total_matched']} statements to test claims")
    print(f"Unmatched: {accuracy_data['total_unmatched']} statements")
    
    matches = accuracy_data["matches"]
    
    if not matches:
        print("No matches found! Check if test claims align with results.")
        return
    
    print_accuracy_report(accuracy_data)
    
    print("\n" + "=" * 60)
    print("GENERATING PLOTS")
    print("=" * 60)
    
    output_dir = RESULTS_DIR
    
    matrix, labels = build_confusion_matrix(matches)
    plot_confusion_matrix(matrix, labels, output_dir)
    
    plot_accuracy_by_verdict(matches, output_dir)
    plot_confidence_vs_accuracy(matches, output_dir)
    save_detailed_results(matches, output_dir)
    
    # Save summary
    total = len(matches)
    correct = sum(1 for m in matches if m["correct"])
    
    summary = {
        "total_matched": total,
        "correct": correct,
        "incorrect": total - correct,
        "accuracy": round(correct / total * 100, 2) if total > 0 else 0,
        "confusion_matrix": matrix.tolist(),
        "labels": labels,
    }
    
    with open(output_dir / "accuracy_summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    print("✓ Saved accuracy_summary.json")
    
    print("\n" + "=" * 60)
    print(f"✓ Analysis complete. Results saved to {output_dir}")
    print("=" * 60)


if __name__ == "__main__":
    main()
