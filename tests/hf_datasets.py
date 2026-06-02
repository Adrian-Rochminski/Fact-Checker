from datasets import load_dataset

# LIAR dataset label mapping (0-5 numeric)
LABEL_MAP = {
    0: "FALSE",         # pants-fire
    1: "FALSE",         # false
    2: "PARTIALLY_TRUE", # barely-true
    3: "PARTIALLY_TRUE", # half-true
    4: "TRUE",          # mostly-true
    5: "TRUE",          # true
}

LABEL_NAMES = {
    0: "pants-fire",
    1: "false",
    2: "barely-true",
    3: "half-true",
    4: "mostly-true",
    5: "true",
}

CATEGORY_MAP = {
    "health-care": "health",
    "taxes": "politics",
    "education": "education",
    "elections": "politics",
    "economy": "economy",
    "immigration": "politics",
    "jobs": "economy",
    "energy": "environment",
    "environment": "environment",
    "foreign-policy": "politics",
    "state-budget": "economy",
    "candidate-biography": "politics",
    "federal-budget": "economy",
    "crime": "crime",
    "infrastructure": "politics",
    "transportation": "infrastructure",
    "civil-rights": "politics",
    "gun-control": "crime",
    "social-security": "politics",
    "abortion": "health",
    "terrorism": "security",
    "trade": "economy",
    "gender": "politics",
    "religion": "culture",
    "legislative": "politics",
    "executive": "politics",
    "state": "politics",
    None: "general",
}


def create_test_claims_from_liar(num_samples: int = 30):
    """Convert LIAR dataset to TEST_CLAIMS format for test_runner.py"""
    dataset = load_dataset("liar", trust_remote_code=True)
    
    # Take samples from train split
    samples = dataset["train"].shuffle(seed=42).select(range(num_samples))
    
    test_claims = []
    for sample in samples:
        label_int = sample["label"]
        
        claim_data = {
            "claim": sample["statement"],
            "expected": LABEL_MAP.get(label_int, "UNVERIFIABLE"),
            "category": CATEGORY_MAP.get(sample.get("topic"), "general"),
            "metadata": {
                "original_label": LABEL_NAMES.get(label_int, "unknown"),
                "speaker": sample.get("speaker", "unknown"),
                "context": sample.get("context", ""),
            }
        }
        test_claims.append(claim_data)
    
    return test_claims


if __name__ == "__main__":
    test_claims = create_test_claims_from_liar(1000)
    
    print(f"Generated {len(test_claims)} test claims\n")
    
    for i, claim in enumerate(test_claims[:5]):
        print(f"{i+1}. {claim['claim'][:80]}...")
        print(f"   Expected: {claim['expected']}, Category: {claim['category']}")
        print(f"   Original: {claim['metadata']['original_label']} by {claim['metadata']['speaker']}")
        print()
    
    # Save to file for use in test_runner.py
    import json
    from pathlib import Path
    
    output_file = Path(__file__).parent / "liar_test_claims.json"
    with open(output_file, "w") as f:
        json.dump(test_claims, f, indent=2)
    
    print(f"✓ Saved to {output_file}")
