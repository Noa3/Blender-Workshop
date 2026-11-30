"""Verify or render the numbered citations used by workshop research documents.

The ledger is JSON: {"version": 1, "sources": [{"id": n, "url": "...",
"title": "", "accessed": "YYYY-MM-DD"}, ...]}. A document cites sources as
[1], [2][3], etc. Modes:
  verify DOC LEDGER [--strict]   cited ids exist; --strict also demands every
                                 ledger id is cited and every url is http(s)
  render LEDGER                  prints the "## Sources" markdown block
  merge LEDGER SOURCES.JSONL...  appends new URLs (objects with a url key),
                                 assigning fresh ids; never edits existing rows
Stdlib only; merge writes atomically and prints added/skipped counts.
"""
import argparse, json, re, sys
from pathlib import Path

CITE = re.compile(r"\[(\d{1,3})\]")


def load_ledger(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("version") != 1 or not isinstance(data.get("sources"), list):
        raise SystemExit("ledger needs {\"version\": 1, \"sources\": [...]}")
    ids = [row.get("id") for row in data["sources"]]
    if len(ids) != len(set(ids)) or any(not isinstance(i, int) for i in ids):
        raise SystemExit("ledger ids must be unique integers")
    return data


def verify(docs, ledger, strict):
    data = load_ledger(ledger)
    known = {row["id"]: row for row in data["sources"]}
    cited = {int(n) for doc in docs for n in CITE.findall(Path(doc).read_text(encoding="utf-8"))}
    missing = sorted(cited - set(known))
    problems = [f"documents cite unknown ids: {missing}" for missing in [missing] if missing]
    if strict:
        unused = sorted(set(known) - cited)
        if unused:
            problems.append(f"ledger ids never cited: {unused}")
        for row in data["sources"]:
            if not str(row.get("url", "")).startswith(("http://", "https://")):
                problems.append(f"id {row['id']} has no http(s) url")
    for problem in problems:
        print(problem, file=sys.stderr)
    print(f"citations {'OK' if not problems else 'FAILED'}: {len(cited)} cited, {len(known)} in ledger")
    return 1 if problems else 0


def render(ledger):
    data = load_ledger(ledger)
    lines = ["## Sources", ""]
    for row in sorted(data["sources"], key=lambda r: r["id"]):
        title = (row.get("title") or row["url"]).strip()
        lines.append(f"[{row['id']}] {title} <{row['url']}> (accessed {row.get('accessed', '?')})")
    return "\n".join(lines) + "\n"


def merge(ledger, jsonl_paths):
    data = load_ledger(ledger)
    by_url = {row["url"]: row["id"] for row in data["sources"]}
    added = skipped = 0
    for path in jsonl_paths:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            url = str(row.get("url", "")).strip()
            if not url.startswith(("http://", "https://")) or url in by_url:
                skipped += 1
                continue
            new_id = max((row["id"] for row in data["sources"]), default=0) + 1
            by_url[url] = new_id
            data["sources"].append({"id": new_id, "url": url,
                                    "title": str(row.get("title", "")),
                                    "accessed": str(row.get("date") or row.get("accessed") or "unknown")})
            added += 1
    target = Path(ledger)
    target.with_suffix(target.suffix + ".tmp").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    target.with_suffix(target.suffix + ".tmp").replace(target)
    print(json.dumps({"added": added, "skipped": skipped, "total": len(data["sources"])}))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="mode", required=True)
    check = actions.add_parser("verify")
    check.add_argument("docs", nargs="+", type=Path)
    check.add_argument("ledger", type=Path)
    check.add_argument("--strict", action="store_true")
    show = actions.add_parser("render")
    show.add_argument("ledger", type=Path)
    join = actions.add_parser("merge")
    join.add_argument("ledger", type=Path)
    join.add_argument("jsonl", nargs="+", type=Path)
    args = parser.parse_args()
    if args.mode == "verify":
        raise SystemExit(verify(args.docs, args.ledger, args.strict))
    if args.mode == "render":
        sys.stdout.write(render(args.ledger))
    else:
        raise SystemExit(merge(args.ledger, args.jsonl))


if __name__ == "__main__":
    main()
