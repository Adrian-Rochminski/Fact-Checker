from datasets import load_dataset
## LIAR FEVER
DATASETS = ['LIAR', 'FEVER']

chosen = DATASETS[0]

if chosen == 'LIAR':

    dataset = load_dataset("liar")

    LABEL_MAP = {
        "true":        "True",
        "mostly-true": "True",           # close enough
        "half-true":   "partially_true",
        "barely-true": "partially_true",
        "false":       "false",
        "pants-fire":  "false",          # extreme false
    }

    def remap(example):
        example["verdict"] = LABEL_MAP.get(example["label"], None)
        return example

    dataset = dataset.map(remap)

    # Drop rows with no mapping
    dataset = dataset.filter(lambda x: x["verdict"] is not None)

    print(dataset["train"][0])
    # {'statement': '...', 'label': 'half-true', 'verdict': 'partially_true', ...}
else:
    dataset = load_dataset("fever", "v1.0")

    LABEL_MAP = {
        "SUPPORTS":        "True",
        "REFUTES":         "false",
        "NOT ENOUGH INFO": "unverifiable",
    }

    def remap(example):
        example["verdict"] = LABEL_MAP.get(example["label"], None)
        return example

    dataset = dataset.map(remap)
    print(dataset["train"][0])