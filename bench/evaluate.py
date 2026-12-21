"""Run every available system on the dataset and score it.

    python -m bench.evaluate --data data/latam-pii-v1.jsonl --out results/

A gold span counts as **hidden** only if the predicted spans cover all of it.
Masking ``12.345.`` of ``12.345.678-5`` still leaks the rest, so it counts as a miss.
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from collections import defaultdict
from pathlib import Path

from .systems import FACTORIES, Span


def covered(gold: dict, preds: list[Span]) -> bool:
    """True if the union of predictions covers every character of the gold span."""
    need = set(range(gold["start"], gold["end"]))
    for s, e, _ in preds:
        need -= set(range(s, e))
        if not need:
            return True
    return not need


def overlaps(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:
    return a_start < b_end and b_start < a_end


def score(docs: list[dict], preds_by_doc: list[list[Span]]) -> dict:
    by_kind: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    by_variant: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    by_keyword: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    by_country: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    neg_hit: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    preds_total = preds_on_gold = 0
    for doc, preds in zip(docs, preds_by_doc, strict=True):
        for g in doc["spans"]:
            hit = int(covered(g, preds))
            for table, key in (
                (by_kind, g["kind"]),
                (by_variant, g["variant"]),
                (by_keyword, "with keyword" if g["keyword"] else "without keyword"),
                (by_country, doc["country"]),
            ):
                table[key][0] += hit
                table[key][1] += 1
        for n in doc["negatives"]:
            hit = int(any(overlaps(n["start"], n["end"], s, e) for s, e, _ in preds))
            neg_hit[n["label"]][0] += hit
            neg_hit[n["label"]][1] += 1
        for s, e, _ in preds:
            preds_total += 1
            if any(overlaps(s, e, g["start"], g["end"]) for g in doc["spans"]):
                preds_on_gold += 1

    def rate(t: dict) -> dict:
        return {
            k: {"hidden": v[0], "total": v[1], "rate": round(v[0] / v[1], 4)} for k, v in sorted(t.items())
        }

    valid = by_variant.get("valid", [0, 0])
    gold_hidden = sum(v[0] for v in by_kind.values())
    gold_total = sum(v[1] for v in by_kind.values())
    negs = [sum(v[0] for v in neg_hit.values()), sum(v[1] for v in neg_hit.values())]
    return {
        "recall": round(gold_hidden / gold_total, 4),
        "recall_valid_only": round(valid[0] / valid[1], 4) if valid[1] else None,
        "precision": round(preds_on_gold / preds_total, 4) if preds_total else None,
        "false_alarms_per_1000_docs": round((preds_total - preds_on_gold) * 1000 / len(docs), 1),
        "negatives_flagged_rate": round(negs[0] / negs[1], 4),
        "by_kind": rate(by_kind),
        "by_variant": rate(by_variant),
        "by_keyword": rate(by_keyword),
        "by_country": rate(by_country),
        "negatives": rate(neg_hit),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/latam-pii-v1.jsonl")
    ap.add_argument("--out", default="results")
    ap.add_argument("--systems", default=",".join(FACTORIES))
    args = ap.parse_args()
    docs = [json.loads(line) for line in open(args.data, encoding="utf-8")]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    report = {
        "dataset": args.data,
        "documents": len(docs),
        "gold_spans": sum(len(d["spans"]) for d in docs),
        "negatives": sum(len(d["negatives"]) for d in docs),
        "python": platform.python_version(),
        "systems": {},
    }
    for name in args.systems.split(","):
        try:
            system = FACTORIES[name]()
        except ImportError as e:
            print(f"skip {name}: {e}", file=sys.stderr)
            continue
        t0 = time.perf_counter()
        preds = [system(d["text"], d["lang"]) for d in docs]
        elapsed = time.perf_counter() - t0
        result = score(docs, preds)
        result["version"] = getattr(system, "version", "")
        result["docs_per_second"] = round(len(docs) / elapsed, 1)
        report["systems"][name] = result
        print(
            f"{name:12} recall {result['recall']:.3f}  precision {result['precision']}  "
            f"negatives flagged {result['negatives_flagged_rate']:.3f}  {result['docs_per_second']} docs/s"
        )
    (out / "results.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", "utf-8")


if __name__ == "__main__":
    main()
