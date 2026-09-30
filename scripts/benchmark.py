"""Reproducible token-savings benchmark for any project.

For a seeded random sample of functions/classes in the project:
  1. Turn the symbol name into a plain query ("load_config" -> "load config"),
     optionally with a typo, and run Token Saver's search on it.
  2. hit@1 / hit@3: did the right block come back first / in the top 3?
  3. Savings: tokens of the top-3 snippets Token Saver would hand Claude,
     versus tokens of the whole file Claude would otherwise read.

Caveat printed with every run: queries come from symbol names, which is the
easy case for name-based search. Treat hit rates as an upper bound.

Run:
    python scripts/benchmark.py path/to/project
    python scripts/benchmark.py path/to/project --queries 200 --typos --json out.json
"""

from __future__ import annotations

import argparse
import json
import logging
import random
import re
import statistics
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from claude_backend.backend import ClaudeContextManager  # noqa: E402
from claude_backend.search import smart_search            # noqa: E402
from claude_backend.tokenizer import count_tokens, has_bpe  # noqa: E402
from claude_backend.types import CodeBlock                # noqa: E402

TOP_K = 3
MIN_BLOCK_LINES = 3


def name_to_query(name: str) -> str:
    """load_config / loadConfig / LoadConfig -> 'load config'."""
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name.split(".")[-1])
    return " ".join(w for w in re.split(r"[_\s]+", spaced.lower()) if w)


def add_typo(query: str, rng: random.Random) -> str:
    """Swap two adjacent inner letters of the longest word."""
    words = query.split()
    i = max(range(len(words)), key=lambda k: len(words[k]))
    w = words[i]
    if len(w) >= 4:
        j = rng.randrange(1, len(w) - 2)
        words[i] = w[:j] + w[j + 1] + w[j] + w[j + 2:]
    return " ".join(words)


def is_target(block: CodeBlock, target: CodeBlock) -> bool:
    return block.name == target.name and block.file_path == target.file_path


def run(project: Path, n_queries: int, typos: bool, seed: int) -> dict:
    analysis = ClaudeContextManager().analyze(project)
    blocks = [
        b for b in analysis.blocks
        if b.end_line - b.start_line + 1 >= MIN_BLOCK_LINES and name_to_query(b.name)
    ]
    if not blocks:
        raise SystemExit(f"No functions/classes found in {project}")

    rng = random.Random(seed)
    sample = rng.sample(blocks, min(n_queries, len(blocks)))
    file_tokens: dict[str, int] = {}
    rows = []
    for target in sample:
        query = name_to_query(target.name)
        if typos:
            query = add_typo(query, rng)
        results = [b for _, b in smart_search(analysis.blocks, query, max_results=TOP_K)]

        path = str(target.file_path)
        if path not in file_tokens:
            text = (analysis.root / path).read_text(encoding="utf-8", errors="replace")
            file_tokens[path] = count_tokens(text)
        injected = sum(count_tokens(b.source) for b in results)
        full = file_tokens[path]
        rows.append({
            "query": query,
            "target": f"{path}::{target.name}",
            "hit_at_1": bool(results) and is_target(results[0], target),
            "hit_at_3": any(is_target(b, target) for b in results),
            "snippet_tokens": injected,
            "file_tokens": full,
            "reduction": 1 - injected / full if full else 0.0,
        })

    reductions = [r["reduction"] for r in rows]
    return {
        "project": project.name,
        "blocks_indexed": len(analysis.blocks),
        "queries": len(rows),
        "typos": typos,
        "seed": seed,
        "tokenizer": "tiktoken cl100k_base (approximates Claude)" if has_bpe()
                     else "character heuristic (install tiktoken for BPE counts)",
        "hit_at_1": sum(r["hit_at_1"] for r in rows) / len(rows),
        "hit_at_3": sum(r["hit_at_3"] for r in rows) / len(rows),
        "mean_reduction": statistics.mean(reductions),
        "median_reduction": statistics.median(reductions),
        "rows": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("project", type=Path)
    parser.add_argument("--queries", type=int, default=100)
    parser.add_argument("--typos", action="store_true", help="add one typo per query")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--json", type=Path, help="write full per-query results here")
    args = parser.parse_args()

    logging.basicConfig(level=logging.WARNING)
    report = run(args.project.resolve(), args.queries, args.typos, args.seed)

    print(f"Project:          {report['project']} ({report['blocks_indexed']} blocks indexed)")
    print(f"Queries:          {report['queries']} (seed {report['seed']}, typos={report['typos']})")
    print(f"Tokenizer:        {report['tokenizer']}")
    print(f"hit@1 / hit@3:    {report['hit_at_1']:.0%} / {report['hit_at_3']:.0%}")
    print(f"Token reduction:  mean {report['mean_reduction']:.0%}, "
          f"median {report['median_reduction']:.0%} (top-{TOP_K} snippets vs whole file)")
    print("Note: queries are built from symbol names (best case for search).")
    if args.json:
        args.json.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"Per-query results: {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
