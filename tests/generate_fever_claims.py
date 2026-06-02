"""Generate fever_test_claims.json from the FEVER dataset"""
import json
from pathlib import Path
from datasets import load_dataset

LABEL_MAP = {
    "SUPPORTS": "TRUE",
    "REFUTES": "FALSE",
    "NOT ENOUGH INFO": "UNVERIFIABLE",
}


def create_test_claims_from_fever(num_samples: int = 1000):
    dataset = load_dataset("fever", "v1.0", trust_remote_code=True)
    samples = dataset["paper_test"].shuffle(seed=42).select(range(num_samples))

    test_claims = []
    for sample in samples:
        label = sample["label"]
        mapped = LABEL_MAP.get(label)
        if mapped is None:
            continue
        test_claims.append({
            "claim": sample["claim"],
            "expected": mapped,
            "category": "general",
            "metadata": {
                "original_label": label,
                "id": sample.get("id"),
            }
        })
    return test_claims


if __name__ == "__main__":
    claims = create_test_claims_from_fever(1000)
    print(f"Generated {len(claims)} test claims")
    for c in claims[:3]:
        print(f"  [{c['expected']}] {c['claim'][:80]}")

    output_file = Path(__file__).parent / "fever_test_claims.json"
    with open(output_file, "w") as f:
        json.dump(claims, f, indent=2)
    print(f"\n✓ Saved to {output_file}")
