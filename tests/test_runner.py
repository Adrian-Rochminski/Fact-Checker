"""
Fact Checker Test Runner
Tests the review_article functionality with predefined claims via API
"""

import argparse
import json
import requests
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any
from dotenv import load_dotenv
import os

load_dotenv()

API_BASE_URL = os.environ.get("API_BASE_URL", "http://127.0.0.1:8001")
API_ENDPOINT = f"{API_BASE_URL}/api/review-article-test/"


# TEST_CLAIMS = [
#     {"claim": "The Earth revolves around the Sun", "expected": "TRUE", "category": "astronomy"},
#     {"claim": "Water boils at 100 degrees Celsius at sea level", "expected": "TRUE", "category": "science"},
#     {"claim": "The Amazon River is in South America", "expected": "TRUE", "category": "geography"},
    
#     {"claim": "The Sun revolves around the Earth", "expected": "FALSE", "category": "astronomy"},
#     {"claim": "Vaccines cause autism", "expected": "FALSE", "category": "health"},
#     {"claim": "The Great Wall of China is visible from the Moon with the naked eye", "expected": "FALSE", "category": "science"},
    
#     {"claim": "Coffee is good for your health", "expected": "PARTIALLY_TRUE", "category": "health"},
#     {"claim": "Electric cars produce zero emissions", "expected": "PARTIALLY_TRUE", "category": "environment"},
    
#     {"claim": "Democracy is the best form of government", "expected": "UNVERIFIABLE", "category": "politics"},
#     {"claim": "Artificial intelligence will surpass human intelligence", "expected": "UNVERIFIABLE", "category": "technology"},
# ]

DATASET_FILES = {
    "liar": "liar_test_claims.json",
    "liar2": "liar2_claims.json",
    "fever": "fever_test_claims.json",
}


def load_test_claims(dataset: str = "liar", start: int = 0) -> List[Dict[str, Any]]:
    """Load test claims from dataset file. start is 1-based (0 = from beginning)."""
    filename = DATASET_FILES.get(dataset.lower())
    if not filename:
        raise ValueError(f"Unknown dataset '{dataset}'. Choose from: {list(DATASET_FILES)}")
    claims_file = Path(__file__).parent / filename
    if not claims_file.exists():
        raise FileNotFoundError(f"Dataset file not found: {claims_file}")
    with open(claims_file, "r") as f:
        claims = json.load(f)
    if start > 0:
        claims = claims[start - 1:]  # convert 1-based to 0-based slice
    return claims

def run_single_test(claim_data: Dict[str, str]) -> Dict[str, Any]:
    claim = claim_data["claim"]
    expected = claim_data["expected"]
    category = claim_data.get("category", "general")
    
    print(f"\nTesting: '{claim}'")
    print(f"Expected: {expected}")
    
    try:
        date = claim_data.get("date", "")
        claim_with_date = f"[Claim date: {date}] {claim}" if date else claim
        payload = {"claim": claim_with_date}
        response = requests.post(API_ENDPOINT, json=payload, timeout=60000000)
        
        if response.status_code != 200:
            print(f"API ERROR: Status {response.status_code}")
            return {
                "claim": claim,
                "category": category,
                "expected": expected,
                "expected_normalized": normalize_verdict(expected),
                "actual": "API_ERROR",
                "actual_normalized": "ERROR",
                "confidence": 0.0,
                "evidence_count": 0,
                "match": False,
                "error": f"HTTP {response.status_code}: {response.text}"
            }
        
        result = response.json()
        result = result[1][1][0]
        actual_verdict = result["verdict"]
        confidence =result["confidence"]
        evidence_count = 0
 
        actual_normalized = normalize_verdict(actual_verdict)
        expected_normalized = normalize_verdict(expected)
        
        is_match = actual_normalized == expected_normalized
        
        print(f"Actual: {actual_verdict} (normalized: {actual_normalized})")
        print(f"Confidence: {confidence:.2f}")
        print(f"Match: {'✓' if is_match else '✗'}")
        
        return {
            "claim": claim,
            "category": category,
            "expected": expected,
            "expected_normalized": expected_normalized,
            "actual": actual_verdict,
            "actual_normalized": actual_normalized,
            "confidence": confidence,
            "evidence_count": evidence_count,
            "match": is_match,
            "error": result.get("errors", [None])[0] if result.get("errors") else None
        }
        
    except requests.exceptions.RequestException as e:
        print(f"REQUEST ERROR: {str(e)}")
        return {
            "claim": claim,
            "category": category,
            "expected": expected,
            "expected_normalized": normalize_verdict(expected),
            "actual": "REQUEST_ERROR",
            "actual_normalized": "ERROR",
            "confidence": 0.0,
            "evidence_count": 0,
            "match": False,
            "error": str(e)
        }
    except Exception as e:
        print(f"ERROR: {str(e)}")
        return {
            "claim": claim,
            "category": category,
            "expected": expected,
            "expected_normalized": normalize_verdict(expected),
            "actual": "ERROR",
            "actual_normalized": "ERROR",
            "confidence": 0.0,
            "evidence_count": 0,
            "match": False,
            "error": str(e)
        }


def normalize_verdict(verdict: str) -> str:
    """Normalize verdict strings for comparison — 6-label LIAR2 mode"""
    verdict_clean = verdict.lower().strip().replace("_", "-").replace(" ", "-")

    mappings = {
        # true
        "true": "true",
        "verified": "true",
        "correct": "true",
        "accurate": "true",
        "confirmed": "true",

        # mostly-true
        "mostly-true": "mostly-true",
        "mostly-correct": "mostly-true",
        "largely-true": "mostly-true",

        # half-true
        "half-true": "half-true",
        "partially-true": "half-true",
        "partially-true": "half-true",
        "partly-true": "half-true",
        "mixed": "half-true",
        "partially-confirmed": "half-true",
        "partial": "half-true",

        # mostly-false
        "mostly-false": "mostly-false",
        "largely-false": "mostly-false",
        "mostly-incorrect": "mostly-false",

        # false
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

        # pants-fire
        "pants-fire": "pants-fire",
        "pants-on-fire": "pants-fire",

        # errors
        "error": "ERROR",
        "no-statements": "ERROR",
    }

    return mappings.get(verdict_clean, verdict_clean)


def calculate_metrics(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Calculate accuracy and other metrics"""
    valid = [r for r in results if r["actual_normalized"] != "ERROR"]
    total = len(valid)
    correct = sum(1 for r in valid if r["match"])
    
    by_category = {}
    for r in results:
        if r["actual_normalized"] == "ERROR":
            continue
        cat = r["category"]
        if cat not in by_category:
            by_category[cat] = {"total": 0, "correct": 0}
        by_category[cat]["total"] += 1
        if r["match"]:
            by_category[cat]["correct"] += 1
    
    # By verdict type
    by_verdict = {}
    for r in results:
        if r["actual_normalized"] == "ERROR":
            continue
        verdict_type = r["expected_normalized"]
        if verdict_type not in by_verdict:
            by_verdict[verdict_type] = {"total": 0, "correct": 0}
        by_verdict[verdict_type]["total"] += 1
        if r["match"]:
            by_verdict[verdict_type]["correct"] += 1
    
    # Average confidence
    avg_confidence = sum(r["confidence"] for r in valid) / total if total > 0 else 0
    
    # Error rate
    error_count = sum(1 for r in results if r["actual_normalized"] == "ERROR")
    
    return {
        "total_tests": total,
        "total_with_errors": len(results),
        "correct": correct,
        "accuracy": correct / total if total > 0 else 0,
        "error_rate": error_count / len(results) if results else 0,
        "average_confidence": avg_confidence,
        "by_category": {k: {"accuracy": v["correct"]/v["total"] if v["total"] > 0 else 0, **v} for k, v in by_category.items()},
        "by_verdict": {k: {"accuracy": v["correct"]/v["total"] if v["total"] > 0 else 0, **v} for k, v in by_verdict.items()}
    }


def run_tests(dataset: str = "liar", start: int = 0):
    """Main test runner"""
    test_claims = load_test_claims(dataset, start)

    print("=" * 60)
    print("FACT CHECKER TEST RUNNER")
    print("=" * 60)
    print(f"API Endpoint: {API_ENDPOINT}")
    print(f"Dataset: {dataset.upper()}  |  Starting from record: {start if start > 0 else 1}")

    # Setup paths
    test_dir = Path(__file__).parent
    results_dir = test_dir / "results"
    results_dir.mkdir(exist_ok=True)

    # Create timestamp for this run
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Test API connection
    print("\nTesting API connection...")
    try:
        health_response = requests.get(f"{API_BASE_URL}/api/health/", timeout=50)
        if health_response.status_code == 200:
            print("✓ API is reachable")
        else:
            print(f"⚠ API returned status {health_response.status_code}")
    except requests.exceptions.RequestException as e:
        print(f"✗ Cannot reach API at {API_BASE_URL}")
        print(f"  Error: {e}")
        print("\n  Make sure the Django server is running:")
        print(f"  python manage.py runserver")
        return

    # Run tests
    print(f"\nRunning {len(test_claims)} test claims...")
    print("-" * 60)

    results = []
    for claim_data in test_claims:
        result = run_single_test(claim_data)
        results.append(result)
    
    # Calculate metrics
    print("\n" + "=" * 60)
    print("CALCULATING METRICS...")
    metrics = calculate_metrics(results)
    
    # Print summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Total Tests: {metrics['total_tests']}")
    print(f"Correct: {metrics['correct']}")
    print(f"Accuracy: {metrics['accuracy']:.2%}")
    print(f"Error Rate: {metrics['error_rate']:.2%}")
    print(f"Average Confidence: {metrics['average_confidence']:.2f}")
    
    print("\nBy Category:")
    for cat, data in metrics['by_category'].items():
        print(f"  {cat}: {data['correct']}/{data['total']} ({data['accuracy']:.2%})")
    
    print("\nBy Verdict Type:")
    for verdict, data in metrics['by_verdict'].items():
        print(f"  {verdict}: {data['correct']}/{data['total']} ({data['accuracy']:.2%})")
    
    # Save results
    output = {
        "timestamp": timestamp,
        "test_run": {
            "total_claims": len(test_claims),
            "results": results
        },
        "metrics": metrics
    }
    
    # Save detailed results
    results_file = results_dir / f"{timestamp}_test_results.json"
    with open(results_file, "w") as f:
        json.dump(output, f, indent=2)
    print(f"\n✓ Results saved to: {results_file}")
    
    # Save comparison report (simpler view)
    comparison = []
    for r in results:
        comparison.append({
            "claim": r["claim"],
            "expected": r["expected"],
            "actual": r["actual"],
            "match": r["match"],
            "confidence": r["confidence"]
        })
    
    comparison_file = results_dir / f"{timestamp}_comparison.json"
    with open(comparison_file, "w") as f:
        json.dump(comparison, f, indent=2)
    print(f"✓ Comparison saved to: {comparison_file}")
    
    # Save summary report
    summary_file = results_dir / f"{timestamp}_summary.json"
    with open(summary_file, "w") as f:
        json.dump({
            "timestamp": timestamp,
            "accuracy": metrics["accuracy"],
            "total_tests": metrics["total_tests"],
            "correct": metrics["correct"],
            "by_category": metrics["by_category"],
            "by_verdict": metrics["by_verdict"]
        }, f, indent=2)
    print(f"✓ Summary saved to: {summary_file}")
    
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fact Checker Test Runner")
    parser.add_argument("--dataset", choices=["liar", "liar2", "fever"], default="liar",
                        help="Dataset to use (default: liar)")
    parser.add_argument("--start", type=int, default=0,
                        help="Start from this record number, 1-based (default: 1)")
    args = parser.parse_args()
    run_tests(dataset=args.dataset, start=args.start)
