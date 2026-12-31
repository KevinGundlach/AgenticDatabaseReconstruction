from collections import Counter
from pathlib import Path 

from matplotlib.figure import Figure
from matplotlib.ticker import PercentFormatter

from utils.ai.benchmark import CRA_ELEMENTS


def count_matching_evidence(matchings, group_elements=True):
    """Count the supported links citing each context field, regardless of agreement."""
    potential_fields = {"Avg Epit mV (SCE)", "Min Epit mV (SCE)", "Max Epit mV (SCE)"}
    counts = Counter()
    total_links = 0

    for observation in matchings:
        # A single observation can match several CRA rows. Candidates are excluded.
        for link in observation["matches"]:
            total_links += 1
            fields = {item["field"] for item in link["evidence"]}
            fields -= potential_fields

            # Count a link mentioning Cr, Ni and Mo only once under composition.
            if group_elements and fields.intersection(CRA_ELEMENTS):
                fields.difference_update(CRA_ELEMENTS)
                fields.add("Alloy composition")

            counts.update(fields)

    return counts, total_links


def plot_matching_evidence(counts, total_links):
    """Save a vector figure for LaTeX and a PNG preview."""
    labels = {
        "Test Solution": "Test solution",
        "Scan Rate mV/s": "Scan rate",
        "Test Temp C": "Test temperature",
        "Test Method": "Test method",
        "Microstructures": "Microstructure",
        "CL- [M]": "Chloride concentration",
    }
    fields, values = zip(*counts.most_common())
    percentages = [100 * count / total_links for count in values]

    figure = Figure(figsize=(7.1, 0.34 * len(fields) + 0.85), layout="constrained")
    ax = figure.subplots()
    ax.barh([labels.get(f, f) for f in fields], percentages, height=0.64, color="#286788")
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.xaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
    ax.set_xlabel(f"Share of supported links citing each field (n = {total_links:,})")
    ax.set_axisbelow(True)
    ax.grid(axis="x", color="#dce3e7", linewidth=0.7)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=6)

    for y, (count, pct) in enumerate(zip(values, percentages)):
        ax.text(1.09, y, f"{count:,}", transform=ax.get_yaxis_transform(),
                ha="right", va="center", fontsize=9)
        ax.text(1.22, y, f"({pct:.1f}%)", transform=ax.get_yaxis_transform(),
                ha="right", va="center", fontsize=9)

    output = Path("plots/matching_evidence")
    output.parent.mkdir(exist_ok=True)
    figure.savefig(output.with_suffix(".pdf"), bbox_inches="tight")
    figure.savefig(output.with_suffix(".png"), dpi=240, bbox_inches="tight")


def print_matching_evidence_figures(observation_matchings):

    print("==== Matching Evidence Figures (Codex) ====")
    print("  (See matching_evidence.png under /plots/)")
    
    counts, total_links = count_matching_evidence(observation_matchings)
    print("Number of supported links:", total_links)
    print("Context fields cited as matching evidence (one count per link)")
    
    for field, count in counts.most_common():
        print(f"    {field:<24} {count:4}  {100 * count / total_links:5.1f}%")
    
    if counts:
        plot_matching_evidence(counts, total_links)

    print()
