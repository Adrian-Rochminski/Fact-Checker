"""
Analyze test results from Fact-Checker
Generates statistics, confusion matrix, and plots
"""

import json
from pathlib import Path
from collections import defaultdict
from typing import Dict, List, Any
import matplotlib.pyplot as plt
import numpy as np

RESULTS_DIR = Path(__file__).parent.parent / "results"


def load_test_results() -> List[Dict[str, Any]]:
    """Load all TEST result files"""
    results = []
    for file in RESULTS_DIR.glob("*_TEST.json"):
        with open(file, "r") as f:
            data = json.load(f)
            data["filename"] = file.name
            results.append(data)
    return results


def extract_statistics(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Extract statistics from results"""
    stats = {
        "total_files": len(results),
        "total_statements": 0,
        "verdicts": defaultdict(int),
        "confidence_scores": [],
        "statements_per_file": [],
        "sources_per_statement": {"web": [], "trusted": []},
        "key_evidence_counts": [],
        "by_category": defaultdict(lambda: {"count": 0, "verdicts": defaultdict(int)}),
    }
    
    for result in results:
        statements = result.get("statements", [])
        stats["statements_per_file"].append(len(statements))
        
        for stmt in statements:
            stats["total_statements"] += 1
            
            verdict = stmt.get("verdict", "UNKNOWN")
            stats["verdicts"][verdict] += 1
            
            confidence = stmt.get("confidence", 0)
            stats["confidence_scores"].append(confidence)
            
            web_sources = stmt.get("web_sources", [])
            trusted_sources = stmt.get("trusted_sources", [])
            stats["sources_per_statement"]["web"].append(len(web_sources))
            stats["sources_per_statement"]["trusted"].append(len(trusted_sources))
            
            key_evidence = stmt.get("key_evidence", [])
            stats["key_evidence_counts"].append(len(key_evidence))
    
    return stats


def print_summary(stats: Dict[str, Any]):
    """Print summary statistics"""
    print("=" * 60)
    print("FACT-CHECKER TEST RESULTS SUMMARY")
    print("=" * 60)
    
    print(f"\n📁 Total test files analyzed: {stats['total_files']}")
    print(f"📝 Total statements checked: {stats['total_statements']}")
    print(f"📊 Avg statements per file: {np.mean(stats['statements_per_file']):.1f}")
    
    print("\n" + "-" * 40)
    print("VERDICT DISTRIBUTION")
    print("-" * 40)
    
    verdict_order = ["TRUE", "FALSE", "PARTIALLY_TRUE", "MISLEADING", "UNVERIFIABLE"]
    for verdict in verdict_order:
        count = stats["verdicts"].get(verdict, 0)
        pct = (count / stats["total_statements"] * 100) if stats["total_statements"] > 0 else 0
        bar = "█" * int(pct / 2)
        print(f"{verdict:15} {count:4} ({pct:5.1f}%) {bar}")
    
    # Other verdicts
    for verdict, count in stats["verdicts"].items():
        if verdict not in verdict_order:
            pct = (count / stats["total_statements"] * 100) if stats["total_statements"] > 0 else 0
            print(f"{verdict:15} {count:4} ({pct:5.1f}%)")
    
    print("\n" + "-" * 40)
    print("CONFIDENCE STATISTICS")
    print("-" * 40)
    
    conf = stats["confidence_scores"]
    print(f"Average confidence: {np.mean(conf):.2f}")
    print(f"Median confidence:  {np.median(conf):.2f}")
    print(f"Std deviation:      {np.std(conf):.2f}")
    print(f"Min confidence:     {min(conf):.2f}")
    print(f"Max confidence:     {max(conf):.2f}")
    
    print("\n" + "-" * 40)
    print("SOURCES STATISTICS")
    print("-" * 40)
    
    web = stats["sources_per_statement"]["web"]
    trusted = stats["sources_per_statement"]["trusted"]
    
    print(f"Web sources per statement:    avg={np.mean(web):.1f}, median={np.median(web):.1f}")
    print(f"Trusted sources per statement: avg={np.mean(trusted):.1f}, median={np.median(trusted):.1f}")
    print(f"Key evidence per statement:   avg={np.mean(stats['key_evidence_counts']):.1f}")


def plot_verdict_distribution(stats: Dict[str, Any], output_dir: Path):
    """Plot verdict distribution pie chart"""
    verdicts = stats["verdicts"]
    
    # Filter out zero counts and sort
    labels = []
    sizes = []
    for v in ["TRUE", "FALSE", "PARTIALLY_TRUE", "MISLEADING", "UNVERIFIABLE"]:
        if verdicts.get(v, 0) > 0:
            labels.append(v)
            sizes.append(verdicts[v])
    
    # Add other verdicts
    for v, c in verdicts.items():
        if v not in labels and c > 0:
            labels.append(v)
            sizes.append(c)
    
    colors = {
        "TRUE": "#2ecc71",
        "FALSE": "#e74c3c", 
        "PARTIALLY_TRUE": "#f39c12",
        "MISLEADING": "#9b59b6",
        "UNVERIFIABLE": "#95a5a6",
    }
    
    fig, ax = plt.subplots(figsize=(10, 8))
    wedges, texts, autotexts = ax.pie(
        sizes, 
        labels=labels, 
        autopct='%1.1f%%',
        colors=[colors.get(l, "#3498db") for l in labels],
        explode=[0.02] * len(labels)
    )
    
    ax.set_title("Verdict Distribution", fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(output_dir / "verdict_distribution.png", dpi=150)
    plt.close()
    print(f"✓ Saved verdict_distribution.png")


def plot_confidence_distribution(stats: Dict[str, Any], output_dir: Path):
    """Plot confidence distribution histogram"""
    conf = stats["confidence_scores"]
    
    fig, ax = plt.subplots(figsize=(10, 6))
    
    bins = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    ax.hist(conf, bins=bins, edgecolor='black', color='#3498db', alpha=0.7)
    
    ax.set_xlabel("Confidence Score", fontsize=12)
    ax.set_ylabel("Number of Statements", fontsize=12)
    ax.set_title("Confidence Score Distribution", fontsize=14, fontweight='bold')
    ax.axvline(np.mean(conf), color='red', linestyle='--', label=f'Mean: {np.mean(conf):.2f}')
    ax.axvline(np.median(conf), color='orange', linestyle='--', label=f'Median: {np.median(conf):.2f}')
    ax.legend()
    
    plt.tight_layout()
    plt.savefig(output_dir / "confidence_distribution.png", dpi=150)
    plt.close()
    print(f"✓ Saved confidence_distribution.png")


def plot_confidence_by_verdict(results: List[Dict[str, Any]], output_dir: Path):
    """Plot confidence by verdict type (box plot)"""
    verdict_confidence = defaultdict(list)
    
    for result in results:
        for stmt in result.get("statements", []):
            verdict = stmt.get("verdict", "UNKNOWN")
            confidence = stmt.get("confidence", 0)
            verdict_confidence[verdict].append(confidence)
    
    # Sort and filter
    order = ["TRUE", "FALSE", "PARTIALLY_TRUE", "MISLEADING", "UNVERIFIABLE"]
    data = []
    labels = []
    
    for v in order:
        if v in verdict_confidence and len(verdict_confidence[v]) > 0:
            data.append(verdict_confidence[v])
            labels.append(v)
    
    if not data:
        return
    
    fig, ax = plt.subplots(figsize=(10, 6))
    
    bp = ax.boxplot(data, labels=labels, patch_artist=True)
    
    colors = ["#2ecc71", "#e74c3c", "#f39c12", "#9b59b6", "#95a5a6"]
    for patch, color in zip(bp['boxes'], colors[:len(data)]):
        patch.set_facecolor(color)
        patch.set_alpha(0.7)
    
    ax.set_xlabel("Verdict", fontsize=12)
    ax.set_ylabel("Confidence Score", fontsize=12)
    ax.set_title("Confidence by Verdict Type", fontsize=14, fontweight='bold')
    ax.set_ylim(0, 1.05)
    
    plt.tight_layout()
    plt.savefig(output_dir / "confidence_by_verdict.png", dpi=150)
    plt.close()
    print(f"✓ Saved confidence_by_verdict.png")


def plot_sources_analysis(stats: Dict[str, Any], output_dir: Path):
    """Plot sources analysis"""
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    
    # Web sources
    web = stats["sources_per_statement"]["web"]
    axes[0].hist(web, bins=range(0, max(web) + 2), edgecolor='black', color='#3498db', alpha=0.7)
    axes[0].set_xlabel("Number of Web Sources")
    axes[0].set_ylabel("Number of Statements")
    axes[0].set_title("Web Sources per Statement")
    axes[0].axvline(np.mean(web), color='red', linestyle='--', label=f'Mean: {np.mean(web):.1f}')
    axes[0].legend()
    
    # Trusted sources
    trusted = stats["sources_per_statement"]["trusted"]
    axes[1].hist(trusted, bins=range(0, max(trusted) + 2) if trusted else [0, 1], 
                 edgecolor='black', color='#2ecc71', alpha=0.7)
    axes[1].set_xlabel("Number of Trusted Sources")
    axes[1].set_ylabel("Number of Statements")
    axes[1].set_title("Trusted Sources per Statement")
    if trusted:
        axes[1].axvline(np.mean(trusted), color='red', linestyle='--', label=f'Mean: {np.mean(trusted):.1f}')
        axes[1].legend()
    
    plt.tight_layout()
    plt.savefig(output_dir / "sources_analysis.png", dpi=150)
    plt.close()
    print(f"✓ Saved sources_analysis.png")


def plot_verdict_timeline(results: List[Dict[str, Any]], output_dir: Path):
    """Plot verdict distribution over time"""
    from datetime import datetime
    
    # Extract timestamps and verdicts
    timeline_data = []
    for result in results:
        timestamp_str = result.get("timestamp", "")
        try:
            ts = datetime.fromisoformat(timestamp_str)
            for stmt in result.get("statements", []):
                timeline_data.append({
                    "time": ts,
                    "verdict": stmt.get("verdict", "UNKNOWN")
                })
        except:
            continue
    
    if not timeline_data:
        return
    
    # Sort by time
    timeline_data.sort(key=lambda x: x["time"])
    
    # Group by hour
    from collections import Counter
    hourly_verdicts = defaultdict(Counter)
    
    for item in timeline_data:
        hour_key = item["time"].strftime("%Y-%m-%d %H:00")
        hourly_verdicts[hour_key][item["verdict"]] += 1
    
    # Plot stacked bar
    hours = sorted(hourly_verdicts.keys())
    verdict_types = ["TRUE", "FALSE", "PARTIALLY_TRUE", "MISLEADING", "UNVERIFIABLE"]
    
    fig, ax = plt.subplots(figsize=(14, 6))
    
    bottom = np.zeros(len(hours))
    colors = {
        "TRUE": "#2ecc71",
        "FALSE": "#e74c3c",
        "PARTIALLY_TRUE": "#f39c12",
        "MISLEADING": "#9b59b6",
        "UNVERIFIABLE": "#95a5a6",
    }
    
    for verdict in verdict_types:
        counts = [hourly_verdicts[h][verdict] for h in hours]
        ax.bar(hours, counts, bottom=bottom, label=verdict, color=colors.get(verdict, "#3498db"))
        bottom += counts
    
    ax.set_xlabel("Time (Hour)", fontsize=12)
    ax.set_ylabel("Number of Statements", fontsize=12)
    ax.set_title("Verdict Distribution Over Time", fontsize=14, fontweight='bold')
    ax.legend(loc='upper right')
    
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.savefig(output_dir / "verdict_timeline.png", dpi=150)
    plt.close()
    print(f"✓ Saved verdict_timeline.png")


def create_summary_report(results: List[Dict[str, Any]], stats: Dict[str, Any], output_dir: Path):
    """Create JSON summary report"""
    report = {
        "summary": {
            "total_test_files": stats["total_files"],
            "total_statements": stats["total_statements"],
            "verdict_distribution": dict(stats["verdicts"]),
            "confidence": {
                "mean": round(np.mean(stats["confidence_scores"]), 3),
                "median": round(np.median(stats["confidence_scores"]), 3),
                "std": round(np.std(stats["confidence_scores"]), 3),
            },
            "sources": {
                "avg_web_sources": round(np.mean(stats["sources_per_statement"]["web"]), 2),
                "avg_trusted_sources": round(np.mean(stats["sources_per_statement"]["trusted"]), 2),
            }
        },
        "verdict_breakdown": []
    }
    
    # Detailed breakdown by verdict
    for verdict in ["TRUE", "FALSE", "PARTIALLY_TRUE", "MISLEADING", "UNVERIFIABLE"]:
        count = stats["verdicts"].get(verdict, 0)
        if count > 0:
            # Get confidence stats for this verdict
            verdict_confs = []
            for result in results:
                for stmt in result.get("statements", []):
                    if stmt.get("verdict") == verdict:
                        verdict_confs.append(stmt.get("confidence", 0))
            
            report["verdict_breakdown"].append({
                "verdict": verdict,
                "count": count,
                "percentage": round(count / stats["total_statements"] * 100, 1),
                "avg_confidence": round(np.mean(verdict_confs), 3) if verdict_confs else 0,
            })
    
    output_file = output_dir / "analysis_summary.json"
    with open(output_file, "w") as f:
        json.dump(report, f, indent=2)
    
    print(f"✓ Saved analysis_summary.json")


def main():
    print("Loading test results...")
    results = load_test_results()
    
    if not results:
        print("No test results found!")
        return
    
    print(f"Found {len(results)} test result files\n")
    
    stats = extract_statistics(results)
    
    print_summary(stats)
    
    print("\n" + "=" * 60)
    print("GENERATING PLOTS")
    print("=" * 60)
    
    output_dir = RESULTS_DIR
    plot_verdict_distribution(stats, output_dir)
    plot_confidence_distribution(stats, output_dir)
    plot_confidence_by_verdict(results, output_dir)
    plot_sources_analysis(stats, output_dir)
    plot_verdict_timeline(results, output_dir)
    
    create_summary_report(results, stats, output_dir)
    
    print("\n" + "=" * 60)
    print(f"✓ All outputs saved to {output_dir}")
    print("=" * 60)


if __name__ == "__main__":
    main()
