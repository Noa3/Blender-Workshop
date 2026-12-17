"""Look up a Blender field card or production subject. Standard library only; never writes files.

`fit` compares image landmarks; `orbit`, `keys` and `caps` run Blender in disposable processes without saving."""
import argparse
import csv
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path, PureWindowsPath
import re
import shutil
import subprocess
import sys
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


# --- spec: one checked asset description (provenance marks adapted from rtmandreyev/construct, Apache-2.0)
SPEC_KEYS = {'name', 'kind', 'unit', 'parts', 'facts', 'target', 'renderer', 'materials', 'notes'}
SPEC_PART_KEYS = {'id', 'dims', 'size', 'shape', 'source', 'key', 'parent', 'joint'}
SPEC_JOINT_KEYS = {'type', 'axis', 'offset', 'limits'}
SPEC_FACT_KEYS = {'what', 'value', 'known', 'source'}
SPEC_KINDS = ('generic', 'approximate', 'documented', 'original')
SPEC_JOINTS = ('hinge', 'ball', 'slider', 'fixed')
MARKS = ('verified', 'user', 'traced', 'inferred:designed', 'inferred:described',
         'inferred:seen', 'inferred:checked', 'decorative')
NEEDS_SOURCE = {'verified', 'traced', 'inferred:described', 'inferred:seen', 'inferred:checked'}
SCALE_ANCHORS = {'verified', 'user'}
PLACEHOLDER = re.compile(r'(?:tbd|todo|unknown|n/?a|none|null|\?+|x+|-+|\.+)', re.I)


def _text(value):
    return isinstance(value, str) and bool(value.strip()) and not PLACEHOLDER.fullmatch(value.strip())


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _strict_json(text):
    def pairs(items):
        seen = {}
        for key, value in items:
            if key in seen:
                raise ValueError(f"duplicate key {key!r}")
            seen[key] = value
        return seen

    def constant(token):
        raise ValueError(f"non-finite number {token}")
    return json.loads(text, object_pairs_hook=pairs, parse_constant=constant)


def _part_problems(index, part, ids):
    where = f'part[{index}]'
    if not isinstance(part, dict):
        return [f'{where}: an object is expected; fix: use id, dims, size, shape']
    problems = [f'{where} key {key!r}: unknown; fix: allowed are {sorted(SPEC_PART_KEYS)}'
                for key in sorted(set(part) - SPEC_PART_KEYS)]
    pid = part.get('id')
    if not _text(pid):
        return problems + [f'{where}.id: a real name is required; fix: name the part']
    where = f'part {pid!r}'
    if pid in ids:
        return problems + [f'{where}.id: duplicate; fix: every id once']
    ids.add(pid)
    dims = part.get('dims')
    if not (isinstance(dims, list) and len(dims) == 3 and all(_number(c) and c > 0 for c in dims)):
        problems.append(f'{where}.dims: three positive numbers in metres are required; fix: [x, y, z] outer size')
    source = part.get('source')
    for axis in ('size', 'shape'):
        mark = part.get(axis)
        if mark not in MARKS:
            problems.append(f'{where}.{axis}: {mark!r} is not a mark; fix: one of {", ".join(MARKS)}')
            continue
        if mark in NEEDS_SOURCE:
            cited = source.get(axis) if isinstance(source, dict) else source
            if not _text(cited):
                problems.append(f'{where}.source: {axis} {mark} needs the source it rests on; '
                                f'fix: name the document, drawing or picture (or {{"size": ..., "shape": ...}})')
    if isinstance(source, dict) and set(source) - {'size', 'shape'}:
        problems.append(f'{where}.source: only "size" and "shape" keys; fix: one text or {{"size": ..., "shape": ...}}')
    if 'key' in part and not isinstance(part['key'], bool):
        problems.append(f'{where}.key: true or false; fix: mark the parts that carry the likeness')
    parent = part.get('parent')
    if parent is not None and not _text(parent):
        problems.append(f'{where}.parent: a part id or null is required; fix: name one listed part')
    elif parent == pid:
        problems.append(f'{where}.parent: a part cannot contain itself; fix: pick another parent')
    joint = part.get('joint')
    if joint is None:
        return problems
    if not isinstance(joint, dict):
        return problems + [f'{where}.joint: an object is expected; fix: type, axis, offset, limits']
    problems += [f'{where}.joint key {key!r}: unknown; fix: allowed are {sorted(SPEC_JOINT_KEYS)}'
                 for key in sorted(set(joint) - SPEC_JOINT_KEYS)]
    if parent is None:
        problems.append(f'{where}.joint: a joint moves a part against its parent; fix: set "parent"')
    jtype = joint.get('type')
    if jtype not in SPEC_JOINTS:
        problems.append(f'{where}.joint.type: {jtype!r} is unknown; fix: one of {", ".join(SPEC_JOINTS)}')
    if jtype in ('hinge', 'slider') and joint.get('axis') not in ('x', 'y', 'z'):
        problems.append(f'{where}.joint.axis: {jtype} needs "x", "y" or "z"; fix: set the motion axis')
    offset = joint.get('offset')
    if offset is not None and not (isinstance(offset, list) and len(offset) == 3 and all(map(_number, offset))):
        problems.append(f'{where}.joint.offset: three numbers in metres; fix: pivot offset from the parent origin')
    limits = joint.get('limits')
    if limits is not None and not (isinstance(limits, list) and len(limits) == 2
                                   and all(map(_number, limits)) and limits[0] < limits[1]):
        problems.append(f'{where}.joint.limits: [min, max] with min < max; fix: degrees for hinge, metres for slider')
    return problems


def spec_problems(spec):
    if not isinstance(spec, dict):
        return ['spec: a JSON object is expected; fix: see the build-spec section']
    problems = [f'spec key {key!r}: unknown; fix: allowed are {sorted(SPEC_KEYS)}'
                for key in sorted(set(spec) - SPEC_KEYS)]
    if not _text(spec.get('name')):
        problems.append('spec.name: a real name is required; fix: name the asset')
    if spec.get('kind') not in SPEC_KINDS:
        problems.append(f'spec.kind: {spec.get("kind")!r}; fix: one of {", ".join(SPEC_KINDS)}')
    if spec.get('unit', 'm') != 'm':
        problems.append('spec.unit: only "m"; fix: convert every size to metres')
    for key in ('target', 'renderer', 'notes'):
        if key in spec and not _text(spec[key]):
            problems.append(f'spec.{key}: real text or remove the key; fix: no placeholders')
    materials = spec.get('materials', [])
    if not (isinstance(materials, list) and all(map(_text, materials))):
        problems.append('spec.materials: a list of names; fix: ["paint", "rope"] or remove the key')
    parts = spec.get('parts')
    if not (isinstance(parts, list) and parts):
        problems.append('spec.parts: at least one part; fix: list the named parts')
        parts = []
    ids = set()
    for index, part in enumerate(parts):
        problems += _part_problems(index, part, ids)
    by_id = {p['id']: p for p in parts if isinstance(p, dict) and _text(p.get('id'))}
    for pid, part in by_id.items():
        parent = part.get('parent')
        if _text(parent) and parent != pid and parent not in by_id:
            problems.append(f'part {pid!r}.parent: {parent!r} is not a listed part; fix: add it or name a listed id')
    visited, cycles = {}, []
    for start in by_id:
        path, node = [], start
        while _text(node) and node in by_id and node not in visited:
            visited[node] = start
            path.append(node)
            node = by_id[node].get('parent')
        if node in path:
            loop = path[path.index(node):]
            cycles.append(' -> '.join([*loop, loop[0]]))
    problems += [f'parts {loop}: parent cycle; fix: one parent per part, no loops' for loop in cycles]
    facts = spec.get('facts', [])
    if not isinstance(facts, list):
        problems.append('spec.facts: a list; fix: list stated facts or remove the key')
        facts = []
    for index, fact in enumerate(facts):
        where = f'fact[{index}]'
        if not isinstance(fact, dict):
            problems.append(f'{where}: an object is expected; fix: what, value, known, source')
            continue
        problems += [f'{where} key {key!r}: unknown; fix: allowed are {sorted(SPEC_FACT_KEYS)}'
                     for key in sorted(set(fact) - SPEC_FACT_KEYS)]
        if not _text(fact.get('what')):
            problems.append(f'{where}.what: name the fact; fix: e.g. "overall height"')
        if not (_number(fact.get('value')) or _text(fact.get('value'))):
            problems.append(f'{where}.value: a number or real text; fix: leave an unknown fact out instead of guessing')
        known = fact.get('known')
        if known not in MARKS or known == 'decorative':
            problems.append(f'{where}.known: {known!r}; fix: one of {", ".join(m for m in MARKS if m != "decorative")}')
        elif known in NEEDS_SOURCE and not _text(fact.get('source')):
            problems.append(f'{where}.source: a {known} fact needs its source; fix: name the document, drawing or picture')
    marks = [p.get(axis) for p in by_id.values() for axis in ('size', 'shape')]
    anchored = any(p.get('size') in SCALE_ANCHORS for p in by_id.values()) or any(
        isinstance(f, dict) and f.get('known') in SCALE_ANCHORS and _number(f.get('value')) for f in facts)
    if 'traced' in marks and not anchored:
        problems.append('spec: traced parts need a scale; fix: give one verified or user-supplied size (part or fact)')
    if spec.get('kind') == 'documented':
        keys = [p for p in by_id.values() if p.get('key') is True]
        if not keys:
            problems.append('spec.kind: documented needs key parts; fix: set "key": true on the parts that carry the likeness')
        for part in keys:
            if part.get('size') not in ('verified', 'user', 'traced'):
                problems.append(f'part {part["id"]!r}.size: a documented key part needs verified, user or traced size; '
                                'fix: find the source or call the asset approximate')
    return sorted(problems)


def spec_report(path):
    try:
        spec = _strict_json(Path(path).read_text(encoding='utf-8'))
    except FileNotFoundError:
        return 2, f'problem: file {str(path)!r} was not found; fix: pass the spec path'
    except json.JSONDecodeError as error:
        return 2, f'problem: {path} line {error.lineno} column {error.colno}: {error.msg}; fix: one JSON object'
    except (ValueError, UnicodeDecodeError, OSError) as error:
        return 2, f'problem: {path}: {error}; fix: one UTF-8 JSON object, each key once'
    problems = spec_problems(spec)
    if problems:
        return 1, '\n'.join(f'problem: {line}' for line in problems)
    parts = spec['parts']

    def tally(axis):
        count = {mark: sum(p[axis] == mark for p in parts) for mark in MARKS}
        shades = ', '.join(f'{m.split(":")[1]} {count[m]}' for m in MARKS if m.startswith('inferred:'))
        inferred = sum(v for m, v in count.items() if m.startswith('inferred:'))
        return (f"verified {count['verified']} · user {count['user']} · traced {count['traced']} · "
                f"inferred {inferred} ({shades}) · decorative {count['decorative']}")
    canonical = json.dumps(spec, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return 0, '\n'.join([
        f"SPEC OK: {spec['name']} · {spec['kind']} · parts {len(parts)} · "
        f"joints {sum(p.get('joint') is not None for p in parts)} · key {sum(p.get('key') is True for p in parts)}",
        f'size:  {tally("size")}',
        f'shape: {tally("shape")}',
        f'spec_sha256 {hashlib.sha256(canonical.encode("utf-8")).hexdigest()}',
        'Build from this spec alone with a fixed seed, record spec_sha256 in the output, and rebuild to the same hash.'])


# --- fit: measure corresponding landmarks without stretching or reflecting the render
def _point(value, name):
    if not isinstance(value, list) or len(value) != 2 or not all(_number(v) and v >= 0 for v in value):
        raise ValueError(f'{name}: expected two nonnegative pixel coordinates [x, y]')
    return value


def _frame(pair, span, name):
    if not isinstance(pair, list) or len(pair) != 2:
        raise ValueError(f'{name}: expected two anchors')
    (x, y), (u, v) = (_point(p, name) for p in pair)
    if not ((x == u and y < v) or (y == v and x < u)):
        raise ValueError(f'{name}: register horizontally left to right or vertically top to bottom')
    scale = span / max(u - x, v - y)
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError(f'{name}: unusable scale')
    return (x + u) / 2, (y + v) / 2, scale, x == u


def fit_report(job):
    """Compare two manually identified projections. No depth or artistic verdict is inferred."""
    if not isinstance(job, dict) or not all(_text(job.get(k)) for k in ('source', 'candidate')):
        raise ValueError('name source and candidate (view and revision)')
    span = job.get('span_mm')
    if not _number(span) or span <= 0:
        raise ValueError('span_mm must be a positive physical length')
    frames = [_frame(job.get(key), span, key) for key in ('reference_px', 'render_px')]
    if frames[0][3] != frames[1][3]:
        raise ValueError('anchor axes differ')
    scales = [frame[2] for frame in frames]
    checks = job.get('checks')
    if not isinstance(checks, list) or not checks:
        raise ValueError('supply at least one check independent of the anchors')
    rows, seen = [], set()
    for i, check in enumerate(checks):
        if not isinstance(check, dict) or not all(_text(check.get(k)) for k in ('feature', 'owner')):
            raise ValueError(f'checks[{i}]: name the feature and the surface that owns its edge')
        name, tol = check['feature'].strip(), check.get('tolerance_mm')
        if name in seen or not _number(tol) or tol <= 0:
            raise ValueError(f'checks[{i}]: use a unique feature and positive tolerance_mm')
        seen.add(name)
        if check.get('ref_px') in job['reference_px'] and check.get('got_px') in job['render_px']:
            raise ValueError(f'{name}: do not use registration anchors as checkpoints')
        positions = []
        for (cx, cy, scale, _), field in zip(frames, ('ref_px', 'got_px')):
            x, y = _point(check.get(field), f'{name}.{field}')
            positions.append([(x - cx) * scale, (cy - y) * scale])
        ref, got = positions
        delta = [b - a for a, b in zip(ref, got)]
        distance = math.hypot(*delta)
        if not math.isfinite(distance):
            raise ValueError(f'{name}: unusable coordinates')
        status = 'outside' if distance > tol else 'unresolved' if tol < max(scales) else 'within'
        rows.append(dict(feature=name, owner=check['owner'], reference_mm=ref, render_mm=got,
                         delta_mm=delta, distance_mm=distance, tolerance_mm=tol, status=status))
    return dict(source=job['source'], candidate=job['candidate'], mm_per_px=scales, checks=rows,
                scope='2D landmarks only, render minus reference; +x right, +y up. Not a likeness verdict.')


def fit_text(report):
    a, b = report['mm_per_px']
    lines = [f"{report['source']} vs {report['candidate']} | {a:.4g} / {b:.4g} mm/px", report['scope']]
    for row in report['checks']:
        dx, dy = row['delta_mm']
        lines.append(f"{row['status']}: {row['feature']} ({row['owner']}) dx {dx:+.3f}, dy {dy:+.3f} mm; "
                     f"distance {row['distance_mm']:.3f} / tolerance {row['tolerance_mm']:g} mm")
    if any(row['status'] == 'unresolved' for row in report['checks']):
        lines.append('Below one native pixel: obtain better evidence, not a larger preview.')
    return '\n'.join(lines)


# --- caps: what the installed Blender actually offers (probed, never assumed from a version number)
CAPS_PROBE = r'''
import bpy, json, sys
T = bpy.types
def prop(cls, name): return name in cls.bl_rna.properties
def func(cls, name): return name in cls.bl_rna.functions
scene = bpy.context.scene
caps = {'version': bpy.app.version_string, 'build': bpy.app.build_hash.decode('ascii', 'replace'),
        'python': sys.version.split()[0]}
engines = []
for name in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT', 'CYCLES', 'BLENDER_WORKBENCH'):
    try:
        scene.render.engine = name
        engines.append(name)
    except TypeError:
        pass
caps['engines'] = engines
views = []
for name in ('AgX', 'Filmic', 'Standard', 'Khronos PBR Neutral', 'ACES 1.3', 'ACES 2.0'):
    try:
        scene.view_settings.view_transform = name
        views.append(name)
    except TypeError:
        pass
caps['view_transforms'] = views
caps['compositor'] = ('node_group' if prop(T.Scene, 'compositing_node_group')
                      else 'scene_node_tree' if prop(T.Scene, 'node_tree') else 'unknown')
caps['composite_node'] = hasattr(T, 'CompositorNodeComposite')
material = bpy.data.materials.new('workshop_caps_probe')
if prop(T.Material, 'use_nodes'):
    material.use_nodes = True
tree = material.node_tree
node = tree and (tree.nodes.get('Principled BSDF') or tree.nodes.new('ShaderNodeBsdfPrincipled'))
caps['principled_inputs'] = [s.name for s in node.inputs] if node else []
caps['subsurface_methods'] = ([i.identifier for i in node.bl_rna.properties['subsurface_method'].enum_items]
                              if node else [])
bpy.data.materials.remove(material)
caps['material_use_nodes'] = prop(T.Material, 'use_nodes')
caps['mesh'] = {'normals_split_custom_set': func(T.Mesh, 'normals_split_custom_set'),
                'use_auto_smooth': prop(T.Mesh, 'use_auto_smooth'),
                'corner_normals': prop(T.Mesh, 'corner_normals'),
                'color_attributes': prop(T.Mesh, 'color_attributes')}
caps['nodes'] = {name: hasattr(T, name) for name in (
    'ShaderNodeRaycast', 'ShaderNodeShaderToRGB', 'GeometryNodeSetMeshNormal',
    'GreasePencilLineartModifier', 'LineartGpencilModifier')}
caps['freestyle'] = prop(T.RenderSettings, 'use_freestyle')
try:
    import io_scene_gltf2
    caps['gltf_exporter'] = '.'.join(map(str, io_scene_gltf2.bl_info['version']))
except Exception:
    caps['gltf_exporter'] = None
devices = ['CPU']
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('CUDA', 'OPTIX', 'HIP', 'ONEAPI', 'METAL'):
        try:
            prefs.compute_device_type = kind
            prefs.refresh_devices()
            if any(d.type == kind for d in prefs.devices):
                devices.append(kind)
        except TypeError:
            pass
except Exception as error:
    devices.append('probe error: %s' % error)
caps['cycles_devices'] = devices
print('WORKSHOP_CAPS ' + json.dumps(caps, sort_keys=True))
'''


def blender_env(exe):
    """Isolate only the child. A distro Blender can locate Python via PATH even in factory mode."""
    # Do not forward the caller's entire environment to a scene reader. Retain only
    # basic runtime locations, locale, display and GPU visibility for these probes.
    allowed = ('PATH', 'HOME', 'USERPROFILE', 'SystemRoot', 'APPDATA', 'LOCALAPPDATA',
               'TMP', 'TEMP', 'TMPDIR', 'LANG', 'LC_ALL', 'LC_CTYPE', 'DISPLAY', 'WAYLAND_DISPLAY',
               'XAUTHORITY', 'XDG_RUNTIME_DIR', 'XDG_CONFIG_HOME', 'XDG_CACHE_HOME', 'XDG_DATA_HOME',
               'CUDA_VISIBLE_DEVICES', 'HIP_VISIBLE_DEVICES', 'ROCR_VISIBLE_DEVICES', 'DRI_PRIME')
    env = {name: value for name in allowed if (value := os.getenv(name)) is not None}
    if sys.platform.startswith('linux'):
        binary = shutil.which(str(exe))
        if binary:
            folder = Path(binary).resolve().parent
            if (folder / 'python3').is_file():
                env['PATH'] = str(folder) + os.pathsep + env.get('PATH', os.defpath)
    return env


# Paired names use the performer's anatomical sides. These are a naming profile, not a VRM requirement.
ARKIT_KEYS = tuple(stem + side for stem in (
    'eyeBlink', 'eyeLookDown', 'eyeLookIn', 'eyeLookOut', 'eyeLookUp', 'eyeSquint', 'eyeWide',
    'browDown', 'browOuterUp', 'cheekSquint', 'noseSneer', 'jaw', 'mouth', 'mouthSmile',
    'mouthFrown', 'mouthDimple', 'mouthStretch', 'mouthPress', 'mouthLowerDown', 'mouthUpperUp',
) for side in ('Left', 'Right')) + (
    'browInnerUp', 'cheekPuff', 'jawForward', 'jawOpen', 'mouthClose', 'mouthFunnel', 'mouthPucker',
    'mouthRollLower', 'mouthRollUpper', 'mouthShrugLower', 'mouthShrugUpper', 'tongueOut',
)

# Only this constant is executed. Scene path, object and key names are argv data, never Python source.
KEY_PROBE = r'''
import bpy, json, sys
import numpy as np
name, *names = sys.argv[sys.argv.index('--') + 1:]
obj = bpy.context.view_layer.objects.get(name)
if obj is None or obj.type != 'MESH' or not obj.visible_get():
    raise ValueError('Choose a visible mesh in the saved view layer: ' + name)
keys = obj.data.shape_keys
if not keys or not keys.use_relative:
    raise ValueError('Expected relative shape keys on ' + name)
keys.animation_data_clear()  # isolate the channels in this unsaved process only
obj.show_only_shape_key = False
for key in keys.key_blocks:
    if key != keys.reference_key:
        key.value = 0.0
        if key.value != 0:
            raise ValueError('Cannot zero ' + key.name)

def sample():
    bpy.context.view_layer.update()
    mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    xyz = np.empty(3 * len(mesh.vertices), dtype=np.float32)
    mesh.vertices.foreach_get('co', xyz)
    if not xyz.size or not np.isfinite(xyz).all():
        raise ValueError('Empty or non-finite evaluated mesh')
    return xyz.reshape(-1, 3).astype(np.float64)

rest = sample()
rows = {}
weights = [0, .25, .5, .75, 1]
for channel in names:
    k = keys.key_blocks.get(channel)
    reason, sweep = '', []
    if k is None or k == keys.reference_key:
        reason = 'missing relative key'
    elif k.mute:
        reason = 'muted'
    else:
        for w in weights:
            k.value = w
            if k.value != w:
                reason = 'clamped weight'
                break
            points = sample()
            if points.shape != rest.shape:
                reason = 'vertex count changed; inspect modifier stack'
                break
            sweep.append(float(np.linalg.norm(points - rest, axis=1).max()))
        k.value = 0.0
        if not reason and sweep[0] > 1e-7:
            reason = 'neutral drift'
        if not reason and min(sweep[1:]) <= 1e-7:
            reason = 'no evaluated displacement at a nonzero sample'
    rows[channel] = dict(max_delta=sweep, status='fail' if reason else 'pass', reason=reason)
if not np.allclose(sample(), rest, rtol=0, atol=1e-7):
    raise ValueError('Mesh did not return to neutral')
print('WORKSHOP_KEYS ' + json.dumps(dict(object=name, weights=weights, vertices=len(rest), keys=rows,
    scope='Evaluated local displacement in Blender units; key animation and drivers detached. Not a visual or tracking test.')))
'''


# The evaluated object transform matters: camera-parented geometry may not move in local space.
ORBIT_PROBE = r'''
import bpy, json, sys
import numpy as np
from math import radians
from mathutils import Matrix, Vector

name, *coords = sys.argv[sys.argv.index('--') + 1:]
layer = bpy.context.view_layer
camera = bpy.context.scene.camera
obj = layer.objects.get(name)
if obj is None or obj.type != 'MESH' or not obj.visible_get():
    raise ValueError('Choose a visible mesh in the saved view layer: ' + name)
if not camera or camera.type != 'CAMERA' or camera.name not in layer.objects:
    raise ValueError('Set a scene camera in the active view layer')
if camera.parent or camera.constraints or camera.animation_data:
    raise ValueError('Use an unparented scene camera without constraints or animation')
layer.update()
graph = bpy.context.evaluated_depsgraph_get()
start = camera.evaluated_get(graph).matrix_world.copy()
pivot = Vector(tuple(map(float, coords))) if coords else obj.evaluated_get(graph).matrix_world.translation.copy()
radius = (start.translation - pivot).xy.length
if not np.isfinite(radius) or radius <= 1e-6:
    raise ValueError('Orbit needs horizontal separation between camera and pivot')

def points():
    target = obj.evaluated_get(graph)
    vertices = target.data.vertices
    xyz = np.empty(len(vertices) * 3, dtype=np.float32)
    vertices.foreach_get('co', xyz)
    transform = np.asarray(target.matrix_world, dtype=np.float64)
    world = xyz.reshape(-1, 3) @ transform[:3, :3].T + transform[:3, 3]
    if not world.size or not np.isfinite(world).all():
        raise ValueError('Empty or non-finite evaluated mesh')
    return world

base = points()
samples = [dict(degrees=0, max_delta=0.0)]
for degrees in range(30, 361, 30):
    turn = Matrix.Rotation(radians(degrees), 4, 'Z')
    pose = Matrix.Translation(pivot) @ turn @ Matrix.Translation(-pivot) @ start if degrees != 360 else start
    camera.matrix_world = pose
    layer.update()
    actual = camera.evaluated_get(graph).matrix_world
    if ((actual.translation - pose.translation).length > radius * 1e-5 or
            not np.allclose(actual.to_3x3(), pose.to_3x3(), atol=1e-5, rtol=0)):
        raise ValueError('Camera could not reach the requested pose')
    world = points()
    if world.shape != base.shape:
        raise ValueError('Vertex count changed during the orbit; inspect modifiers')
    delta = float(np.linalg.norm(world - base, axis=1).max())
    samples.append(dict(degrees=degrees, max_delta=delta))
print('WORKSHOP_ORBIT ' + json.dumps(dict(object=name, camera=camera.name, pivot=list(pivot),
    frame=bpy.context.scene.frame_current, vertices=len(base), samples=samples)))
'''


def scene_probe(args, marker, script, values):
    exe = args.exe or shutil.which('blender')
    if not exe:
        raise ValueError('No Blender on PATH. Pass --exe /path/to/blender.')
    scene = args.file.resolve(strict=True)
    if not scene.is_file() or scene.suffix.lower() != '.blend':
        raise ValueError('Expected a local .blend file')
    return _probe(exe, marker, [str(scene), '--python-expr', script, '--', args.mesh, *values])


def orbit_report(args):
    if not math.isfinite(args.tolerance) or args.tolerance < 0:
        raise ValueError('Expected a finite nonnegative tolerance in Blender units')
    if not all(map(math.isfinite, args.pivot)):
        raise ValueError('Expected finite world coordinates')
    report = scene_probe(args, 'WORKSHOP_ORBIT ', ORBIT_PROBE, map(str, args.pivot))
    worst = max(report['samples'], key=lambda row: row['max_delta'])
    report.update(max_delta=worst['max_delta'], worst_degrees=worst['degrees'], tolerance=args.tolerance,
                  scope='Sampled world displacement in Blender units, fixed frame. Not a visual check.')
    return report


def keys_report(args):
    names = ARKIT_KEYS if args.arkit else args.key
    if len(names) != len(set(names)) or not all(n.strip() for n in names):
        raise ValueError('Use distinct, nonempty channel names')
    return scene_probe(args, 'WORKSHOP_KEYS ', KEY_PROBE, names)


def _probe(exe, marker, arguments):
    run = subprocess.run([exe, '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '3',
                          *arguments], capture_output=True, text=True, timeout=240, env=blender_env(exe))
    records = [row for row in run.stdout.splitlines() if row.startswith(marker)]
    if run.returncode or len(records) != 1:
        tail = (run.stderr or run.stdout).strip().splitlines()[-4:]
        raise ValueError(f"Probe failed (exit {run.returncode}): {' | '.join(tail) or 'no output'}")
    return _strict_json(records[0][len(marker):])


def caps_probe(exe):
    exe = exe or shutil.which('blender')
    if not exe:
        raise ValueError("No Blender on PATH. Pass --exe /path/to/blender.")
    return _probe(exe, 'WORKSHOP_CAPS ', ['--python-expr', CAPS_PROBE])


def caps_text(caps):
    major_minor = '.'.join(caps['version'].split('.')[:2])
    eevee = next((e for e in caps['engines'] if e.startswith('BLENDER_EEVEE')), 'none')
    inputs = set(caps['principled_inputs'])
    mesh, nodes = caps['mesh'], caps['nodes']
    output = 'Group Output in scene.compositing_node_group' if caps['compositor'] == 'node_group' else \
        'Composite node in scene.node_tree' if caps['composite_node'] else caps['compositor']
    flags = lambda pairs: ', '.join(f"{name} {'yes' if value else 'no'}" for name, value in pairs)
    return '\n'.join([
        f"Blender {caps['version']} ({caps['build']}) · Python {caps['python']}",
        f"Engines: {', '.join(caps['engines'])} · EEVEE id: {eevee}",
        f"Cycles devices: {', '.join(caps['cycles_devices'])}",
        f"Compositor output: {output}",
        f"Principled: {flags([('Thin Wall', 'Thin Wall' in inputs), ('Diffuse Roughness', 'Diffuse Roughness' in inputs), ('Thin Film', 'Thin Film Thickness' in inputs)])}; "
        f"subsurface {', '.join(caps['subsurface_methods'])}",
        f"Normals: {flags([('normals_split_custom_set', mesh['normals_split_custom_set']), ('use_auto_smooth', mesh['use_auto_smooth']), ('Set Mesh Normal node', nodes['GeometryNodeSetMeshNormal'])])}",
        f"Lines: {flags([('Freestyle', caps['freestyle']), ('GP v3 Line Art', nodes['GreasePencilLineartModifier']), ('legacy GP Line Art', nodes['LineartGpencilModifier'])])}",
        f"Shading: {flags([('Shader Raycast', nodes['ShaderNodeRaycast']), ('Shader to RGB', nodes['ShaderNodeShaderToRGB'])])}",
        f"View transforms: {', '.join(caps['view_transforms'])} · glTF exporter {caps['gltf_exporter'] or 'missing'}",
        f"Filter lookups with: --blender {major_minor}"])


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
    spec = actions.add_parser("spec", help="check an asset build spec: named parts, metres, joints, how each size and shape is known")
    spec.add_argument("file", type=Path)
    fit = actions.add_parser('fit', help='compare registered drawing and render coordinates (see section avatar-fit)')
    fit.add_argument('file', type=Path)
    fit.add_argument('--json', action='store_true', help='print all measured positions and residuals')
    orbit = actions.add_parser('orbit', help='check mesh stability as the camera moves in a trusted local scene')
    orbit.add_argument('file', type=Path)
    orbit.add_argument('mesh', help='exact object name')
    orbit.add_argument('--pivot', nargs=3, type=float, default=(), metavar=('X', 'Y', 'Z'),
                       help='world pivot in Blender units (default: initial mesh object origin)')
    orbit.add_argument('--tolerance', type=float, default=1e-5, help='maximum world delta in Blender units')
    orbit.add_argument('--exe', help='Blender executable')
    orbit.add_argument('--json', action='store_true', help='include each camera sample')
    keys = actions.add_parser('keys', help='test isolated relative keys on a trusted local Blender mesh, without saving')
    keys.add_argument('file', type=Path)
    keys.add_argument('mesh', help='exact object name')
    channels = keys.add_mutually_exclusive_group(required=True)
    channels.add_argument('--arkit', action='store_true', help='check the 52-name facial profile')
    channels.add_argument('--key', action='append', help='one channel, repeat for more')
    keys.add_argument('--exe', help='Blender executable')
    keys.add_argument('--json', action='store_true', help='include every measured displacement')
    caps = actions.add_parser("caps", help="probe what the installed Blender offers (engines, nodes, APIs); runs it read-only")
    caps.add_argument("--exe", help="Blender executable (default: blender on PATH)")
    caps.add_argument("--json", action="store_true", help="print the raw probe record")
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
    elif args.command == "spec":
        code, text = spec_report(args.file)
        if code == 2:
            parser.exit(2, text + "\n")
        print(text)
        raise SystemExit(code)
    elif args.command == 'fit':
        try:
            report = fit_report(_strict_json(args.file.read_text(encoding='utf-8')))
        except (OSError, ValueError, OverflowError, RecursionError) as exc:
            parser.exit(2, f'Invalid fit: {exc}\n')
        print(json.dumps(report, indent=2) if args.json else fit_text(report))
        raise SystemExit(int(any(r['status'] != 'within' for r in report['checks'])))
    elif args.command == 'orbit':
        try:
            report = orbit_report(args)
        except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
            parser.exit(2, f'{exc}\n')
        changed = report['max_delta'] > report['tolerance']
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(f"{'DRIFT' if changed else 'STABLE'} {report['object']}: max {report['max_delta']:.6g} "
                  f"at {report['worst_degrees']} degrees (limit {report['tolerance']:.6g})")
            print(report['scope'])
        raise SystemExit(int(changed))
    elif args.command == 'keys':
        try:
            report = keys_report(args)
        except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
            parser.exit(2, f'{exc}\n')
        rows = report['keys']
        failures = [f"FAIL {key}: {r['reason']}" for key, r in rows.items() if r['status'] != 'pass']
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(f"{report['object']}: {len(rows) - len(failures)}/{len(rows)} moving keys at {report['weights']}")
            print(report['scope'], *failures, sep='\n')
        raise SystemExit(int(bool(failures)))
    elif args.command == "caps":
        try:
            record = caps_probe(args.exe)
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            parser.exit(2, f"{exc}\n")
        print(json.dumps(record, indent=2, sort_keys=True) if args.json else caps_text(record))
    elif args.json:
        print(json.dumps({"schema_version": 1, "mode": args.mode, "instruction": MODES[args.mode],
                          "card": cards[args.route]}, indent=2, ensure_ascii=False))
    else:
        print(card_text(cards[args.route], args.mode, MODES[args.mode]))


if __name__ == "__main__":
    main()
