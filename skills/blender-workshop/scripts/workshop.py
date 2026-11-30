"""Look up a Blender field card or production subject. Standard library only; read-only."""
import argparse
import csv
from dataclasses import dataclass
import json
from pathlib import Path, PureWindowsPath
import re
import unicodedata


ROOT = Path(__file__).resolve().parents[1]
MANUAL = "Give the user one action and what to look for. Status: untested. Do not claim you ran Blender."
MODES = {
    "manual": MANUAL,
    "inspect": "Stay read-only. Describe only evidence you can actually inspect; otherwise report untested.",
    "edit": "Inspect first. Use an authorized copy, change one thing, then reopen or test the output. No evidence means untested.",
}


QUICK = ROOT / "references/quick"
SECTION_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
ANCHOR = re.compile(r'^<a (?:name|id)="([a-z0-9-]+)"></a>[ \t]*$')
HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+?)\s*#*\s*$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
DEFAULT_BUDGET = 2400  # characters, not a provider-specific token estimate
FACETS = {
    "style": ("anime-90s", "anime-2000s", "modern-cel", "arcsys", "manga-ink", "koikatsu", "measured-cel", "soft-vrm", "semi-real", "realistic", "ps1", "ps2"),
    "profile": ("prototype", "production", "high-quality", "cinematic", "aaa-game", "maximum-quality"),
    "target": ("blender", "godot", "unity", "game", "film", "web"),
    "engine": ("eevee", "cycles", "workbench", "compatibility", "forward-plus", "mobile", "urp", "hdrp"),
}
FACET_ALIASES = {
    "90er-anime": "anime-90s", "90s-anime": "anime-90s", "90s-cel": "anime-90s",
    "realistisch": "realistic", "realismus": "realistic", "koikatsu-inspired": "koikatsu",
    "modern-game-cel": "modern-cel", "eevee-next": "eevee", "godot-4": "godot",
    "gl-compatibility": "compatibility", "forward": "forward-plus",
    "2000er-anime": "anime-2000s", "2000s-anime": "anime-2000s",
    "early-2000s-anime": "anime-2000s", "digital-anime": "anime-2000s",
    "guilty-gear": "arcsys", "arc-system-works": "arcsys", "arc-system": "arcsys",
    "arcsys-style": "arcsys", "manga": "manga-ink", "screentone": "manga-ink",
    "halftone": "manga-ink", "genshin": "modern-cel", "honkai": "modern-cel",
}
RUNTIME_TARGET = {
    "compatibility": "godot", "forward-plus": "godot", "mobile": "godot",
    "urp": "unity", "hdrp": "unity",
}


def tokens(value):
    plain = unicodedata.normalize("NFKD", value.casefold())
    return tuple(re.findall(r"[^\W_]+", "".join(c for c in plain if not unicodedata.combining(c))))


def load_catalog():
    return json.loads((QUICK / "catalog.json").read_text(encoding="utf-8"))


def version(value):
    if not re.fullmatch(r"[0-9]{1,3}\.[0-9]{1,3}(?:\.[0-9]{1,3})?", value):
        raise ValueError("Expected a Blender version such as 4.5 or 5.3.0.")
    return tuple(map(int, (value + '.0' * (2 - value.count('.'))).split('.')))


def budget_chars(raw):
    size = int(raw)
    if not 100 <= size <= 12_000:
        raise argparse.ArgumentTypeError("use a soft budget between 100 and 12000 characters")
    return size


def identifier(key):
    if not SECTION_ID.fullmatch(key):
        raise argparse.ArgumentTypeError("expected a section ID, not a file path")
    return key


def facet_key(value):
    key = '-'.join(tokens(value))
    return FACET_ALIASES.get(key, key)


def facet_filters(args):
    filters = {}
    for name, values in FACETS.items():
        if value := getattr(args, name, None):
            key = facet_key(value)
            if key not in values:
                raise ValueError(f"Unknown {name} '{value}'. Choose {', '.join(values)}.")
            filters[name] = key
    if runtime := RUNTIME_TARGET.get(filters.get('engine', '')):
        target = filters.get('target')
        if target not in (None, 'game', runtime):
            raise ValueError(f"Incompatible lookup: {filters['engine']} is a {runtime} engine, not {target}.")
        filters['target'] = runtime
    return filters


def compatible(entry, filters, blender):
    for key, value in filters.items():
        allowed = entry.get(key)
        if allowed and value not in allowed:
            if key == "target" and value == "game" and set(allowed) & {"godot", "unity"}:
                continue
            return False
    return blender is None or (
        ("min_blender" not in entry or version(entry["min_blender"]) <= blender)
        and ("before_blender" not in entry or blender < version(entry["before_blender"]))
    )


def filter_hint(filters):
    if 'profile' in filters:
        return f"Check the '{filters['profile']}' delivery profile and the other filters."
    return "Check the target, engine or version."


def aliases_score(query, key, aliases, symptoms=()):
    """Rank phrases first; allow specific symptom words in either order."""
    covered = set()
    longest = 0
    exact = False
    for alias in (key, *aliases):
        term = tokens(alias)
        exact |= query == term
        for i in range(len(query) - len(term) + 1):
            if term and query[i:i + len(term)] == term:
                longest = max(longest, len(term))
                covered.update(range(i, i + len(term)))
    query_words = set(query)
    for symptom in symptoms:
        words = set(tokens(symptom))
        if words and words <= query_words:
            longest = max(longest, len(words))
            covered.update(i for i, word in enumerate(query) if word in words)
    if longest:
        return (query == tokens(key), exact, longest, len(covered))
    return None


def entry_title(key, entry):
    if 'anchor' not in entry:
        path = QUICK / (key + '.md')
        if path.is_file():
            with path.open(encoding='utf-8') as handle:
                if heading := HEADING.match(handle.readline().strip()):
                    return (heading[2],)
    return ()


@dataclass
class Section:
    key: str
    path: Path
    anchor: str
    lines: list
    start: int
    end: int
    children: list

    def visible_lines(self, end, seen):
        start = self.start
        for child in self.children if seen else ():
            if child.start >= end:
                break
            yield from self.lines[start:child.start]
            if child.key not in seen:
                yield from child.visible_lines(min(end, child.end), seen)
            start = child.end
        yield from self.lines[start:end]

    def text(self, end, seen=()):
        return '\n'.join(line for line in self.visible_lines(end, seen) if not ANCHOR.fullmatch(line)).strip()


FULL_FOLDER = 'Install the full skill folder for the missing sections.'
LOCAL_MD_LINK = re.compile(r'\[([^\]\n]+)\]\((?:([\w./-]+\.md)(?:#([\w-]+))?|#([\w-]+))\)')


def reference_sections(linked=None):
    """Index explicit anchors and legacy subheadings. Ignore Markdown headings in fences."""
    for path in sorted((ROOT / 'references').rglob('*.md')):
        if path.parent == QUICK:
            continue
        markdown = path.read_text(encoding='utf-8')
        if linked is not None:
            linked.update((m[3], path.parent / m[2]) for m in LOCAL_MD_LINK.finditer(markdown) if m[3])
        lines = markdown.splitlines()
        fence = None
        stack = []
        sections = []
        used = set()
        pending = None
        for line_no, line in enumerate(lines):
            marker = FENCE.match(line)
            if fence:
                if marker and marker[1].startswith(fence) and not marker[2].strip():
                    fence = None
                continue
            if marker:
                fence, pending = marker[1], None
                continue
            if match := ANCHOR.fullmatch(line):
                pending = line_no, match[1]
                continue
            if heading := HEADING.match(line):
                depth = len(heading[1])
                boundary = pending[0] if pending else line_no
                while stack and stack[-1][0] >= depth:
                    stack.pop()[1].end = boundary
                if pending or stack:
                    anchor = pending[1] if pending else stack[-1][1].anchor
                    key = anchor if pending else anchor + '-' + '-'.join(tokens(heading[2]))
                    if not SECTION_ID.fullmatch(key):
                        key = anchor + '-detail'
                    suffix = 2
                    unique = key
                    while unique in used:
                        unique = f"{key}-{suffix}"
                        suffix += 1
                    used.add(unique)
                    section = Section(unique, path, anchor, lines, line_no, len(lines), [])
                    if stack:
                        stack[-1][1].children.append(section)
                    stack.append((depth, section))
                    sections.append(section)
                pending = None
            elif line.strip():
                pending = None
        yield from sections


class SectionIndex:
    """One lookup's installed bodies, canonical IDs and catalog-only promises."""

    def __init__(self, catalog):
        self.catalog = catalog
        self.subjects = load_subjects()
        self.aliases = {row['id']: row['chapter'].split('#', 1)[1] for row in self.subjects}
        linked = set()
        self.sections = {section.key: section for section in reference_sections(linked)}
        self.quick = {path.stem: path for path in QUICK.glob('*.md') if path.is_file()}
        self.known = set(catalog) | self.aliases.keys() | set(self.aliases.values())
        self.known.update(anchor for anchor, path in linked if anchor not in self.sections
                          and path.resolve().is_relative_to(ROOT) and not path.is_file())
        for key, entry in catalog.items():
            self.known.add(entry.get('anchor', key))
            self.known.update(entry.get('related', ()))

    def canonical(self, key):
        if key in self.catalog:
            if 'anchor' not in self.catalog[key]:
                return key  # quick Markdown has its own body
            key = self.catalog[key]['anchor']
        return self.aliases.get(key, key)

    def available(self, key):
        if key in self.catalog and 'anchor' not in self.catalog[key]:
            return key in self.quick
        return self.canonical(key) in self.sections

    def require(self, key, *, known_only=False):
        if not self.available(key):
            if key in self.known:
                raise ValueError(f'Section not installed: {key}. {FULL_FOLDER}')
            if not known_only:
                raise ValueError(f"Unknown section: {key}. Use 'find' for a focused entry.")

    def incompatible_ids(self, filters, blender):
        # A shared body remains usable if a compatible catalog alias targets it.
        allowed, blocked = set(), set()
        for key, entry in self.catalog.items():
            (allowed if compatible(entry, filters, blender) else blocked).add(self.canonical(key))
        return blocked - allowed

    def installed_links(self, path, body, seen):
        def resolve(match):
            dest = (path.parent / match[2]).resolve() if match[2] else path
            fragment = match[3] or match[4]
            target = fragment or (dest.stem if dest.parent == QUICK else None)
            if target and self.canonical(target) in seen:
                return match[1]
            section = self.sections.get(fragment)
            if (dest.is_relative_to(ROOT) and dest.is_file()
                    and (fragment not in self.known or (section and section.path == dest))):
                return match[0]
            return match[1] + ' (not installed)'

        return LOCAL_MD_LINK.sub(resolve, body)

    def body(self, key, budget, seen=()):
        self.require(key)
        if key in self.catalog and 'anchor' not in self.catalog[key]:
            path = self.quick[key]
            body = self.installed_links(path, path.read_text(encoding='utf-8').strip(), seen)
            return path.relative_to(ROOT).as_posix(), body, []
        section = self.sections[self.canonical(key)]
        source = f"{section.path.relative_to(ROOT).as_posix()}#{section.anchor}"
        body = section.text(section.end, seen)
        children = []
        if section.children and len(body) > budget:
            body = section.text(section.children[0].start)
            children = [child.key for child in section.children if child.key not in seen]
        return source, self.installed_links(section.path, body, seen), children

    def next_ids(self, ids, seen, filters, blender):
        omitted = set(seen)
        result = []
        missing = False
        for key in ids:
            target = self.canonical(key)
            if target not in omitted and compatible(self.catalog.get(key, {}), filters, blender):
                omitted.add(target)
                if self.available(key):
                    result.append(key)
                else:
                    missing = True
        return result, missing


def section_body(key, catalog, budget):
    return SectionIndex(catalog).body(key, budget)


def section_command(key, args, filters):
    # Only validated IDs, positive integers and normalized facet values enter the cursor.
    seen = ''.join(f' --seen {item}' for item in dict.fromkeys(args.seen))
    facets = ''.join(f' --{flag} {value}' for flag, value in filters.items())
    blender = f' --blender {args.blender}' if args.blender else ''
    return f'python3 scripts/workshop.py section {key} --budget {args.budget}{facets}{blender}{seen}'


def format_entry(header, body, related, budget, *, page=1, more='', missing=False):
    """Page whole IDs; only the first page carries the (indivisible) recipe."""
    label = '\n\nNext IDs (only if needed): '
    output = header + ('\n\n' + body if body else '')
    if missing:
        output += '\n\n' + FULL_FOLDER
    start = 0
    number = 1
    while True:
        footer = more.format(page=number + 1)
        size = len(output) + len(label) + 1  # CLI's trailing newline
        end = start
        while end < len(related):
            size += len(related[end]) + (2 if end > start else 0)
            reserve = len(footer) if end + 1 < len(related) else 0
            if end > start and size + reserve > budget:
                break
            end += 1  # always allow one whole ID, even after a long atomic lead
        if number == page:
            if end > start:
                output += label + ', '.join(related[start:end])
            return output + (footer if end < len(related) else '')
        if end == len(related):
            raise ValueError(f'No page {page}; the last page is {number}.')
        number += 1
        start = end
        output = header.partition(' | ')[0]


def find_text(args):
    query = tokens(' '.join(args.words))
    filters = facet_filters(args)
    blender = version(args.blender) if args.blender else None
    catalog = load_catalog()
    ranked = []
    incompatible = False
    for key, entry in catalog.items():
        aliases = (*entry.get('terms', ()), *entry_title(key, entry))
        score = aliases_score(query, key, aliases, entry.get('symptoms', ()))
        if not score:
            continue
        if not compatible(entry, filters, blender):
            incompatible = True
            continue
        specificity = sum(value in entry.get(facet, ()) for facet, value in filters.items())
        exact_id, exact_phrase, longest, coverage = score
        diagnosis = entry.get('diagnostic', False) and longest >= 2
        release = version(entry.get('min_blender', '0.0')) if blender else (0, 0, 0)
        ranked.append(((exact_id, exact_phrase, diagnosis, longest, coverage, specificity,
                        release, entry.get('prefer', 0)), key))
    if not ranked:
        if incompatible:
            raise ValueError(f"No compatible focused entry for those filters. {filter_hint(filters)}")
        index = SectionIndex(catalog)
        if not filters and blender is None:
            row = next((r for r in index.subjects if query == tokens(r['id'])), None)
            if row:
                anchor = index.canonical(row['id'])
                if anchor in map(index.canonical, args.seen):
                    return f"Already read: {row['id']}."
                next_step = f'Next ID: {anchor}' if index.available(anchor) else FULL_FOLDER
                return f"Subject: {row['title']}\nCheck now: {row['check']}\n{next_step}"
        index.require(' '.join(args.words), known_only=True)
        raise ValueError("No focused entry. Try a shorter symptom, 'subject <term>', or a route card.")
    _, key = max(ranked)
    index = SectionIndex(catalog)
    index.require(' '.join(args.words), known_only=True)
    missing_best = not index.available(key)
    if missing_best:
        _, key = max((item for item in ranked if index.available(item[1])), default=(None, key))
        index.require(key)  # no matching body in this installation
    entry = catalog[key]
    seen = set(map(index.canonical, args.seen))
    target = index.canonical(key)
    skip = seen | index.incompatible_ids(filters, blender)
    _, body, continuations = ('', '', []) if target in seen else index.body(key, args.budget, skip)
    related, missing = index.next_ids([*entry.get('related', ()), *continuations], skip | {target}, filters, blender)
    missing = missing or missing_best
    if target in seen:
        return format_entry(f'Already read: {key}.', '', related, args.budget, missing=missing)
    more = '\nBrowse full index: ' + section_command(key, args, filters) if continuations else ''
    return format_entry(f"Section: {key} | Route: {entry['route']}", body, related, args.budget,
                        more=more, missing=missing)


def section_text(args):
    key = args.id
    if args.page < 1:
        raise ValueError('Use a page number of 1 or greater.')
    filters = facet_filters(args)
    blender = version(args.blender) if args.blender else None
    catalog = load_catalog()
    index = SectionIndex(catalog)
    seen = set(map(index.canonical, args.seen))
    target = index.canonical(key)
    incompatible = index.incompatible_ids(filters, blender)
    if target in incompatible or not compatible(catalog.get(key, {}), filters, blender):
        raise ValueError(f"No compatible section: {key}. {filter_hint(filters)}")
    if target in seen:
        index.require(key)
        return f"Already read: {key}. Omit --seen to reload it."
    skip = seen | incompatible
    source, body, continuations = index.body(key, args.budget, skip)
    ids, missing = index.next_ids([*catalog.get(key, {}).get('related', ()), *continuations],
                                 skip | {target}, filters, blender)
    more = '\nNext page: ' + section_command(key, args, filters) + ' --page {page}'
    return format_entry(f"Section: {key} | Source: {source}", body, ids, args.budget,
                        page=args.page, more=more, missing=missing)


def style_text(args):
    catalog = load_catalog()
    for key, entry in catalog.items():
        card = entry.get('style_card', {})
        if card.get('id') == args.style:
            break
    else:
        raise ValueError(f'No style card installed for {args.style}. {FULL_FOLDER}')

    index = SectionIndex(catalog)
    seen = set(map(index.canonical, args.seen))
    if args.style in map(facet_key, args.seen) or index.canonical(key) in seen:
        return f'Already read: {args.style}. Omit --seen to reload it.'
    related, missing = index.next_ids([key, *entry.get('related', ())], seen, {'style': args.style}, None)
    lines = [f'- {decision}' for decision in card['decisions']]
    lines.append(f"Check: {card['check']}")
    return format_entry(f"Style: {args.style} — {card['identity']}", '\n'.join(lines),
                        related, DEFAULT_BUDGET, missing=missing)


def load_cards():
    data = json.loads((ROOT / "assets" / "route-cards.json").read_text(encoding="utf-8"))
    return {card["id"]: card for card in data["cards"]}


def load_subjects():
    with (ROOT / "assets/production-subjects.tsv").open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def subject_text(terms):
    """Require all query words in one title/alias record; do not guess a topic."""
    rows = load_subjects()
    if not terms:
        return "\n".join(f"{row['id']}: {row['title']}" for row in rows)
    query = set(tokens(" ".join(terms)))
    exact = [row for row in rows if ' '.join(terms).casefold() == row['id']]
    matches = exact or [r for r in rows if query and query <= set(tokens(r['title'] + ' ' + r['aliases']))]
    if not matches:
        raise ValueError("No subject match. Run 'subject' without a query for the index.")
    return "\n\n".join(f"{r['title']}\nRead: references/{r['chapter']}\nCheck: {r['check']}" for r in matches)


def card_text(card, mode="manual", rule=MANUAL):
    lines = [f"Route: {card['id']} — {card['title']}", f"Mode: {mode}. {rule}",
             "Choose when: " + card["choose_when"], "Work one step at a time:"]
    lines.extend(f"{n}. {step}" for n, step in enumerate(card["actions"], 1))
    lines.extend(["Check: " + card["check"], "If it fails: " + card["if_failed"],
                  "Without tools: " + card["without_tools"], "Example: " + card["example"],
                  "Further reading (optional): " + card["read_more"]])
    return "\n".join(lines)


def first_step(card):
    return (f"Route: {card['id']}\nNext: {card['actions'][0]}\n"
            f"Look for: {card['first_check']}\nStatus: untested (instructions only).")


def check_handoff(path, cards):
    record = json.loads(path.read_text(encoding="utf-8"))
    fields = {"route", "mode", "status", "observation", "evidence", "next_step"}
    if not isinstance(record, dict) or set(record) != fields:
        raise ValueError("required fields: " + ", ".join(sorted(fields)))
    for key in fields - {"evidence"}:
        if not isinstance(record[key], str) or not record[key].strip():
            raise ValueError(f"{key} must be nonempty text")
    if record["route"] not in cards or record["mode"] not in MODES:
        raise ValueError("unknown route or mode")
    if record["status"] not in ("observed", "untested", "blocked"):
        raise ValueError("status must be observed, untested or blocked")
    evidence = record["evidence"]
    if not isinstance(evidence, list) or not all(isinstance(p, str) and p.strip() for p in evidence):
        raise ValueError("evidence must be a list of relative file names")
    if record["status"] == "observed" and (record["mode"] == "manual" or not evidence):
        raise ValueError("observed requires inspect/edit mode and a real evidence file")
    base = path.resolve().parent
    for name in evidence:
        rel = Path(name)
        if rel.is_absolute() or PureWindowsPath(name).drive or "\\" in name or ".." in rel.parts:
            raise ValueError("use a local relative path inside the handoff folder")
        target = (base / rel).resolve()
        if not target.is_relative_to(base) or not target.is_file() or target.stat().st_size == 0:
            raise ValueError(f"missing, empty or external evidence: {name}")
    return f"Handoff structure and evidence paths accepted ({record['status']}); not a Blender verification."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="command", required=True)
    cards = load_cards()
    actions.add_parser("list", help="list route IDs and when to choose them")
    subject = actions.add_parser("subject", help="find a production recipe and its acceptance check; omit words to list subjects")
    subject.add_argument("words", nargs="*")
    find = actions.add_parser("find", help="find an action and check for a brief or symptom; --profile sets the delivery budget")
    find.add_argument("words", nargs="+")
    style = actions.add_parser("style", help="show one visual style, its decisions and acceptance check")
    style.add_argument("style", type=facet_key, choices=FACETS["style"])
    section = actions.add_parser("section", help="read a section by stable ID")
    section.add_argument("id", type=identifier)
    section.add_argument("--page", type=int, default=1, help="continuation IDs page (starts at 1)")
    for lookup in (find, section):
        for key, values in FACETS.items():
            lookup.add_argument(f"--{key}", help=", ".join(values))
        lookup.add_argument("--blender", help="Blender release, e.g. 4.5, 4.5.9 or 5.3")
        lookup.add_argument("--budget", type=budget_chars, default=DEFAULT_BUDGET,
                            help=f"soft character budget (default: {DEFAULT_BUDGET})")
    for lookup in (find, section, style):
        lookup.add_argument("--seen", type=identifier, action="append", default=[],
                            help="entry already read for this task; may be repeated")
    step = actions.add_parser("step", help="give one action and an immediate check without invoking a model")
    step.add_argument("route", choices=cards)
    card = actions.add_parser("card", help="print one copyable card")
    card.add_argument("route", choices=cards)
    card.add_argument("--mode", choices=MODES, default="manual")
    card.add_argument("--json", action="store_true", help="output structured data instead of text")
    check = actions.add_parser("check", help="check a handoff record and local evidence paths, not scene quality")
    check.add_argument("report", type=Path)
    args = parser.parse_args()
    if args.command == "list":
        print("\n".join(f"{key}: {item['choose_when']}" for key, item in cards.items()))
    elif args.command in ("subject", "find", "section", "style"):
        try:
            if args.command == "subject":
                print(subject_text(args.words))
            elif args.command == "find":
                print(find_text(args))
            elif args.command == "style":
                print(style_text(args))
            else:
                print(section_text(args))
        except (ValueError, OSError) as exc:
            parser.exit(2, f"{exc}\n")
    elif args.command == "step":
        print(first_step(cards[args.route]))
    elif args.command == "check":
        try:
            print(check_handoff(args.report, cards))
        except (ValueError, OSError, RuntimeError) as exc:
            parser.exit(2, f"Invalid handoff: {exc}\n")
    elif args.json:
        print(json.dumps({"schema_version": 1, "mode": args.mode, "instruction": MODES[args.mode],
                          "card": cards[args.route]}, indent=2, ensure_ascii=False))
    else:
        print(card_text(cards[args.route], args.mode, MODES[args.mode]))


if __name__ == "__main__":
    main()
