import argparse
import pandas as pd
from pathlib import Path

from src.validation.edge_rules import (
    find_self_loop_rows,
    find_duplicate_directed_edge_rows,
    find_missing_reverse_edge_rows,
    find_invalid_node_id_rows,
    remove_self_loops,
    deduplicate_directed_edges,
    deduplicate_canonical_undirected_edges,
)

from src.validation.report import (
    build_validation_summary,
    print_validation_report,
    save_validation_details,
)


RAW_FILE = Path("data/raw/ca-AstroPh.txt.gz")
VALIDATION_REPORT_DIR = Path("reports/validation")
DEFAULT_OUTPUT_FILE = Path("data/processed/cleaned_undirected_edges.csv")


def load_raw_edges(file_path: Path) -> pd.DataFrame:
    """Load raw edge records without modifying the source file."""

    edges = pd.read_csv(
        file_path,
        sep=r"\s+",
        comment="#",
        header=None,
        names=["source", "target"],
        dtype="string",
    )

    edges["source_row"] = edges.index

    return edges


def run_validation(
    edges: pd.DataFrame,
) -> dict[str, pd.DataFrame]:
    """Run validation rules and return their findings."""

    rule_results = {
        "self_loop": find_self_loop_rows(edges),
        "duplicate_directed_edge": (
            find_duplicate_directed_edge_rows(edges)
        ),
        "missing_reverse_edge": (
            find_missing_reverse_edge_rows(edges)
        ),
        "invalid_id_rows": find_invalid_node_id_rows(edges),
    }

    return rule_results


def report_validation(
    edges: pd.DataFrame,
    rule_results: dict[str, pd.DataFrame],
) -> None:
    """Build and save validation reports."""

    summary = build_validation_summary(
        rule_results=rule_results,
        total_records=len(edges),
    )

    print_validation_report(
        summary=summary,
        rule_results=rule_results,
        sample_size=10,
    )

    save_validation_details(
        summary=summary,
        rule_results=rule_results,
        output_dir=VALIDATION_REPORT_DIR,
    )


def run_cleaning_pipeline(
    edges: pd.DataFrame,
    invalid_id_findings: pd.DataFrame,
) -> pd.DataFrame:
    """Run cleaning stages and return final undirected edges."""

    # Stage 1: Exclude records with invalid node IDs
    invalid_row_ids = set(
        invalid_id_findings["source_row"]
    )

    valid_edges = edges.loc[
        ~edges["source_row"].isin(invalid_row_ids)
    ].copy()

    # Convert validated IDs to integer
    valid_edges[["source", "target"]] = (
        valid_edges[["source", "target"]]
        .astype("int64")
    )

    # Stage 2: Remove self-loops
    non_loop_edges, self_loop_findings = (
        remove_self_loops(valid_edges)
    )

    # Stage 3: Deduplicate directed edges
    unique_directed_edges, duplicate_directed_findings = (
        deduplicate_directed_edges(non_loop_edges)
    )

    # Stage 4: Check reverse-edge consistency
    missing_reverse_findings = (
        find_missing_reverse_edge_rows(
            unique_directed_edges
        )
    )

    # Stage 5 + 6:
    # Canonicalize undirected edges and deduplicate them
    unique_undirected_edges, duplicate_undirected_findings = (
        deduplicate_canonical_undirected_edges(
            unique_directed_edges
        )
    )

    print("\n===== CLEANING SUMMARY =====")
    print(f"Raw records: {len(edges)}")
    print(f"Valid ID records: {len(valid_edges)}")
    print(f"Self-loop findings: {len(self_loop_findings)}")
    print(
        "Duplicate directed findings:",
        len(duplicate_directed_findings),
    )
    print(
        "Invalid ID findings:",
        len(invalid_id_findings),
    )
    print(
        "Missing reverse findings:",
        len(missing_reverse_findings),
    )
    print(
        "Duplicate undirected findings:",
        len(duplicate_undirected_findings),
    )
    print(
        "Final undirected edges:",
        len(unique_undirected_edges),
    )

    return unique_undirected_edges


def main() -> None:
    """Entry point of the Small World Network Analytics project."""

    parser = argparse.ArgumentParser(
        description="Validate and clean a whitespace-separated edge-list dataset."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=RAW_FILE,
        help=f"Input edge-list file (.txt or .txt.gz); default: {RAW_FILE}",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_FILE,
        help=f"Path for the cleaned undirected edge list; default: {DEFAULT_OUTPUT_FILE}",
    )
    args = parser.parse_args()

    if not args.input.is_file():
        parser.error(
            f"Input file not found: {args.input}. "
            "Download CA-AstroPh or pass a valid path with --input."
        )

    raw_edges = load_raw_edges(args.input)

    # Validation
    rule_results = run_validation(raw_edges)

    report_validation(
        edges=raw_edges,
        rule_results=rule_results,
    )

    # Cleaning
    final_edges = run_cleaning_pipeline(
        edges=raw_edges,
        invalid_id_findings=rule_results["invalid_id_rows"],
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    final_edges[["source", "target"]].to_csv(args.output, index=False)

    print("\nPipeline completed.")
    print(f"Final graph edge count: {len(final_edges)}")
    print(f"Cleaned edge list saved to: {args.output.resolve()}")


if __name__ == "__main__":
    main()
