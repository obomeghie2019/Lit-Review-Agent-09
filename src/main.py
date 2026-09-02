"""
Literature Review Agent — CLI
================================
Usage:
    python src/main.py sources.txt
    python src/main.py papers/*.pdf
    python src/main.py --type qes 10.1109/ACCESS.2020.1234567 https://arxiv.org/pdf/2301.00001.pdf

sources.txt (one source per line) can mix:
    local/path/to/paper.pdf
    https://arxiv.org/pdf/2301.00001.pdf
    10.1109/ACCESS.2020.1234567

--type accepts: slr, meta, scoping, mapping, critical, narrative, qes
(see src/review_types.py). Defaults to a generic review with no
methodology-specific slant.

This is a thin CLI wrapper around pipeline.run_pipeline — the same function
the FastAPI server (server.py) calls, so CLI and web runs behave identically.
"""
import sys
import os

from pipeline import run_pipeline
from review_types import REVIEW_TYPES


def load_sources(args: list[str]) -> list[str]:
    sources = []
    for arg in args:
        if arg.endswith(".txt") and os.path.isfile(arg):
            with open(arg) as f:
                sources.extend(line.strip() for line in f if line.strip() and not line.startswith("#"))
        else:
            sources.append(arg)
    return sources


def cli_progress(event, detail):
    if event == "resolving":
        print(f"Step 1/4: Resolving {detail['total']} source(s)...")
    elif event == "source_skipped":
        print(f"  [SKIP] {detail['source']} -> {detail['status']}: {detail['notes']}")
    elif event == "extracting":
        print(f"Step 2/4: Extracting text from {detail['total']} PDF(s)...")
    elif event == "analyzing":
        print(f"Step 3/4: Analyzing '{detail['source']}' ({detail['index']}/{detail['total']})...")
    elif event == "comparing":
        print(f"Step 4/4: Synthesizing comparison across {detail['total']} paper(s)...")
    elif event == "failed":
        print(detail["reason"])
    elif event == "done":
        print(f"\nDone. Report written to: {detail['out_path']}")
        print(f"Papers included: {detail['included']} / {detail['total']} sources given.")


def main():
    argv = sys.argv[1:]
    review_type = ""
    if argv and argv[0] == "--type":
        review_type = argv[1]
        argv = argv[2:]
        if review_type not in REVIEW_TYPES:
            print(f"Unknown review type '{review_type}'. Options: {', '.join(REVIEW_TYPES)}")
            sys.exit(1)

    if not argv:
        print(__doc__)
        sys.exit(1)

    sources = load_sources(argv)
    run_pipeline(sources, review_type=review_type, progress_cb=cli_progress)


if __name__ == "__main__":
    main()
