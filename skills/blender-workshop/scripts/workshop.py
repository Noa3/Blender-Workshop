"""Look up a Blender field card or production subject. Standard library only; writes no files except a new PNG of `grid` or `fit --overlay`.

`fit` compares image landmarks; `orbit`, `keys`, `strain`, `cuts`, `grid` and `caps` run Blender in disposable
processes and never save a scene."""
import argparse
import base64
import cmath
from collections import Counter
import csv
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path, PureWindowsPath
import re
import shlex
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import unicodedata
from urllib.parse import unquote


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


# Words that carry no topic, for the fallback when no listed phrase matches.
STOP = frozenset('''3d a an and are as at be but by can do does for from get got has have how i if in into is it its just like
look looks make makes me my new no not of off on one or our should so than that the their them then there these they this to
too up use want was we what when where which while who why will with without you your
aber alle als also am an auf aus bei beim bin bis da damit dann das dass dem den der des die dies diese doch du durch ein
eine einem einen einer er es etwas fur geht hat habe ich ihr im in ins ist ja kann kein keine machen mal man mehr mein meine
meinem meinen mich mir mit muss nach neu neue neuen neues nicht noch nur ob oder ohne schon sehr sein sich sie sieht sind so
soll sollen uber um und uns viel vom von vor war was weil welche wenn wer werden wie wieder will wird wo zu zum zur blender'''.split())
ENDINGS = ('ings', 'ing', 'ern', 'ed', 'en', 'er', 'es', 'em', 'e', 's', 'n', 't')


def stem(word):
    for ending in ENDINGS:
        if word.endswith(ending) and len(word) - len(ending) >= 4:
            return word[:-len(ending)]
    return word


def closest_topics(query, index, allowed, limit=3):
    """Rank installed topics by BM25 over their aliases and text. A suggestion, never a silent answer."""
    documents = {}
    for key in allowed:
        entry = index.catalog[key]
        _, body, _ = index.body(key, DEFAULT_BUDGET)
        heading = next((m[2] for line in body.splitlines() if (m := HEADING.match(line))), key)
        names = tokens(' '.join((key, heading, *(phrase for field in ('terms', 'symptoms', 'hints') for phrase in entry.get(field, ())))))
        documents[key] = heading, Counter(map(stem, (*names * 3, *tokens(body)))), set(map(stem, names))
    wanted = {stem(word) for word in query if word not in STOP and len(word) > 1}
    average = sum(sum(words.values()) for _, words, _ in documents.values()) / max(1, len(documents))
    scores = Counter()
    for word in sorted(wanted):  # a fixed order keeps equal scores reproducible
        holders = {key: words[word] for key, (_, words, _) in documents.items() if words[word]}
        rarity = math.log(1 + (len(documents) - len(holders) + .5) / (len(holders) + .5))
        for key, count in holders.items():
            length = sum(documents[key][1].values()) / average
            scores[key] += rarity * count * 2.2 / (count + 1.2 * (.4 + .6 * length))
    # Words found only in running text say little about the subject: one must name the topic. The floor of 5 and
    # this rule were measured with tools/replay_lookup.py; both cut wrong suggestions and cost no right one.
    best = Counter({key: value for key, value in scores.items() if wanted & documents[key][2]}).most_common(limit)
    return [(key, documents[key][0]) for key, value in best if value >= max(5, best[0][1] * .55)]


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
        seen = set(map(index.canonical, args.seen))
        near = closest_topics(query, index, [key for key, entry in catalog.items() if compatible(entry, filters, blender)
                                             and index.available(key) and index.canonical(key) not in seen])
        if near:
            return '\n'.join(['No exact match. Closest topics:', *(f'- {key}: {title}' for key, title in near),
                              'Only if a title fits your problem: python3 scripts/workshop.py section ID'])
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


def installed_blenders():
    """Where the official installers put Blender. On Windows and macOS they leave PATH alone."""
    if sys.platform == 'darwin':
        return [file for base in (Path('/Applications'), Path.home() / 'Applications')
                for file in base.glob('Blender*.app/Contents/MacOS/Blender')]
    if os.name == 'nt':
        return list(Path(os.getenv('ProgramFiles', r'C:\Program Files')).glob('Blender Foundation/Blender*/blender.exe'))
    return []


def newest_blender(files):
    """Every build keeps its own files in a folder named after the version, beside the program or in Resources."""
    def version(file):
        names = [item.name for base in (file.parent, file.parents[1] / 'Resources') for item in base.glob('[0-9]*.[0-9]*')]
        return max((tuple(map(int, name.split('.'))) for name in names if re.fullmatch(r'\d+\.\d+', name)), default=(0, 0))
    return max(files, key=version, default=None)


def find_blender(exe=None):
    if exe:
        inside = Path(exe, 'Contents/MacOS/Blender')    # a Mac user names the app
        return str(inside) if inside.is_file() else exe
    found = shutil.which('blender') or newest_blender(installed_blenders())
    if not found:
        raise ValueError('No Blender on PATH or in the usual folder. Pass --exe with the path of blender, blender.exe or Blender.app.')
    return str(found)


def blender_env(exe):
    """Isolate only the child. A distro Blender can locate Python via PATH even in factory mode."""
    # Do not forward the caller's entire environment to a scene reader. Retain only
    # basic runtime locations, locale, display and GPU visibility for these probes.
    allowed = ('PATH', 'HOME', 'USERPROFILE', 'SystemRoot', 'APPDATA', 'LOCALAPPDATA',
               'TMP', 'TEMP', 'TMPDIR', 'LANG', 'LC_ALL', 'LC_CTYPE', 'DISPLAY', 'WAYLAND_DISPLAY',
               'XAUTHORITY', 'XDG_RUNTIME_DIR', 'XDG_CONFIG_HOME', 'XDG_CACHE_HOME', 'XDG_DATA_HOME',
               'CUDA_VISIBLE_DEVICES', 'HIP_VISIBLE_DEVICES', 'ROCR_VISIBLE_DEVICES', 'DRI_PRIME')
    env = {name: value for name in allowed if (value := os.getenv(name)) is not None}
    env['ALSOFT_DRIVERS'] = 'null'    # no sound: with PulseAudio blocked, as in the Codex sandbox, Blender never quits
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


# Scripts stay off, so Blender skips drivers that need Python. A pose that depends on one would be missing without a word.
BLOCKED_DRIVERS = r'''
def blocked_drivers(*start):
    import bpy
    found, seen, queue = set(), set(), list(start)
    while queue:
        one = queue.pop()
        if not isinstance(one, bpy.types.ID) or one in seen:
            continue
        seen.add(one)
        queue += [getattr(one, key, None) for key in ('data', 'parent', 'shape_keys')]
        queue += one.all_objects if isinstance(one, bpy.types.Collection) else ()
        for node in getattr(one, 'nodes', ()):  # groups inside groups, and objects chosen on a node
            queue += [getattr(node, 'node_tree', None), *(getattr(s, 'default_value', None) for s in node.inputs)]
        bones = one.pose.bones if getattr(one, 'pose', None) else ()
        for link in (*getattr(one, 'modifiers', ()), *getattr(one, 'constraints', ()), *(c for b in bones for c in b.constraints)):
            queue += [getattr(link, p.identifier) for p in link.bl_rna.properties if p.type == 'POINTER']
            queue += [t.target for t in getattr(link, 'targets', ())]
            inputs = getattr(getattr(link, 'properties', None), 'inputs', None)  # Geometry Nodes in 5.2 and later
            if inputs is not None:
                queue += [getattr(getattr(inputs, key), 'value', None) for key in inputs.keys()]
            elif getattr(link, 'type', '') == 'NODES':
                queue += [link[key] for key in link.keys()]
        for curve in getattr(getattr(one, 'animation_data', None), 'drivers', ()):  # an action or collection has none
            queue += [t.id for v in curve.driver.variables for t in v.targets]
            if not curve.driver.is_valid:
                found.add('%s: %s' % (one.name, curve.data_path))
    return sorted(found)
'''


# The evaluated object transform matters: camera-parented geometry may not move in local space.
ORBIT_PROBE = BLOCKED_DRIVERS + r'''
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
    frame=bpy.context.scene.frame_current, vertices=len(base), samples=samples, blocked=blocked_drivers(obj))))
'''


# Reference state and samples come from the same evaluated viewport mesh; a changed vertex count is an error.
STRAIN_PROBE = BLOCKED_DRIVERS + r'''
import bpy, json, sys
import numpy as np

name, rest_frame, start, end, limit, *frames = sys.argv[sys.argv.index('--') + 1:]
limit = float(limit)
scene, layer = bpy.context.scene, bpy.context.view_layer
obj = layer.objects.get(name)
if obj is None or obj.type != 'MESH' or not obj.visible_get():
    raise ValueError('Choose a visible mesh in the saved view layer: ' + name)
frames = sorted(set(map(int, frames)))
run = not frames
if run:
    frames = list(range(int(start or scene.frame_start), int(end or scene.frame_end) + 1))
if not 1 <= len(frames) <= 600:
    raise ValueError('Choose 1 to 600 frames; the scene range is %d-%d' % (scene.frame_start, scene.frame_end))

# Numbered vertices reveal a modifier that shows another part with the same vertex count.
label = None
if obj.is_editable and not obj.data.is_editable:
    obj.data = obj.data.copy()  # a linked mesh becomes local in this process; nothing is saved
if obj.data.is_editable:
    mark = obj.data.attributes.new('workshop_vertex', 'INT', 'POINT')
    label = mark.name  # Blender appends a number if the mesh already has this name
    mark.data.foreach_set('value', np.arange(1, len(obj.data.vertices) + 1, dtype=np.int32))

def evaluated():
    return obj.evaluated_get(bpy.context.evaluated_depsgraph_get())

def shown():
    mark = evaluated().data.attributes.get(label) if label else None
    if mark is None or mark.data_type != 'INT' or mark.domain != 'POINT':
        return None
    numbers = np.empty(len(mark.data), dtype=np.int32)
    mark.data.foreach_get('value', numbers)
    return numbers

def points():
    target = evaluated()
    xyz = np.empty(len(target.data.vertices) * 3, dtype=np.float32)
    target.data.vertices.foreach_get('co', xyz)
    xyz = xyz.reshape(-1, 3).astype(np.float64)
    if not xyz.size or not np.isfinite(xyz).all():
        raise ValueError('Empty or non-finite evaluated mesh')
    matrix = np.asarray(target.matrix_world, dtype=np.float64)
    return xyz, xyz @ matrix[:3, :3].T + matrix[:3, 3]

# Bind pose without shape keys, or a named frame. Changed in this unsaved process only.
scene.frame_set(int(rest_frame) if rest_frame else frames[0])
size = float(np.linalg.norm(np.ptp(points()[1], axis=0)))
rigs = [] if rest_frame else [(rig, rig.pose_position) for rig in bpy.data.armatures]
keys = obj.data.shape_keys
keys = [] if rest_frame or not keys else [(k, k.mute) for k in keys.key_blocks if k != keys.reference_key]
for rig, _ in rigs:
    rig.pose_position = 'REST'
for key, _ in keys:
    key.mute = True
layer.update()
rest, visible = points()[0], shown()
mesh = evaluated().data
mesh.calc_loop_triangles()
tris = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
mesh.loop_triangles.foreach_get('vertices', tris)
tris = tris.reshape(-1, 3)
for rig, value in rigs:
    rig.pose_position = value
for key, value in keys:
    key.mute = value
layer.update()

def gram(xyz):
    a, u, v = xyz[tris[:, 0]], xyz[tris[:, 1]], xyz[tris[:, 2]]
    u, v = u - a, v - a
    return (u * u).sum(1), (u * v).sum(1), (v * v).sum(1), np.cross(u, v)

E, F, G, normal = gram(rest)
area = np.sqrt((normal ** 2).sum(1)) / 2
good = area > 1e-10 * np.linalg.norm(np.ptp(rest, axis=0)) ** 2
if not good.any():
    raise ValueError('No usable triangle in the reference state')
tris, E, F, G, normal, area = tris[good], E[good], F[good], G[good], normal[good], area[good]
share = area / area.sum()
# A fold: two neighbours that faced the same way at rest are now turned against each other.
edge = np.sort(tris[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1)
owner = np.repeat(np.arange(len(tris)), 3)
order = np.lexsort((edge[:, 1], edge[:, 0]))
edge, owner = edge[order], owner[order]
same = (edge[1:] == edge[:-1]).all(1)
left, right = owner[:-1][same], owner[1:][same]

def cosine(n):
    length = np.linalg.norm(n, axis=1)
    return (n[left] * n[right]).sum(1) / np.maximum(length[left] * length[right], 1e-300)

flat = cosine(normal) > .5
left, right = left[flat], right[flat]
base = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
obj.data.vertices.foreach_get('co', base)
base = base.reshape(-1, 3)

def where(point):
    vertex = obj.data.vertices[int(((base - point) ** 2).sum(1).argmin())]
    weights = sorted(((g.weight, obj.vertex_groups[g.group].name) for g in vertex.groups
                      if g.weight > 0 and g.group < len(obj.vertex_groups)), reverse=True)
    return dict(rest=[round(float(c), 5) for c in point], groups=[group for _, group in weights[:2]])

rows, motion, history = [], [], []
for frame in frames:
    scene.frame_set(frame)
    local, world = points()
    if local.shape != rest.shape or not np.array_equal(shown(), visible):
        raise ValueError('A modifier shows other vertices at frame %d than at rest. Measure each state by itself: '
                         '--rest with a frame of that state and its --frames' % frame)
    e, f, g, n = gram(local)
    # Principal stretches of the affine map from the rest triangle to the posed one.
    trace = (G * e - 2 * F * f + E * g) / (E * G - F * F)
    ratio = np.sqrt((n ** 2).sum(1)) / (2 * area)
    high = np.sqrt((trace + np.sqrt(np.maximum(0, trace ** 2 - 4 * ratio ** 2))) / 2)
    low = np.divide(ratio, high, out=np.zeros_like(ratio), where=high > 0)
    stretch = np.maximum(high, np.divide(1, low, out=np.full_like(low, 1e9), where=low > 1e-9))
    worst = int(stretch.argmax())
    rows.append(dict(frame=frame, over=float(share[stretch > limit].sum()), stretch=float(stretch[worst]),
                     area=[float(ratio.min()), float(ratio.max())], folded=int((cosine(n) < -.5).sum()),
                     at=where(rest[tris[worst]].mean(0))))
    history = [*history[-2:], world]
    if run and len(history) == 3:
        change = np.linalg.norm(history[2] - 2 * history[1] + history[0], axis=1)
        vertex = int(change.argmax())
        motion.append(dict(frame=frame - 1, change=float(change[vertex]), at=where(rest[vertex])))
print('WORKSHOP_STRAIN ' + json.dumps(dict(
    object=name, reference='frame ' + rest_frame if rest_frame else 'the rest pose with shape keys muted',
    vertices=len(rest), triangles=len(tris), skipped=int((~good).sum()), size=size, frames=rows, motion=motion,
    numbered=visible is not None and bool((visible > 0).all()), linked=label is None, blocked=blocked_drivers(obj))))
'''

# frame_set applies camera-bound timeline markers, so each side is seen through the camera the edit really uses.
CUT_PROBE = BLOCKED_DRIVERS + r'''
import bpy, json, sys
import numpy as np

name, into, window, *wanted = sys.argv[sys.argv.index('--') + 1:]
window = int(window)
scene, layer, render = bpy.context.scene, bpy.context.view_layer, bpy.context.scene.render
aspect = render.resolution_x * render.pixel_aspect_x / (render.resolution_y * render.pixel_aspect_y)
fps = render.fps / render.fps_base

def carrier(key):
    obj, bone = layer.objects.get(key), None
    for i, char in enumerate(key):
        rig = None if obj or char != ':' else layer.objects.get(key[:i])
        if rig and rig.type == 'ARMATURE' and key[i + 1:] in rig.pose.bones:
            obj, bone = rig, key[i + 1:]
    if obj is None or not obj.visible_get():
        raise ValueError('Choose a visible object or Armature:Bone in the saved view layer: ' + key)
    return obj, bone

used = set()
# Clip space: x, y and z run from -w to w. One row per side of the view; the product is negative outside.
SIDES = np.array([(1, 0, 0, 1), (-1, 0, 0, 1), (0, 1, 0, 1), (0, -1, 0, 1), (0, 0, 1, 1), (0, 0, -1, 1)], dtype=np.float64)

def extent(rings):
    """Length of edges, area of faces: (..., corners, axes) in space or in the picture."""
    if rings.shape[-2] == 2:
        return np.linalg.norm(rings[..., 1, :] - rings[..., 0, :], axis=-1)
    a, b = rings[..., 1:-1, :] - rings[..., :1, :], rings[..., 2:, :] - rings[..., :1, :]
    if rings.shape[-1] == 2:
        return np.abs((a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]).sum(-1)) / 2
    return np.linalg.norm(np.cross(a, b).sum(-2), axis=-1) / 2

def cut(ring):
    """The part of one edge or face inside the view (Sutherland-Hodgman). Rows: x, y, z, w, then the place in space."""
    for side in SIDES:
        depth, kept = ring[:, :4] @ side, []
        for i in range(len(ring)):
            j = (i + 1) % len(ring)
            if depth[i] >= 0:
                kept.append(ring[i])
            if (depth[i] >= 0) != (depth[j] >= 0) and (i < j or len(ring) > 2):  # an edge has no way back
                kept.append(ring[i] + (ring[j] - ring[i]) * (depth[i] / (depth[i] - depth[j])))
        if len(kept) < 2:
            return None
        ring = np.array(kept)
    return ring

def in_view(xyzw, places, rings):
    """The share of the carrier that the picture shows, or the share of the picture that it fills if that is more."""
    out, corners = (xyzw @ SIDES.T < 0)[rings], np.c_[xyzw, places]
    whole = ~out.any((1, 2))
    pieces = [piece for ring in rings[~whole & ~out.all(1).any(1)] if (piece := cut(corners[ring])) is not None]
    flat = xyzw[:, :2] / np.where(xyzw[:, 3:] > 0, xyzw[:, 3:], 1)
    seen = extent(places[rings[whole]]).sum() + sum(extent(piece[:, 4:]) for piece in pieces)
    filled = extent(flat[rings[whole]]).sum() + sum(extent(piece[:, :2] / piece[:, 3:4]) for piece in pieces)
    return float(max(seen / extent(places[rings]).sum(), filled / (2 if rings.shape[1] == 2 else 4)))

def look(target, frame):
    obj, bone = target
    scene.frame_set(frame)
    graph = bpy.context.evaluated_depsgraph_get()
    camera = scene.camera and scene.camera.evaluated_get(graph)
    if not camera or camera.type != 'CAMERA' or camera.data.type == 'PANO':
        raise ValueError('Expected a perspective or orthographic camera at frame %d' % frame)
    used.add(scene.camera)
    seen = obj.evaluated_get(graph)
    points, share, rings = np.zeros((1, 3)), np.ones(1), None
    if bone:
        points[0] = (seen.pose.bones[bone].head + seen.pose.bones[bone].tail) / 2
    elif obj.type == 'MESH' and len(seen.data.vertices):
        points = np.empty(len(seen.data.vertices) * 3, dtype=np.float32)
        seen.data.vertices.foreach_get('co', points)
        points = points.reshape(-1, 3).astype(np.float64)
        places, share = points @ np.array(seen.matrix_world.to_3x3()).T, np.ones(len(points))
        seen.data.calc_loop_triangles()
        for rows, corners in ((seen.data.loop_triangles, 3), (seen.data.edges, 2)):
            rings = np.empty(len(rows) * corners, dtype=np.int32)
            rows.foreach_get('vertices', rings)
            rings = rings.reshape(-1, corners)
            size = extent(places[rings])
            if size.sum() > 0:  # weight by area: a densely meshed hand must not speak for the whole figure
                share = np.bincount(rings.reshape(-1), np.repeat(size, corners), len(points))
                break
            rings = None
    lens = camera.calc_matrix_camera(graph, x=render.resolution_x, y=render.resolution_y,
                                     scale_x=render.pixel_aspect_x, scale_y=render.pixel_aspect_y)
    clip = np.asarray(lens @ camera.matrix_world.normalized().inverted() @ seen.matrix_world, dtype=np.float64)
    xyzw = np.c_[points, np.ones(len(points))] @ clip.T
    if not np.isfinite(xyzw).all():
        raise ValueError('Non-finite carrier at frame %d' % frame)
    front = (xyzw[:, 3] > 1e-6) & (xyzw[:, 2] >= -xyzw[:, 3])  # not behind the camera or its near clip plane
    visible = in_view(xyzw, places, rings) if rings is not None else float((xyzw @ SIDES.T >= 0).all(1).mean())
    if not front.any():
        return dict(camera=scene.camera.name, visible=0.0)
    # Project the centre of the carrier and measure one unit there: a mesh that only turns neither slides nor grows.
    share = share[front] if share[front].sum() > 0 else None
    x, y, _, depth = np.average(xyzw[front], axis=0, weights=share)
    return dict(camera=scene.camera.name, centre=np.array([x / depth * aspect / 2, y / depth / 2]),  # frame heights, +x right, +y up
                size=float(abs(lens[1][1]) / depth), visible=visible)

def side(target, first, last):
    if first < scene.frame_start or last > scene.frame_end:
        return dict(missing='the window leaves the scene range %d-%d' % (scene.frame_start, scene.frame_end))
    a, b = look(target, first), look(target, last)
    if a['camera'] != b['camera']:
        return dict(missing='the shot is shorter than the window')
    if min(a['visible'], b['visible']) < .05:
        return dict(camera=a['camera'], missing='the carrier is out of frame')
    move = (b['centre'] - a['centre']) * fps / window
    return dict(camera=a['camera'], visible=min(a['visible'], b['visible']), velocity=move.tolist(), speed=float(np.hypot(*move)),
                zoom=float(np.log(b['size'] / a['size']) * fps / window),
                first=a['centre'].tolist(), last=b['centre'].tolist())

def active(frame):
    scene.frame_set(frame)
    return scene.camera and scene.camera.name

before, after = carrier(name), carrier(into or name)
wanted = sorted(set(map(int, wanted)))
cuts = wanted or [f for f in sorted({m.frame for m in scene.timeline_markers if m.camera})
                  if scene.frame_start < f <= scene.frame_end and active(f - 1) != active(f)]
rows = [{'frame': f, 'out': side(before, f - 1 - window, f - 1), 'in': side(after, f, f + window)} for f in cuts]
print('WORKSHOP_CUTS ' + json.dumps(dict(carrier=name, into=into or name, fps=fps, window=window, cuts=rows,
    blocked=blocked_drivers(before[0], after[0], scene, *used))))
'''

# Reads one still image and writes one new PNG. No scene is opened.
GRID_PROBE = r'''
import bpy, json, sys
import numpy as np

path, out, step, region, *marks = sys.argv[sys.argv.index('--') + 1:]
image = bpy.data.images.load(path)
width, height = image.size
if image.source != 'FILE' or not width or not height:
    raise ValueError('Not a readable still image')
art = np.empty(width * height * 4, dtype=np.float32)
image.pixels.foreach_get(art)
art = art.reshape(height, width, 4)[::-1]  # Blender stores the bottom row first
colour, alpha = art[..., :3], np.clip(art[..., 3:], 0, 1)
if image.is_float:
    colour = np.where(colour <= .0031308, colour * 12.92, 1.055 * np.maximum(colour, 1e-9) ** (1 / 2.4) - .055)
x0, y0, x1, y1 = map(int, region.split(',')) if region else (0, 0, width, height)
if not (0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height):
    raise ValueError('Region must lie inside %d x %d pixels' % (width, height))
art = (np.clip(colour, 0, 1) * alpha + .5 * (1 - alpha))[y0:y1, x0:x1]
span = max(art.shape[:2])
scale = min(16, 1400 // span) if span <= 1400 else 1400 / span  # below the size many viewers shrink silently

def resize(data, axis):
    at = (np.arange(max(1, round(data.shape[axis] * scale))) + .5) / scale - .5
    reach = [0] if scale >= 1 else np.linspace(-.5, .5, 2 * int(np.ceil(1 / scale)) + 1) / scale
    return sum(data.take(np.clip(np.rint(at + r), 0, data.shape[axis] - 1).astype(int), axis) for r in reach) / len(reach)

art = resize(resize(art, 0), 1)
nice = [n * 10 ** e for e in range(5) for n in (1, 2, 5)]
step = int(step) or next((n for n in nice if n * scale >= 55), nice[-1])
FONT = dict(zip('0123456789', ('111101101101111', '010110010010111', '111001111100111', '111001111001111',
                              '101101111001001', '111100111001111', '111100111101111', '111001010010010',
                              '111101111101111', '111101111001111')))
left, top = 66, 34
sheet = np.full((art.shape[0] + top, art.shape[1] + left, 3), .08, dtype=np.float32)
sheet[top:, left:] = art

def write(text, x, y, tint):
    for char in text:
        cell = np.array(list(FONT[char])).reshape(5, 3).repeat(3, 0).repeat(3, 1) == '1'
        area = sheet[y:y + 15, x:x + 9]
        area[cell[:area.shape[0], :area.shape[1]]] = tint
        x += 12

for vertical, (start, stop) in ((True, (x0, x1)), (False, (y0, y1))):
    for value in range(-(-start // step) * step, stop, step):
        at = int(round((value - start) * scale)) + (left if vertical else top)
        major = value // step % 5 == 0
        strip = sheet[top:, at:at + 1] if vertical else sheet[at:at + 1, left:]
        strip[:] = strip * (.35 if major else .6) + np.array((1, .25, .1) if major else (.1, .75, 1)) * (.65 if major else .4)
        tint, text = (1, .6, .4) if major else (.8, .9, 1), str(value)
        wide = len(text) * 12 - 3
        if not vertical:
            if major or step * scale > 18:
                write(text, left - 6 - wide, max(0, at - 7), tint)
        elif major or step * scale > wide + 14:
            write(text, min(at - wide // 2, sheet.shape[1] - wide), 10, tint)
for number, mark in enumerate(marks, 1):
    px, py = map(float, mark.split(','))
    if not (x0 <= px < x1 and y0 <= py < y1):
        raise ValueError('Mark %s lies outside the shown region' % mark)
    cx, cy = int((px - x0 + .5) * scale) + left, int((py - y0 + .5) * scale) + top
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for r in range(5, 26):  # the open centre keeps the feature visible
            y, x = cy + dy * r, cx + dx * r
            if top <= y < sheet.shape[0] and left <= x < sheet.shape[1]:
                sheet[max(top, y - 1):y + 2, max(left, x - 1):x + 2] = (1, 0, 1)
    write(str(number), min(cx + 10, sheet.shape[1] - 30), max(top, cy - 26), (1, 0, 1))
result = bpy.data.images.new('grid', sheet.shape[1], sheet.shape[0])
flat = np.ones((*sheet.shape[:2], 4), dtype=np.float32)
flat[..., :3] = sheet[::-1]
result.pixels.foreach_set(flat.ravel())
result.filepath_raw, result.file_format = out, 'PNG'
result.save()
print('WORKSHOP_GRID ' + json.dumps(dict(image=[width, height], region=[x0, y0, x1, y1], step=step, scale=scale)))
'''


OVERLAY_PROBE = r'''
import bpy, json, sys
import numpy as np

drawing, render, out, *frame = sys.argv[sys.argv.index('--') + 1:]
rx, ry, rs, rw, rh, gx, gy, gs, gw, gh = map(float, frame)  # middle of the anchors, mm per pixel, furthest anchor; drawing first

def load(path, right, bottom):
    image = bpy.data.images.load(path)
    width, height = image.size
    if image.source != 'FILE' or not width or not height:
        raise ValueError('Not a readable still image: ' + path)
    if right >= width or bottom >= height:
        raise ValueError('An anchor lies outside the %d x %d pixels of %s: are the two files swapped or resized?' % (width, height, path))
    art = np.empty(width * height * 4, dtype=np.float32)
    image.pixels.foreach_get(art)
    art = art.reshape(height, width, 4)[::-1]  # Blender stores the bottom row first
    colour, alpha = art[..., :3], np.clip(art[..., 3:], 0, 1)
    if image.is_float:
        colour = np.where(colour <= .0031308, colour * 12.92, 1.055 * np.maximum(colour, 1e-9) ** (1 / 2.4) - .055)
    return np.clip(colour, 0, 1) * alpha + 1 - alpha  # on white, so that line art without background keeps its lines

def around(data, reach):  # mean over a square, by running sums
    for axis in (0, 1):
        size = data.shape[axis]
        total = np.concatenate([np.zeros_like(data.take([0], axis)), np.cumsum(data, axis, dtype=np.float64)], axis)
        low, high = np.clip(np.arange(size) - reach, 0, size), np.clip(np.arange(size) + reach + 1, 0, size)
        data = (total.take(high, axis) - total.take(low, axis)) / (high - low).reshape([-1, 1] if axis == 0 else [1, -1])
    return data

light = load(drawing, rw, rh).mean(2)
ink = np.clip((around(light, max(3, max(light.shape) // 100)) - light) * 5, 0, 1)  # darker than its surroundings
sheet = load(render, gw, gh) * .75 + .2
ratio = gs / rs  # drawing pixels per render pixel, the same in both directions
rows, columns = np.arange(sheet.shape[0]), np.arange(sheet.shape[1])
lines = np.zeros(sheet.shape[:2])
steps = (np.arange(max(1, int(np.ceil(ratio)))) + .5) / max(1, int(np.ceil(ratio))) - .5
for dy in steps:
    for dx in steps:  # the darkest spot under a pixel: a thin line must not vanish when the drawing is larger
        y = np.rint((rows + dy - gy) * ratio + ry).astype(int)
        x = np.rint((columns + dx - gx) * ratio + rx).astype(int)
        valid = ((y >= 0) & (y < light.shape[0]))[:, None] & ((x >= 0) & (x < light.shape[1]))[None]
        found = ink[np.clip(y, 0, light.shape[0] - 1)[:, None], np.clip(x, 0, light.shape[1] - 1)[None]]
        lines = np.maximum(lines, found * valid)
lines = lines[..., None]
result = bpy.data.images.new('overlay', sheet.shape[1], sheet.shape[0])
flat = np.ones((*sheet.shape[:2], 4), dtype=np.float32)
flat[..., :3] = (sheet * (1 - lines) + np.array((.95, 0, .25)) * lines)[::-1]
result.pixels.foreach_set(flat.ravel())
result.filepath_raw, result.file_format = out, 'PNG'
result.save()
print('WORKSHOP_OVERLAY ' + json.dumps(dict(size=[sheet.shape[1], sheet.shape[0]], ratio=ratio,
      line_share=float((lines > .5).mean()))))
'''


INTAKE_PROBE = r'''
import bpy, json, os, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

path, only = sys.argv[sys.argv.index('--') + 1:]
kind = os.path.splitext(path)[1].lower()
if kind != '.blend':
    for item in list(bpy.data.objects):  # the startup cube is not part of the delivery
        bpy.data.objects.remove(item)
    {'.glb': bpy.ops.import_scene.gltf, '.gltf': bpy.ops.import_scene.gltf, '.obj': bpy.ops.wm.obj_import,
     '.fbx': bpy.ops.wm.fbx_import}[kind](filepath=path)
bpy.context.view_layer.update()


def components(count, edges):
    root = np.arange(count)
    while True:
        a, b = root[edges[:, 0]], root[edges[:, 1]]
        if (a == b).all():
            return root
        np.minimum.at(root, np.maximum(a, b), np.minimum(a, b))
        while (root[root] != root).any():
            root = root[root]


def spots(points, edges):
    # Connected edges form one place: the rim of a hole, or the outline of a sheet.
    if not len(edges):
        return []
    names, group = np.unique(components(len(points), edges)[edges[:, 0]], return_inverse=True)
    group, middle = group.reshape(-1), points[edges].mean(1)
    count = np.bincount(group)
    centre = np.stack([np.bincount(group, middle[:, axis]) / count for axis in range(3)], axis=1)
    return [dict(edges=int(count[i]), centre=centre[i].tolist()) for i in np.argsort(-count, kind='stable')]


def enclosed(tree, origin, step):
    # An oblique ray leaves a closed surface an odd number of times from inside.
    way, count, last = Vector((.5773, .6211, .5301)).normalized(), 0, None
    for _ in range(500):
        point, _, face, _ = tree.ray_cast(origin, way)
        if point is None:
            break
        count, last, origin = count + (face != last), face, point + way * step
    return count % 2 == 1


def hidden_alpha(obj):
    slots = np.empty(len(obj.data.polygons), dtype=np.int32)
    obj.data.polygons.foreach_get('material_index', slots)
    found = {}
    for slot in np.unique(slots):
        material = obj.material_slots[slot].material if slot < len(obj.material_slots) else None
        tree = material and material.node_tree
        for node in tree.nodes if tree else ():
            source = node.type == 'BSDF_PRINCIPLED' and node.inputs['Base Color'].links
            image = source and source[0].from_node.type == 'TEX_IMAGE' and source[0].from_node.image
            if image and image.name not in found and image.channels == 4 and image.size[0] and not node.inputs['Alpha'].links:
                pixels = np.empty(image.size[0] * image.size[1] * 4, dtype=np.float32)
                image.pixels.foreach_get(pixels)
                share = float((pixels[3::4] < .9).mean())
                if share > .001:
                    found[image.name] = share
    return [dict(image=name, share=share) for name, share in found.items()]


def stand_in(rig, bone):
    # The glTF exporter ties vertices without weights to an extra root joint of this name at the origin.
    return (bone.name == 'neutral_bone' and len(rig.data.bones) > 1 and not bone.parent and not bone.children
            and bone.head_local.length < 1e-6)


def follows(obj):
    """Which vertices follow a bone, and whether the stand-in holds any of the others."""
    rigs = [m.object for m in obj.modifiers if m.type == 'ARMATURE' and m.object and m.use_vertex_groups]
    if not rigs:
        return None, False
    bones = {b.name: stand_in(rig, b) for rig in rigs for b in rig.data.bones if b.use_deform}
    real, spare = ({g.index for g in obj.vertex_groups if bones.get(g.name) is spare} for spare in (False, True))
    bound = np.array([sum(g.weight for g in v.groups if g.group in real) > 1e-4 for v in obj.data.vertices])
    return bound, any(g.group in spare for v in obj.data.vertices if not bound[v.index] for g in v.groups)


def at_rest(objects):
    """Blender leaves hidden objects at zero after loading. Copies in a scratch scene, never saved, show where they belong."""
    if not objects:
        return {}
    desk = bpy.data.scenes.new('workshop')
    twins = {obj: obj.copy() for obj in objects}
    for twin in twins.values():
        twin.hide_viewport = False
        desk.collection.objects.link(twin)
    desk.frame_set(scene.frame_current)  # only a change of frame evaluates animation
    graph = desk.view_layers[0].depsgraph
    return {obj: twin.evaluated_get(graph).matrix_world.copy() for obj, twin in twins.items()}


scene = bpy.context.scene
copies = {}  # first position and number of the instances that a collection or a modifier shows
for one in bpy.context.evaluated_depsgraph_get().object_instances:
    source = one.object.original if one.is_instance else None
    if source and source.type == 'MESH' and source != one.parent.original:  # the same object: made by its own modifier
        copies.setdefault(source, [one.matrix_world.copy(), 0])[1] += 1
meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.polygons]
shapes = {b.custom_shape for rig in bpy.data.objects if rig.pose for b in rig.pose.bones}  # drawn instead of bones
if kind != '.blend':
    meshes = [o for o in meshes if o not in shapes]  # the importer made them
members = {*scene.objects, *copies}
found = [o for o in meshes if (o.name == only if only else o in members and (o in copies or o.visible_get() or o not in shapes))]
left_out = [] if only else [o.name for o in meshes if o not in found]
if not found:
    raise ValueError('No mesh object named %s' % only if only else 'No mesh with faces in this file' if not left_out else
                     'No mesh with faces in this scene. Elsewhere in the file (--mesh NAME): ' + ', '.join(left_out[:12]))
found.sort(key=lambda o: o not in copies and not o.visible_get())  # what the scene shows comes first
unseen = at_rest([o for o in found if o not in copies and not o.visible_get()])
rows = []
for obj in found:
    first, instances = copies.get(obj, (None, 0))
    matrix = obj.matrix_world if obj.visible_get() else first or unseen[obj]
    mesh = obj.data
    raw = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get('co', raw)
    raw = raw.reshape(-1, 3)
    broken = ~np.isfinite(raw).all(1)
    raw[broken] = raw[~broken][0] if not broken.all() else 0
    matrix = np.array(matrix, dtype=np.float64)  # single precision flips the volume sign of tiny parts
    if not np.isfinite(matrix).all():
        raise ValueError('Object %s has no valid position, rotation or scale' % obj.name)
    points, joined = np.unique(raw, axis=0, return_inverse=True)  # seam copies share the exact position
    joined = joined.reshape(-1)
    points = points.astype(np.float64) @ matrix[:3, :3].T + matrix[:3, 3]
    mesh.calc_loop_triangles()
    own = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
    mesh.loop_triangles.foreach_get('vertices', own)
    own = own.reshape(-1, 3)
    sound = ~broken[own].any(1)
    own = own[sound] if sound.any() else own  # corners as vertices of the file
    if np.linalg.det(matrix[:3, :3]) < 0:
        own = own[:, ::-1]
    tris = joined[own]  # the same corners as positions
    low, high = points[tris].reshape(-1, 3).min(0), points[tris].reshape(-1, 3).max(0)
    size = float((high - low).max()) or 1.0
    near = points - low
    a, b, c = (near[tris[:, i]] for i in range(3))
    normal = np.cross(b - a, c - a)
    area = np.linalg.norm(normal, axis=1) / 2
    solid = area > size * size * 1e-12
    # Two faces belong together if they share a vertex of the file or a whole edge in space. Shells that only touch stay apart.
    side = np.sort(np.concatenate([tris[solid][:, pair] for pair in ([0, 1], [1, 2], [2, 0])]), axis=1).astype(np.int64)
    key, face = side[:, 0] * len(points) + side[:, 1], np.tile(np.flatnonzero(solid), 3)
    order = np.argsort(key, kind='stable')
    key, face = key[order], face[order]
    same = key[1:] == key[:-1]
    start = np.flatnonzero(np.r_[True, ~same][:len(key)])
    edges, uses = np.c_[key[start] // len(points), key[start] % len(points)], np.diff(np.r_[start, len(key)])
    # Two neighbors that face the same way run along their edge in opposite directions.
    ahead = np.concatenate([tris[solid][:, i] < tris[solid][:, j] for i, j in ((0, 1), (1, 2), (2, 0))])[order]
    turned = (uses == 2) & (ahead[start] == ahead[np.minimum(start + 1, len(key) - 1)])
    linked = own[solid] if solid.any() else own
    seams = np.c_[own[face[1:][same], 0], own[face[:-1][same], 0]]
    root = components(len(mesh.vertices), np.concatenate([linked[:, :2], linked[:, 1:], seams]))
    names, part = np.unique(root[own[:, 0]], return_inverse=True)
    part = part.reshape(-1)
    share = np.bincount(part, area, len(names))
    share = share / (share.sum() or 1)
    owner = part[face[start]]
    opened, crowded = (np.bincount(owner[mask], minlength=len(names)) for mask in (uses == 1, uses > 2))
    borders, crowds, flips = (spots(points, edges[mask]) for mask in (uses == 1, uses > 2, turned))
    volume = np.bincount(part, (a * np.cross(b, c)).sum(1) / 6, len(names))
    closed = (opened == 0) & (crowded == 0)
    sort = np.argsort(part, kind='stable')
    first = np.searchsorted(part[sort], np.arange(len(names)))
    owned = [np.unique(pile) for pile in np.split(tris[sort], first[1:])]
    floor, roof = np.minimum.reduceat(near[tris[sort]].min(1), first), np.maximum.reduceat(near[tris[sort]].max(1), first)
    inside = np.zeros(len(names), dtype=bool)
    for big in np.argsort(-share):
        if share[big] < .05:
            break
        within = np.flatnonzero((floor > floor[big]).all(1) & (roof < roof[big]).all(1) & ~inside)
        if closed[big] and len(within):
            tree = BVHTree.FromPolygons(near.tolist(), tris[(part == big) & solid].tolist())
            for i in within:
                probe = near[owned[i][np.linspace(0, len(owned[i]) - 1, 5).astype(int)]]
                inside[i] = all(enclosed(tree, Vector(p), size * 1e-5) for p in probe)
    bound, spare = follows(obj)
    row = dict(object=obj.name, visible=obj.visible_get(), instances=instances, triangles=len(mesh.loop_triangles), vertices=len(mesh.vertices),
               broken=int(broken.sum()), copies=max(0, int((~broken).sum()) - len(points)), faceless=len(points) - len(np.unique(tris)),
               size=(high - low).tolist(), lowest=float(low[2]), uv_layers=len(mesh.uv_layers),
               materials=len(mesh.materials), hidden_alpha=hidden_alpha(obj), zero_area=int((~solid).sum()),
               unweighted=None if bound is None else int((~bound).sum()), stand_in=spare, borders=borders, crowds=crowds, flips=flips, stray=[], parts=[])
    loose = np.zeros(len(points), dtype=bool)
    if bound is not None:
        loose[joined[~bound]] = True
    count = np.bincount(part, minlength=len(names))
    for i in np.argsort(-share):
        spot = points[owned[i]]
        row['parts'].append(dict(share=float(share[i]), centre=((spot.min(0) + spot.max(0)) / 2).tolist(), triangles=int(count[i]),
                                 open_edges=int(opened[i]), crowded_edges=int(crowded[i]),
                                 inside=bool(inside[i]), inverted=bool(closed[i] and not inside[i] and volume[i] < 0),
                                 unweighted=int(loose[owned[i]].sum())))
        if loose[owned[i]].any():
            row['stray'].append(dict(vertices=int(loose[owned[i]].sum()), centre=spot[loose[owned[i]]].mean(0).tolist()))
    row['stray'].sort(key=lambda spot: -spot['vertices'])
    rows.append(row)
home = found[0].users_scene if only and found[0] not in members else ()
unit = (home[0] if home else scene).unit_settings
print('WORKSHOP_INTAKE ' + json.dumps(dict(objects=rows, left_out=left_out, unit='m' if unit.system != 'NONE' and abs(unit.scale_length - 1) < 1e-6 else 'units')))
'''


LAYERS_PROBE = BLOCKED_DRIVERS + r'''
import bpy, json, os, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

path, count, reach, frames, inner, *outer = sys.argv[sys.argv.index('--') + 1:]
kind = os.path.splitext(path)[1].lower()
if kind != '.blend':
    for item in list(bpy.data.objects):  # the startup cube is not part of the delivery
        bpy.data.objects.remove(item)
    {'.glb': bpy.ops.import_scene.gltf, '.gltf': bpy.ops.import_scene.gltf, '.obj': bpy.ops.wm.obj_import,
     '.fbx': bpy.ops.wm.fbx_import}[kind](filepath=path)
scene = bpy.context.scene


def triangles(names):
    # World positions of every triangle whose object or material has one of these names, as the viewport shows it.
    found, known, hit = [], set(), set()
    graph = bpy.context.evaluated_depsgraph_get()
    for one in graph.object_instances:
        obj = one.object
        if obj.type not in ('MESH', 'CURVE', 'SURFACE', 'META', 'FONT'):
            continue
        mesh = obj.to_mesh()
        if mesh is None or not len(mesh.polygons):
            obj.to_mesh_clear()
            continue
        name, slots = obj.original.name, [slot.material.original.name if slot.material else '' for slot in obj.material_slots]
        known |= {name, *slots} - {''}
        wanted = [name in names or slot in names for slot in slots or ['']]
        hit |= names & {name, *slots}
        if any(wanted):
            for source in (obj, one.parent, one.instance_object):    # a driver may sit on what places the copy
                if source:
                    used[source.original.name_full] = source.original
            mesh.calc_loop_triangles()
            tris = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
            slot = np.empty(len(mesh.loop_triangles), dtype=np.int32)
            points = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
            mesh.loop_triangles.foreach_get('vertices', tris)
            mesh.loop_triangles.foreach_get('material_index', slot)
            mesh.vertices.foreach_get('co', points)
            matrix = np.array(one.matrix_world, dtype=np.float64)
            points = points.reshape(-1, 3).astype(np.float64) @ matrix[:3, :3].T + matrix[:3, 3]
            corners = points[tris.reshape(-1, 3)[np.array(wanted)[np.clip(slot, 0, len(wanted) - 1)]]]
            if np.linalg.det(matrix[:3, :3]) < 0:
                corners = corners[:, ::-1]
            found.append(corners[np.isfinite(corners).all((1, 2))])
        obj.to_mesh_clear()
    if names - hit:
        raise ValueError('Not visible in this scene: %s. Objects and materials: %s' % (
            ', '.join(sorted(names - hit)), ', '.join(sorted(known)[:30]) or 'none'))
    found = np.concatenate(found)
    if not len(found):
        raise ValueError('No faces in ' + ', '.join(sorted(names)))
    return found


def tree(corners):
    return BVHTree.FromPolygons(corners.reshape(-1, 3).tolist(), np.arange(len(corners) * 3).reshape(-1, 3).tolist(), all_triangles=True)


used, thick = {}, []
for obj in list(bpy.data.objects):    # cloth with thickness: only its outer side can come through, the inner wall would look covered
    if obj.type == 'MESH' and obj.is_editable and (obj.name == inner or any(slot.material and slot.material.name == inner for slot in obj.material_slots)):
        for solid in list(obj.modifiers):
            if solid.type == 'SOLIDIFY' and solid.show_viewport:
                outside = max(solid.thickness * (1 + solid.offset) / 2, -solid.thickness * (1 - solid.offset) / 2)
                solid.show_viewport = False
                group = solid.vertex_group if solid.vertex_group in obj.vertex_groups else ''
                least = solid.thickness_vertex_group if group else 0    # Factor: this share of the thickness ignores the weights
                for share, name in ((1 - least, group), (least, '')):
                    if share:
                        shift = obj.modifiers.new('Outer side', 'DISPLACE')
                        shift.strength, shift.mid_level = outside * share, 0
                        shift.vertex_group, shift.invert_vertex_group = name, solid.invert_vertex_group
                        obj.modifiers.move(len(obj.modifiers) - 1, obj.modifiers.find(solid.name))
                thick.append(obj.name)

rows, limit = [], float(reach)
for frame in map(int, frames.split(',') if frames else [scene.frame_current]):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    part, cover = triangles({inner}), triangles(set(outer))
    middle = part.reshape(-1, 3).min(0)  # near zero, because the search tree works in single precision
    part, cover = part - middle, cover - middle
    size = float(np.ptp(part.reshape(-1, 3), axis=0).max())
    deep = limit or size * .02
    skin, cloth, step = tree(part), tree(cover), size * 1e-5
    low, high = cover.reshape(-1, 3).min(0) - deep, cover.reshape(-1, 3).max(0) + deep
    near = part[(part.max(1) >= low).all(1) & (part.min(1) <= high).all(1)]
    normal = np.cross(near[:, 1] - near[:, 0], near[:, 2] - near[:, 0])
    area = np.linalg.norm(normal, axis=1)
    near, normal, area = near[area > 0], normal[area > 0] / area[area > 0][:, None], area[area > 0]
    if not len(near):
        raise ValueError('These parts are further apart than %.3g at frame %d' % (deep, frame))
    random = np.random.default_rng(0)
    pick = np.searchsorted(np.cumsum(area) / area.sum(), (np.arange(int(count)) + .5) / int(count)).clip(0, len(area) - 1)
    a, b = random.random((2, int(count)))
    a, b = np.where(a + b > 1, 1 - a, a), np.where(a + b > 1, 1 - b, b)
    points = near[pick, 0] + (near[pick, 1] - near[pick, 0]) * a[:, None] + (near[pick, 2] - near[pick, 0]) * b[:, None]
    covered, gap, through, touching, hidden = 0, deep, [], 0, []
    for point, way in zip(points.tolist(), normal[pick].tolist()):
        point, way = Vector(point), Vector(way)
        ahead = cloth.ray_cast(point - way * step, way, deep + step)[3]
        if ahead is not None:
            covered, gap = covered + 1, min(gap, max(0, ahead - step))
            touching += ahead < 2 * step
            continue
        behind = cloth.ray_cast(point, -way, deep)[3]
        if behind is not None:    # another wall of the part in between: the lining of thick cloth, or the far side of a finger
            wall = skin.ray_cast(point - way * step, -way, behind)[3]
            (through if wall is None else hidden).append((behind if wall is None else wall, *(point + Vector(middle))))
    through.sort(reverse=True)
    hidden.sort()
    spots = []
    for depth, *place in through:
        if all(np.linalg.norm(np.subtract(place, one['at'])) > size * .1 for one in spots):
            spots.append(dict(depth=depth, at=place))
    rows.append(dict(frame=frame, reach=deep, covered=covered / len(points), through=len(through) / len(points), touching=touching / len(points),
                     hidden=len(hidden) / len(points), wall=hidden[len(hidden) // 2] if hidden else None,
                     deepest=through[0][0] if through else 0, gap=gap if covered else None, spots=spots[:3], more=max(0, len(spots) - 3)))
unit = scene.unit_settings
print('WORKSHOP_LAYERS ' + json.dumps(dict(inner=inner, outer=outer, points=int(count), frames=rows, blocked=blocked_drivers(*used.values()), range=[scene.frame_start, scene.frame_end], thick=thick,
      unit='m' if unit.system != 'NONE' and abs(unit.scale_length - 1) < 1e-6 else 'units')))
'''


# The sole is measured, not the bone: a foot may roll over heel and toes, and whatever touches the floor must stand still.
FEET_PROBE = BLOCKED_DRIVERS + r'''
import bpy, json, os, re, sys
import numpy as np

path, rig_name, floor, start, end, count, *names = sys.argv[sys.argv.index('--') + 1:]
clips, names, floor = names[:int(count)], names[int(count):], float(floor)
kind = os.path.splitext(path)[1].lower()
if kind != '.blend':
    for item in list(bpy.data.objects):  # the startup cube is not part of the delivery
        bpy.data.objects.remove(item)
    {'.glb': bpy.ops.import_scene.gltf, '.gltf': bpy.ops.import_scene.gltf, '.fbx': bpy.ops.wm.fbx_import}[kind](filepath=path)
scene, layer = bpy.context.scene, bpy.context.view_layer
stance = {bone: bone.matrix_basis.copy() for obj in bpy.data.objects if obj.pose for bone in obj.pose.bones}
layer.update()
skins = {}
for obj in bpy.context.visible_objects:
    carrier = obj.parent if obj.parent_type == 'BONE' else obj.find_armature()  # a hard shoe can hang on its bone without weights
    if obj.type == 'MESH' and obj.data.polygons and carrier:
        skins.setdefault(carrier, []).append(obj)
if rig_name:
    skins = {rig: found for rig, found in skins.items() if rig.name == rig_name}
if names:
    skins = {rig: found for rig, found in skins.items() if all(n in rig.data.bones for n in names)}
if len(skins) != 1:
    raise ValueError('Name one armature with --rig that moves a visible mesh and has these bones: ' + ', '.join(r.name for r in skins)
                     if skins else 'No armature with these bones moves a visible mesh')
(rig, skins), = skins.items()
used = {o.vertex_groups[i].name for o in skins for i in {g.group for v in o.data.vertices for g in v.groups if g.weight > .01}}
used |= {o.parent_bone for o in skins if o.parent_type == 'BONE'}


def curves(action):
    return [c for part in action.layers for strip in part.strips for bag in strip.channelbags for c in bag.fcurves]


def family(bone):
    return {b.name for b in (bone, *bone.children_recursive)} & used


if not names:
    likely = [b for b in rig.data.bones if b.use_deform and re.search('foot|fuss|fu\u00df|ankle|hoof|paw', b.name, re.I) and family(b)]
    names = [b.name for b in likely if not any(p in likely for p in b.parent_recursive)]
feet = {n: family(rig.data.bones[n]) for n in names}
if not names or not all(feet.values()):
    raise ValueError('Name the bones that move the skin of the feet. Bones with skin: ' + ', '.join(sorted(used & set(rig.data.bones.keys()))[:60]))
if kind != '.blend' and not clips:
    clips = [a.name for a in bpy.data.actions if any('pose.bones' in c.data_path for c in curves(a))]
rate = scene.render.fps / scene.render.fps_base
heights = [(o.matrix_world @ v.co).z for o in skins for v in o.data.vertices]  # as modelled, not as posed
size = max(heights) - min(heights) or 1


def soles(obj, mesh):
    # Vertices that follow a foot by more than half. Modifiers hand the groups on to new vertices.
    group = {g.index: g.name for g in obj.vertex_groups}
    owner = np.full(len(mesh.vertices), -1)
    if obj.parent_type == 'BONE':
        return owner + sum((i + 1) * (obj.parent_bone in bones) for i, bones in enumerate(feet.values()))
    for v in mesh.vertices:
        for i, bones in enumerate(feet.values()):
            if sum(g.weight for g in v.groups if group.get(g.group) in bones) > .5:
                owner[v.index] = i
    return owner


def shape():
    graph, parts = bpy.context.evaluated_depsgraph_get(), []
    for obj in skins:
        shown = obj.evaluated_get(graph)
        xyz = np.empty(len(shown.data.vertices) * 3, dtype=np.float32)
        shown.data.vertices.foreach_get('co', xyz)
        matrix = np.asarray(shown.matrix_world, dtype=np.float64)
        parts.append(xyz.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3])
        if obj not in owners:
            owners[obj] = soles(obj, shown.data)
        if len(owners[obj]) != len(parts[-1]):
            raise ValueError('The vertex count of %s changes during the clip; inspect its modifiers' % obj.name)
    return parts


def step(a, b):
    # How the touching patch moves and turns, and its outline seen from its middle.
    middle = a.mean(0)
    p, q = a - middle, b - b.mean(0)
    turn = float(np.arctan2((p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]).sum(), (p * q).sum()))
    c, s = np.cos(turn), np.sin(turn)
    move = np.median(b - middle - p @ np.array([[c, s], [-s, c]]), axis=0)
    ways = np.arange(16) * np.pi / 8
    return dict(middle=middle.tolist(), move=move.tolist(), turn=turn, patch=p[(p @ np.array([np.cos(ways), np.sin(ways)])).argmax(0)].tolist())


rows, skipped = [], []
for clip in clips or [None]:
    owners = {}
    if clip is not None:
        action = bpy.data.actions.get(clip)
        if action is None:
            raise ValueError('No clip named %s. In this file: %s' % (clip, ', '.join(bpy.data.actions.keys()[:40])))
        for bone in rig.pose.bones:  # nothing may be left over from the clip before
            bone.matrix_basis = stance[bone]
        data = rig.animation_data or rig.animation_data_create()
        data.use_nla, data.action = False, action
        if data.action_slot is None and data.action_suitable_slots:
            data.action_slot = data.action_suitable_slots[0]
        if data.action_slot is None:
            skipped.append('%s belongs to something else than %s' % (clip, rig.name))
            continue
    span = action.frame_range if clip is not None else (scene.frame_start, scene.frame_end)
    frames = list(range(int(start or np.ceil(span[0] - .001)), int(end or np.floor(span[1] + .001)) + 1))  # a 30 fps file has keys between frames
    if not 2 <= len(frames) <= 600:
        skipped.append('%s has %d frame%s, choose 2 to 600 with --range' % (clip or 'the scene', len(frames), 's' * (len(frames) != 1)))
        continue
    before, steps, lows = None, [], []
    for frame in frames:
        scene.frame_set(frame)
        parts = shape()
        if not all(np.isfinite(p).all() for p in parts):
            raise ValueError('Invalid vertex positions at frame %d' % frame)
        points = np.concatenate(parts)
        owner = np.concatenate([owners[obj] for obj in skins])
        now = [points[owner == i] for i in range(len(feet))]
        if not all(map(len, now)):
            raise ValueError('No vertex follows %s by more than half' % names[[bool(len(n)) for n in now].index(False)])
        lows.append([float(n[:, 2].min()) - floor for n in now])
        if before is None:
            first, upper = points, points[:, 2] > (points[:, 2].min() + points[:, 2].max()) / 2  # swinging legs are not travel
        if before is not None:
            row = []
            for a, b in zip(before, now):
                down = np.maximum(a[:, 2], b[:, 2]) < floor + size * .004
                row.append(step(a[down, :2], b[down, :2]) if down.any() else None)
            steps.append(row)
        before = now
    rows.append(dict(clip=clip, frames=frames, lows=lows, steps=steps, travel=(np.median((points - first)[upper, :2], axis=0) / (len(frames) - 1)).tolist()))
if not rows:
    raise ValueError('Nothing measured: ' + '; '.join(skipped))
unit = scene.unit_settings
print('WORKSHOP_FEET ' + json.dumps(dict(skipped=skipped, rig=rig.name, feet=names, height=size, rate=rate, clips=rows, blocked=blocked_drivers(rig, *skins),
      unit='m' if unit.system != 'NONE' and abs(unit.scale_length - 1) < 1e-6 else 'units')))
'''


def scene_probe(args, marker, script, values, target=None):
    exe = find_blender(args.exe)
    scene = args.file.resolve(strict=True)
    if not scene.is_file() or scene.suffix.lower() != '.blend':
        raise ValueError('Expected a local .blend file')
    return _probe(exe, marker, [str(scene), '--python-expr', script, '--', args.mesh if target is None else target, *values])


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


def _limit(value, low, what):
    if not math.isfinite(value) or value < low:
        raise ValueError(f'Expected a finite {what} of at least {low:g}')
    return value


SURFACE_SHARE = .01  # of the reference area
ABRUPT = 5           # times the clip's median peak acceleration, and at least 0.1% of the mesh size


def readable(lines):
    """Names come from the file. A line break or control code in one must not look like another line of the report."""
    return '\n'.join(''.join(c if c.isprintable() else c.encode('unicode_escape').decode() for c in line) for line in lines)


def blocked_note(report):
    names = report['blocked']
    more = f' and {len(names) - 2} more' if len(names) > 2 else ''
    return [f"CHECK drivers: {', '.join(names[:2])}{more} not evaluated. A driver that needs Python stays off here: "
            'bake its motion to keys in a copy and measure that.'] if names else []


def strain_report(args):
    limit = _limit(args.limit, 1.01, 'stretch limit')
    if args.range and args.range[0] > args.range[1]:
        raise ValueError('Expected --range START END in playback order')
    ends = map(str, args.range) if args.range else ('', '')
    rest = '' if args.rest is None else str(args.rest)
    report = scene_probe(args, 'WORKSHOP_STRAIN ', STRAIN_PROBE, [rest, *ends, str(limit), *map(str, args.frames or ())])
    motion = report['motion']
    # Held poses do not define what is usual. A few changing frames in a still clip are events, not a rhythm.
    changes = sorted(row['change'] for row in motion if row['change'] > report['size'] * 1e-5)
    usual = changes[len(changes) // 2] if len(changes) > max(3, len(motion) // 10) else 0
    peaks = []
    for row in motion:
        if row['change'] >= max(ABRUPT * usual, report['size'] * .001):
            if peaks and row['frame'] - peaks[-1][-1]['frame'] == 1:
                peaks[-1].append(row)
            else:
                peaks.append([row])
    abrupt = [max(group, key=lambda row: row['change']) for group in peaks]
    report.update(limit=limit, usual_change=usual, abrupt=abrupt)
    worst = max(report['frames'], key=lambda row: (row['over'], row['stretch']))
    failed = worst['over'] > SURFACE_SHARE or bool(abrupt) or bool(report['blocked'])
    peak = 'collapsed' if worst['stretch'] > 99 else f"{worst['stretch']:.3g}x"
    folded = max(row['folded'] for row in report['frames'])

    def near(row):
        return ', '.join(row['at']['groups']) or 'rest position ' + ' '.join(map(str, row['at']['rest']))

    lines = [f"{report['object']}: {report['triangles']} triangles, {len(report['frames'])} frames against {report['reference']}",
             *blocked_note(report),
             f"{'CHECK' if worst['over'] > SURFACE_SHARE else 'OK'} surface: {worst['over']:.1%} stretched or squashed beyond "
             f"{limit:g}x at frame {worst['frame']}; worst triangle {peak} near {near(worst)}"]
    if motion:
        for row in abrupt[:8]:
            times = f"{row['change'] / usual:.0f}x the usual change" if usual else 'in an otherwise steady clip'
            lines.append(f"CHECK motion: abrupt at frame {row['frame']}, {times}, near {near(row)}")
        if len(abrupt) > 8:
            lines.append(f'... and {len(abrupt) - 8} more abrupt frames (--json)')
        if not abrupt:
            lines.append(f'OK motion: no frame above {ABRUPT}x the usual change')
    else:
        lines.append('Motion not measured: needs at least three consecutive frames (--range).')
    if not report['numbered']:
        lines.append('Not checked: whether a modifier swaps the visible part. ' + (
            'The object is linked; make it local in a copy.' if report['linked'] else
            'Some of the geometry comes from elsewhere, so its vertices cannot be followed.'))
    lines += [f'Folded edges: up to {folded} (some are normal in a deep crease)' if folded else 'Folded edges: none',
              'Evaluated viewport mesh, not a render. It finds the place to look; it does not judge the look.']
    return report, failed, lines


STILL = .05  # frame heights per second: below this the carrier counts as resting
ZOOM = .1  # natural logarithm of the scale change per second: below this the camera neither pushes nor pulls


def cut_verdict(row):
    a, b = row['out'], row['in']
    for side, when in ((a, 'before'), (b, 'after')):
        if 'missing' in side:
            return 'SKIP', f"{side['missing']} {when} the cut"
    notes = []
    slides, zooms = [side['speed'] >= STILL for side in (a, b)], [abs(side['zoom']) >= ZOOM for side in (a, b)]
    if all(slides):
        cosine = sum(p * q for p, q in zip(a['velocity'], b['velocity'])) / (a['speed'] * b['speed'])
        ratio = b['speed'] / a['speed']
        if cosine < .7:
            notes.append('screen direction ' + ('reverses' if cosine < 0 else 'turns'))
        if not .5 <= ratio <= 2:
            notes.append(f'speed changes to {ratio:.2g}x')
    elif any(slides):
        notes.append('motion ' + ('stops' if slides[0] else 'starts') + ' at the cut')
    if all(zooms):
        ratio = b['zoom'] / a['zoom']
        if ratio < 0:
            notes.append('a push is answered by a pull' if a['zoom'] > 0 else 'a pull is answered by a push')
        elif not .5 <= ratio <= 2:
            notes.append(f"the {'push' if a['zoom'] > 0 else 'pull'} changes to {ratio:.2g}x its rate")
    elif any(zooms) and not all(slides):  # beside a matched slide a one-sided drift in size is not the main movement
        one = a if zooms[0] else b
        notes.append(f"{'a push' if one['zoom'] > 0 else 'a pull'} {'stops' if zooms[0] else 'starts'} at the cut")
    return ('CHECK' if notes else 'MATCH' if any(slides) or any(zooms) else 'HOLD'), '; '.join(notes)


def cuts_report(args):
    if args.window < 1:
        raise ValueError('Expected a window of at least one frame')
    report = scene_probe(args, 'WORKSHOP_CUTS ', CUT_PROBE,
                         [args.into or '', str(args.window), *map(str, args.at or ())], args.carrier)
    if not report['cuts']:
        raise ValueError('No camera change found. Bind cameras to timeline markers inside the frame range, or use --at.')
    ways = ('right', 'up-right', 'up', 'up-left', 'left', 'down-left', 'down', 'down-right')

    def move(side):
        if 'missing' in side:
            return '-'
        words = []
        if side['speed'] >= STILL:
            x, y = side['velocity']
            words.append(f"{side['speed']:.2f} {ways[round(math.atan2(y, x) / (math.pi / 4)) % 8]}")
        if abs(side['zoom']) >= ZOOM:
            words.append(f"{'push' if side['zoom'] > 0 else 'pull'} {math.exp(abs(side['zoom'])):.2f}x")
        return ' + '.join(words) or 'still'

    lines = [f"{report['carrier']}{' into ' + args.into if args.into else ''} at {report['fps']:g} fps, "
             f"{report['window']} frames each side; frame heights and size change per second"]
    for row in report['cuts']:
        row['status'], row['note'] = cut_verdict(row)
        if row['status'] != 'SKIP':
            row['jump'] = [b - a for a, b in zip(row['out']['last'], row['in']['first'])]
        cameras = ' > '.join(side.get('camera', '?') for side in (row['out'], row['in']))
        lines.append(f"{row['status']} frame {row['frame']} ({cameras}): {move(row['out'])} > {move(row['in'])}"
                     + (f"; {row['note']}" if row['note'] else ''))
    if all(row['status'] == 'SKIP' for row in report['cuts']):
        raise ValueError(readable(['No cut could be measured.', *lines[1:]]))
    lines[1:1] = blocked_note(report)
    lines += ['Projected motion only: no occlusion, light or story. A deliberate contrast may break the match.']
    return report, bool(report['blocked']) or any(row['status'] == 'CHECK' for row in report['cuts']), lines


def _new_png(path, write):
    """Reserve the name, let Blender write the picture, and leave nothing behind if that fails."""
    out = path.parent.resolve() / path.name
    try:
        if out.suffix.lower() != '.png':
            raise FileNotFoundError
        if out.is_symlink():    # Windows would create the file the link points to
            raise FileExistsError
        out.open('xb').close()  # neither a file nor a link that appears meanwhile is replaced
    except (FileExistsError, FileNotFoundError):
        if out.is_file() and not out.stat().st_size:
            raise ValueError(f'{out} is empty: another run is writing it or was interrupted. Delete it or choose a new name') from None
        raise ValueError('Name a new .png in an existing folder; nothing is overwritten') from None
    try:
        report = write(str(out))
        if not out.stat().st_size:
            raise ValueError('Blender did not write the picture')
    except BaseException:
        out.unlink(missing_ok=True)
        raise
    report['out'] = str(out)
    return report


def grid_report(args):
    exe = find_blender(args.exe)
    image = args.image.resolve(strict=True)
    if args.step < 0 or not all(math.isfinite(value) for mark in args.mark for value in mark):
        raise ValueError('Use a positive step and finite marks')
    region = ','.join(map(str, args.region or ()))
    report = _new_png(args.out, lambda out: _probe(exe, 'WORKSHOP_GRID ', [
        '--python-expr', GRID_PROBE, '--', str(image), out, str(args.step), region, *(f'{x},{y}' for x, y in args.mark)]))
    x0, y0, x1, y1 = report['region']
    lines = [f"Wrote {report['out']}",
             f"{x1 - x0} x {y1 - y0} px from ({x0}, {y0}) of a {report['image'][0]} x {report['image'][1]} px image, "
             f"a line every {report['step']} px, shown at {report['scale']:.3g}x",
             'Labels are pixels of the original file, origin top left, y down, as in fit.']
    if report['scale'] < 1:
        lines.append('This view is reduced: read positions from a smaller --region.')
    return report, False, lines


def overlay_report(args, job):
    """The lines of the drawing over the render, moved and scaled only by the two anchors of the fit file."""
    exe = find_blender(args.exe)
    drawing, render = (path.resolve(strict=True) for path in args.images)
    frames = [(*_frame(job[key], job['span_mm'], key)[:3], *map(max, zip(*job[key]))) for key in ('reference_px', 'render_px')]
    report = _new_png(args.overlay, lambda out: _probe(exe, 'WORKSHOP_OVERLAY ', [
        '--python-expr', OVERLAY_PROBE, '--', str(drawing), str(render), out, *(repr(float(v)) for frame in frames for v in frame)]))
    lines = [f"Wrote {report['out']}: lines of the drawing in red over the render, one scale ({1 / report['ratio']:.3g}x), no stretching"]
    if report['line_share'] < .0005:
        lines.append('Hardly any line found: the drawing has no dark contours, or it is another file.')
    return report, lines


def layers_report(args):
    exe = find_blender(args.exe)
    file = args.file.resolve(strict=True)
    if not file.is_file() or file.suffix.lower() not in ('.blend', '.glb', '.gltf', '.obj', '.fbx'):
        raise ValueError('Expected a local .blend, .glb, .gltf, .obj or .fbx file')
    if args.part in args.cover:
        raise ValueError('Name two different parts')
    if not 100 <= args.points <= 1_000_000:
        raise ValueError('Expected 100 to 1000000 points')
    reach = _limit(args.reach, 0, 'reach')
    scene = [str(file)] if file.suffix.lower() == '.blend' else []
    frames = ','.join(map(str, dict.fromkeys(args.frames or ())))
    report = _probe(exe, 'WORKSHOP_LAYERS ', [*scene, '--python-expr', LAYERS_PROBE, '--', str(file), str(args.points), repr(reach), frames,
                                              args.part, *args.cover])
    unit, rows = report['unit'], report['frames']

    def length(value):
        return f'{value * 1000:.3g} mm' if unit == 'm' else f'{value:.3g} units'

    def verdict(row):
        return row['through'] > 0 or row['touching'] > .001 or not row['covered'] or row['hidden'] > .001

    lines = [f"{report['inner']} under {', '.join(report['outer'])}: {report['points']} points per frame where the cover is near", *blocked_note(report)]
    if report['thick']:
        lines.append(f"Solidify on {', '.join(report['thick'])}: only the outer side was compared")
    worst = max(rows, key=lambda row: row['hidden'])
    if worst['hidden']:
        wall, *place = worst['wall']
        lines.append(f"{'CHECK' if worst['hidden'] > .001 else 'Note:'} at {max(worst['hidden'], .0001):.2%} of the points in frame {worst['frame']} a second wall of "
                     f"{report['inner']} lies between surface and cover, {length(wall)} further in, near ({', '.join(f'{v:.3g}' for v in place)}). "
                     'If that is the thickness of cloth, a fault can hide there: check the file before it was applied, or give the outer side '
                     'its own material and name that. At a finger beside a ring or at a thin edge it is normal.')
    start, end = report['range']
    if any(not start <= row['frame'] <= end for row in rows) and args.frames:
        lines.append(f'Some frames lie outside the scene range {start} to {end}: poses there are only held or guessed')
    order = sorted(rows, key=lambda row: (-row['through'], -row['touching'])) if len(rows) > 6 else rows
    for row in order[:6]:
        text = f"{'CHECK' if verdict(row) else 'OK'} frame {row['frame']}: covered {row['covered']:.1%}"
        if not row['covered'] and not row['through']:
            text += ', the cover is near but nowhere in front of this part'
        if row['through']:
            places = ' '.join(f"({', '.join(f'{v:.3g}' for v in spot['at'])})" for spot in row['spots'])
            text += (f", THROUGH the cover {max(row['through'], .0001):.2%}, up to {length(row['deepest'])}, near {places}"
                     + (f" and {row['more']} more" if row['more'] else ''))
        elif row['gap'] is not None:
            text += f", nothing through, thinnest gap {length(row['gap'])}"
        if row['touching'] > .001:
            text += f", {row['touching']:.1%} in exactly the same place: it will flicker"
        lines.append(text)
    if len(rows) > 6:
        lines.append(f'{sum(map(verdict, rows))} of {len(rows)} frames with a CHECK; the worst six are shown (--json)')
    if any(row['through'] > max(.5, row['covered']) for row in rows):
        lines.append(f"Most of it lies outside: are the two names swapped, or do the faces of {report['inner']} point inwards (intake)?")
    lines.append(f"The rest is bare: no cover within {length(max(row['reach'] for row in rows))} along the surface normal (--reach). "
                 'Sampled points, so a tiny spot can be missed.')
    return report, bool(report['blocked']) or any(map(verdict, rows)), lines


SPECK = .005  # parts below this share of the area: crumbs of a generated or scanned mesh, or buttons


def intake_report(args):
    exe = find_blender(args.exe)
    file = args.file.resolve(strict=True)
    if not file.is_file() or file.suffix.lower() not in ('.blend', '.glb', '.gltf', '.obj', '.fbx'):
        raise ValueError('Expected a local .blend, .glb, .gltf, .obj or .fbx file')
    scene = [str(file)] if file.suffix.lower() == '.blend' else []
    report = _probe(exe, 'WORKSHOP_INTAKE ', [*scene, '--python-expr', INTAKE_PROBE, '--', str(file), args.mesh or ''])
    rows, blocks = report['objects'], []

    def many(number, noun):
        return f"{number} {noun}{'' if number == 1 else 's'}"

    for row in rows:
        parts, notes = row['parts'], []
        digits = 3 - math.floor(math.log10(max(row['size']) or 1))

        def tell(key):
            return [part for part in parts if part[key]]

        def where(found):
            shown = [f"({', '.join(f'{round(v, digits) + 0.:g}' for v in part['centre'])})" for part in found[:3]]
            return 'near ' + ' '.join(shown) + (f' and {len(found) - 3} more' if len(found) > 3 else '')

        if found := row['borders']:
            notes.append(f"{many(sum(p['edges'] for p in found), 'open edge')} in {many(len(found), 'rim')}, {where(found)}: "
                         'a hole, or a sheet such as cloth')
        if found := row['crowds']:
            notes.append(f"{many(sum(p['edges'] for p in found), 'edge')} where three or more faces meet, {where(found)}: "
                         'doubled or touching surfaces')
        if found := row['flips']:
            notes.append(f"{many(sum(p['edges'] for p in found), 'edge')} between faces that point opposite ways, {where(found)}: "
                         'flipped faces, holes in a game that draws only the front')
        if found := tell('inside'):
            notes.append(f"{many(len(found), 'part')} hidden inside another one, {where(found)}")
        if found := tell('inverted'):
            notes.append(f"{many(len(found), 'closed part')} facing inwards, {where(found)}")
        if found := [p for p in parts if 0 < p['share'] < SPECK and not p['inside']]:
            notes.append(f"{many(len(found), 'part')} below {SPECK:.1%} of the area, {where(found)}: crumbs, or small details to keep")
        if row['broken']:
            notes.append(many(row['broken'], 'vertex position') + ' not a number: automatic weights fail for the whole mesh')
        if row['zero_area']:
            notes.append(many(row['zero_area'], 'triangle') + ' without area')
        if row['faceless']:
            notes.append(many(row['faceless'], 'vertex position') + ' without a face')
        if row['unweighted']:
            spare = ' or only neutral_bone, which the glTF exporter adds for missing weights' if row['stand_in'] else ''
            notes.append(f"{row['unweighted']} of {row['vertices']} vertices follow no bone{spare}, {where(row['stray'])}")
        for one in row['hidden_alpha']:
            notes.append(f"{one['share']:.0%} of image {one['image']} is see-through, but Alpha is not connected")
        row['checks'] = notes
        facts = f"{row['vertices']} vertices" + ('' if row['uv_layers'] else ', no UV map')
        if row['copies']:
            facts += f"; {row['copies']} repeat{'s' * (row['copies'] == 1)} a position (UV or normal seams): merge by distance before reducing"
        shown = many(row['instances'], 'instance')
        if row['visible']:
            place = f' (and {shown})' if row['instances'] else ''
        else:
            place = f' (shown by {shown}, positions of the first)' if row['instances'] else ' (not visible in this scene)'
        blocks.append([f"{row['object']}{place}: {many(row['triangles'], 'triangle')}, {many(len(parts), 'part')}, "
                       f"{' x '.join(f'{v:.3g}' for v in row['size'])} {report['unit']}, lowest point {row['lowest']:.3g}",
                       f'  {facts}', *(f'  CHECK {note}' for note in notes)])
    noted = [block for row, block in zip(rows, blocks) if row['checks']]
    shown = noted[:12] or blocks[:1]
    lines = [line for block in shown for line in block]
    if len(rows) > len(shown):
        lines.append(f"{len(rows)} meshes, {sum(row['triangles'] for row in rows)} triangles; {len(noted)} with a CHECK (--json, --mesh NAME)")
    if found := report['left_out']:
        lines.append(f"Left out (in another scene, in none, or only a bone's shape): {', '.join(found[:5])}"
                     + (f' and {len(found) - 5} more' if len(found) > 5 else '') + '. Name one with --mesh.')
    lines.append('Stored mesh data without modifiers. A CHECK is a place to look at, not a verdict; it says nothing about likeness.')
    return report, bool(noted), lines


SLIP = .01  # of the figure's height, for one contact: about the width of a finger


def contacts(clip, foot):
    """Runs of frames in which this foot is on the floor, each with its steps along it."""
    runs = []
    for at, row in enumerate(clip['steps']):
        if row[foot] is not None:
            if runs and runs[-1][1] == at:
                runs[-1][1] = at + 1
            else:
                runs.append([at, at + 1])
    return runs


def nearest(outline, spot):
    """The point of a convex outline, listed counterclockwise, that is closest to the spot; inside it the spot itself."""
    found, inside = [], len(set(outline)) > 2
    for a, b in zip(outline, outline[1:] + outline[:1]):
        side = (b - a).conjugate() * (spot - a)    # real: along the edge, imaginary: to its left
        inside = inside and side.imag >= 0
        found.append(a + (b - a) * min(1, max(0, side.real / (abs(b - a) ** 2 or 1))))
    return spot if inside else min(found, key=lambda p: abs(p - spot))


def spot_drift(moves, patches):
    """How far the calmest spot of a sole gets from its place. Each move of the plane is z -> a * z + b in complex numbers."""
    turn, shift, path, seen = 1, 0, [], []
    for (a, b), patch in zip(moves, patches):
        seen += [(z - shift) / turn for z in patch]    # where this part of the sole was in the beginning
        turn, shift = a * turn, a * shift + b
        path.append((turn - 1, shift))
    weight = sum(abs(a) ** 2 for a, _ in path)
    if weight < 1e-9:
        return max(abs(b) for _, b in path)
    ways = [cmath.rect(1, -i * math.pi / 8) for i in range(16)]
    outline = [max(seen, key=lambda z: (z * way).real) for way in ways]
    spot = nearest(outline, -sum(a.conjugate() * b for a, b in path) / weight)    # least squares, held on the sole
    return max(abs(a * spot + b) for a, b in path)


def drift(clip, foot, run, speed=(0, 0), limit=0):
    """The farthest a foot gets from where it came down, if the figure itself moves by `speed` per frame.

    Rolling moves nothing on the floor. A turning foot has to keep one spot, or two in turn such as heel and ball.
    """
    steps, speed = [row[foot] for row in clip['steps'][run[0]:run[1]]], complex(*speed)
    moves, patches = [], []
    for at, step in enumerate(steps):
        middle, turn, gone = complex(*step['middle']), cmath.rect(1, step['turn']), speed * at
        moves.append((turn, middle + complex(*step['move']) - turn * middle + (turn - 1) * gone - speed))
        patches.append([complex(*p) + middle - gone for p in step['patch']])
    far = spot_drift(moves, patches)
    if far > limit and abs(sum(step['turn'] for step in steps)) > .1:
        for cut in range(1, len(steps), max(1, len(steps) // 24)):
            far = min(far, spot_drift(moves[:cut], patches[:cut]) + spot_drift(moves[cut:], patches[cut:]))
    return far


def feet_verdict(clip, height):
    """Does a planted foot stay, and if not, is one steady speed of the figure the reason?"""
    runs = [(foot, run) for foot in range(len(clip['lows'][0])) for run in contacts(clip, foot)]
    steps = [clip['steps'][at][foot] for foot, run in runs for at in range(*run)]
    speed = [sorted(step['move'][axis] for step in steps)[len(steps) // 2] if steps else 0 for axis in (0, 1)]

    def worst(speed):
        return max(((drift(clip, foot, run, speed, limit), foot, run) for foot, run in runs), default=(0, 0, [0, 0]))

    limit = height * SLIP
    as_is, moved = worst((0, 0)), worst(speed)
    lifts = all(run != [0, len(clip['steps'])] for _, run in runs)    # without a step it is no walk
    state = 'none' if not runs else 'still' if as_is[0] <= limit else 'moving' if lifts and moved[0] <= as_is[0] / 2 else 'slides'
    need = [body - foot for body, foot in zip(clip['travel'], speed)]
    treadmill = math.hypot(*clip['travel']) < math.hypot(*speed) / 10
    air = sum(all(row[foot] is None for foot in range(len(row))) for row in clip['steps'])
    return dict(state=state, lifts=lifts, need=need, treadmill=treadmill, as_is=as_is, moved=moved, limit=limit, contacts=runs, in_the_air=air)


def feet_report(args):
    if args.range and args.range[0] >= args.range[1]:
        raise ValueError('Expected --range START END in playback order')
    if not math.isfinite(args.floor):
        raise ValueError('Expected a finite floor height')
    exe, file = find_blender(args.exe), args.file.resolve(strict=True)
    if not file.is_file() or file.suffix.lower() not in ('.blend', '.glb', '.gltf', '.fbx'):
        raise ValueError('Expected a local .blend, .glb, .gltf or .fbx file')
    clips = args.clip or []
    report = _probe(exe, 'WORKSHOP_FEET ', [*([str(file)] if file.suffix.lower() == '.blend' else []), '--python-expr', FEET_PROBE, '--', str(file),
                                            args.rig or '', str(args.floor), *(map(str, args.range) if args.range else ('', '')),
                                            str(len(clips)), *clips, *args.bone])
    names, rate, metric = report['feet'], report['rate'], report['unit'] == 'm'

    def long(value):
        return f'{value * 1000:.0f} mm' if metric else f'{value:.3g} units'

    lines, failed = [f"{report['rig']}: {', '.join(names)}; height {report['height']:.3g} {report['unit']}, {rate:g} frames per second", *blocked_note(report)], bool(report['blocked'])
    for clip in report['clips']:
        found = feet_verdict(clip, report['height'])
        clip.update(verdict=found)
        first, notes = clip['frames'][0], []

        def place(row):
            return f"{names[row[1]]}, frames {first + row[2][0]}-{first + row[2][1]}"

        def way(step):
            speed = math.hypot(*step) or 1
            return f"{speed * rate:.3g} {report['unit']}/s toward ({', '.join(f'{round(v / speed, 2) + 0.:g}' for v in step)})"

        if found['state'] == 'none':
            notes.append(f"CHECK floor: no foot touches it; the lowest point is {long(min(map(min, clip['lows'])))} above (--floor sets its height)")
        else:
            low, foot, at = min((low, foot, at) for at, row in enumerate(clip['lows']) for foot, low in enumerate(row))
            if low < -found['limit']:
                notes.append(f'CHECK floor: {names[foot]} sinks {long(-low)} into it at frame {first + at}')
            for foot, name in enumerate(names):
                if all(one != foot for one, _ in found['contacts']):
                    notes.append(f"NOTE {name} never touches the floor; it stays {long(min(row[foot] for row in clip['lows']))} above")
        if found['state'] == 'still':
            notes.append(f"OK planted feet stay: at most {long(found['as_is'][0])} of slide ({place(found['as_is'])})")
        elif found['state'] == 'moving':
            left, travel = found['moved'][0], math.hypot(*clip['travel'])
            fits = found['treadmill'] and left <= found['limit']
            notes.append(f"{'OK, walks in place' if fits else 'CHECK slide'}: the feet fit a figure that travels {way(found['need'])}; "
                         f"it travels {way(clip['travel']) if travel * rate > report['height'] / 100 else 'not at all'}. Slide as it is {long(found['as_is'][0])}, "
                         f"at that speed {long(left)} ({place(found['moved'])})")
        elif found['state'] == 'slides':
            why = 'no steady speed of the figure explains it' if found['lifts'] else 'a foot stays down in all these frames, so it is no walk in place; measure a whole cycle'
            notes.append(f"CHECK slide: {long(found['as_is'][0])} ({place(found['as_is'])}); {why}")
        failed = failed or any(note.startswith('CHECK') for note in notes)
        title = 'Scene' if clip['clip'] is None else clip['clip']
        air = f"; no foot down in {found['in_the_air']} of {len(clip['steps'])} steps" if found['in_the_air'] and found['contacts'] else ''
        lines += [f"{title}, frames {first}-{clip['frames'][-1]}{air}", *(f'  {note}' for note in notes)]
    lines += [f'Skipped: {note}' for note in report['skipped']]
    lines.append('Measured on the evaluated soles over a level floor. Not a check of weight, timing or look.')
    return report, failed, lines


# A prop from a short description. The outer process has checked every key and number; this part only builds, measures and looks.
MAKE_PROBE = r'''
import bpy, bmesh, json, os, sys
import numpy as np
from math import atan2, cos, pi, radians, sin, tan
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

spec_file, sheet, model = sys.argv[sys.argv.index('--') + 1:]
with open(spec_file, encoding='utf-8') as source:
    spec = json.load(source)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def rounded(points, size, closed=False):
    # Replace each corner of a line by an arc that touches both sides `size` away from the corner.
    points, out = [Vector(p) for p in points], []
    for i, p in enumerate(points):
        if size <= 0 or not closed and i in (0, len(points) - 1):
            out.append(p)
            continue
        a, b = points[i - 1] - p, points[(i + 1) % len(points)] - p
        if not a.length or not b.length or a.angle(b) > pi - .35:
            out.append(p)
            continue
        cut = min(size, a.length * .45, b.length * .45)
        start, end = p + a.normalized() * cut, p + b.normalized() * cut
        out += [start.lerp(p, t).lerp(p.lerp(end, t), t) for t in (0, 1 / 3, 2 / 3, 1)]
    return out


def distinct(points, closed):
    # Points closer than 2 micrometres are one point, also the last and the first of a closed line.
    kept = []
    for p in map(Vector, points):
        if not kept or (p - kept[-1]).length > 2e-6:
            kept.append(p)
    while closed and len(kept) > 1 and (kept[0] - kept[-1]).length <= 2e-6:
        kept.pop()
    return kept


def flowing(points, closed=False, steps=6):
    # A curve through all points (Catmull-Rom).
    points, out = [Vector(p) for p in points], []
    count = len(points)
    for i in range(count if closed else count - 1):
        a, b, c, d = (points[j % count] if closed else points[min(max(j, 0), count - 1)] for j in range(i - 1, i + 3))
        out += [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in (s / steps for s in range(steps))]
    return out if closed else out + [points[-1]]


class Shape:
    # Vertices, faces and one UV pair in metres per face corner.
    def __init__(self):
        self.points, self.faces, self.uvs = [], [], []

    def face(self, corners, uv):
        keep = [i for i, c in enumerate(corners) if self.points[c] != self.points[corners[i - 1]]]
        if len(keep) > 2:
            self.faces.append([corners[i] for i in keep])
            self.uvs.append([uv[i] for i in keep])


def flat(shape, corners):
    a, b, c = (Vector(shape.points[corners[i]]) for i in (0, len(corners) // 3, 2 * len(corners) // 3))
    side = max(((b - a), (c - a)), key=lambda v: v.length).normalized()
    normal = (b - a).cross(c - a).normalized()
    shape.face(corners, [((shape.points[i] - a).dot(side), (shape.points[i] - a).dot(normal.cross(side))) for i in corners])


def turned(profile, sides):
    # Radius and height around the Z axis. Points on the axis close the shape.
    shape, rings, length = Shape(), [], [0]
    for i, (r, z) in enumerate(profile):
        ring = [len(shape.points)] * sides if r < 1e-7 else [len(shape.points) + k for k in range(sides)]
        shape.points += [Vector((0, 0, z))] if r < 1e-7 else [Vector((r * cos(2 * pi * k / sides), r * sin(2 * pi * k / sides), z)) for k in range(sides)]
        rings.append(ring)
        if i:
            length.append(length[-1] + (Vector(profile[i]) - Vector(profile[i - 1])).length)
    around = 2 * pi * max(r for r, _ in profile)
    for i in range(len(rings) - 1):
        for k in range(sides):
            n = (k + 1) % sides
            u, w = around * k / sides, around * (k + 1) / sides
            shape.face([rings[i][k], rings[i][n], rings[i + 1][n], rings[i + 1][k]], [(u, length[i]), (w, length[i]), (w, length[i + 1]), (u, length[i + 1])])
    return shape


def swept(path, radii, sides, closed):
    # A round pipe with mitred corners. The frame is carried along without twist; a closed path spreads the remaining twist.
    shape, count = Shape(), len(path)
    runs = [path[(i + 1) % count] - path[i] for i in range(count if closed else count - 1)]
    long, runs = [run.length for run in runs], [run.normalized() for run in runs]
    frames = [runs[0].orthogonal().normalized()]
    for a, b in zip(runs, runs[1:]):
        frames.append(a.rotation_difference(b) @ frames[-1])
    left = 0
    if closed:
        back = runs[-1].rotation_difference(runs[0]) @ frames[-1]
        left = atan2(back.cross(frames[0]).dot(runs[0]), back.dot(frames[0]))
    rings, length, inner = [], [0], []
    for i, p in enumerate(path):
        way = runs[min(i, len(runs) - 1)]
        before = runs[i - 1] if closed or i else way
        if before.dot(way) < -.9:
            raise ValueError('the pipe turns back on itself')
        miter = (before + way).normalized()
        inner.append(radii[i] * tan(before.angle(way, 0) / 2))
        side = Matrix.Rotation(left * i / count, 3, way) @ frames[min(i, len(runs) - 1)]
        other = way.cross(side)
        rings.append([len(shape.points) + k for k in range(sides)])
        for k in range(sides):
            out = radii[i] * (cos(2 * pi * k / sides) * side + sin(2 * pi * k / sides) * other)
            shape.points.append(p + out - way * (out.dot(miter) / way.dot(miter)))
        length.append(length[-1] + long[i % len(long)])
    shape.tight = any(inner[i] + inner[(i + 1) % count] > run for i, run in enumerate(long))
    around = 2 * pi * max(radii)
    for i in range(count if closed else count - 1):
        for k in range(sides):
            n, j = (k + 1) % sides, (i + 1) % count
            u, w = around * k / sides, around * (k + 1) / sides
            shape.face([rings[i][k], rings[i][n], rings[j][n], rings[j][k]], [(u, length[i]), (w, length[i]), (w, length[i + 1]), (u, length[i + 1])])
    if not closed:
        flat(shape, rings[0][::-1])
        flat(shape, rings[-1])
    return shape


def plate(outline, holes, height, bevel):
    # Curves fill outlines with holes; the bevel is added afterwards like on a box.
    curve = bpy.data.curves.new('plate', 'CURVE')
    curve.dimensions, curve.fill_mode = '2D', 'BOTH'
    curve.extrude = height / 2
    for line in (distinct(line, True) for line in (outline, *holes)):
        spline = curve.splines.new('POLY')
        spline.points.add(len(line) - 1)
        for point, (x, y) in zip(spline.points, line):
            point.co = (x, y, 0, 1)
        spline.use_cyclic_u = True
    obj = bpy.data.objects.new('plate', curve)
    scene.collection.objects.link(obj)
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(obj)
    mesh.transform(Matrix.Translation((0, 0, height / 2)))
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=5e-7)
    bmesh.ops.dissolve_limit(bm, angle_limit=.001, verts=bm.verts, edges=bm.edges)
    return soft(bm, bevel)


def soft(bm, bevel):
    if bevel > 0:
        edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle() > radians(30)]
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=2, profile=.6, affect='EDGES', clamp_overlap=True)
    mesh = bpy.data.meshes.new('part')
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def project(mesh):
    # From six sides, in metres from a corner, never mirrored. V follows the longest side of the part, as grain follows a board.
    points = np.array([v.co[:] for v in mesh.vertices])
    low, high = points.min(0), points.max(0)
    while mesh.uv_layers:    # a filled curve brings its own
        mesh.uv_layers.remove(mesh.uv_layers[0])
    layer = mesh.uv_layers.new(name='UVMap')
    for face in mesh.polygons:
        axis = max(range(3), key=lambda i: abs(face.normal[i]))
        u, v = sorted((i for i in range(3) if i != axis), key=lambda i: high[i] - low[i])
        back = ((v - u) % 3 == 1) != (face.normal[axis] > 0)
        for corner in face.loop_indices:
            co = mesh.vertices[mesh.loops[corner].vertex_index].co
            layer.data[corner].uv = high[u] - co[u] if back else co[u] - low[u], co[v] - low[v]


def flip(bm, axis):
    layer = bm.loops.layers.uv.active
    corners = [corner[layer].uv for face in bm.faces for corner in face.loops]
    top = max(uv[axis] for uv in corners)
    for uv in corners:
        uv[axis] = top - uv[axis]


def fit_picture(mesh, name):
    look = spec['materials'][name]
    if 'image' in look:
        width, height = next(n.image for n in materials[name].node_tree.nodes if n.type == 'TEX_IMAGE').size
        scale = 1 / look.get('size', 1)
        for corner in mesh.uv_layers[0].data:
            corner.uv = corner.uv[0] * scale, corner.uv[1] * scale * width / max(1, height)


def reflect(mesh, part):
    # A copy on the other side of a mirror. Its picture stays readable.
    mesh = mesh.copy()
    mesh.transform(Matrix.Diagonal((-1, 1, 1, 1)))
    mesh.flip_normals()
    mesh.update()
    if part['shape'] in ('box', 'plate'):
        project(mesh)
        fit_picture(mesh, part['material'])
    else:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        flip(bm, 0)
        bm.to_mesh(mesh)
        bm.free()
    return mesh


def build(part):
    kind, bevel = part['shape'], part.get('bevel', 0)
    sides = part.get('sides', 32)
    if kind in ('box', 'plate'):
        if kind == 'box':
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((0, 0, part['size'][2] / 2)) @ Matrix.Diagonal((*part['size'], 1)))
            mesh = soft(bm, bevel)
        else:
            mesh = plate(part['outline'], part.get('holes', []), part['height'], bevel)
        project(mesh)
    else:
        if kind == 'cylinder':
            r, top, h = part['radius'], part.get('top', part['radius']), part['height']
            shape = turned([p[:] for p in rounded([(0, 0), (r, 0), (top, h), (0, h)], bevel)], sides)
        elif kind == 'ball':
            x, y, z = part['size']
            shape = turned([(sin(pi * i / 16) if 0 < i < 16 else 0, -cos(pi * i / 16)) for i in range(17)], sides)
            shape.points = [Vector((p.x * x / 2, p.y * y / 2, (p.z + 1) * z / 2)) for p in shape.points]
            shape.uvs = [[(u * (x + y) / 4, v * (x + y + 2 * z) / 8) for u, v in face] for face in shape.uvs]
        elif kind == 'lathe':
            line = distinct(part['profile'], False)
            ring = len(line) > 2 and (line[0] - line[-1]).length <= 2e-6    # the profile returns to its first point
            if ring:
                line[-1] = line[0].copy()
            line = flowing(line) if part.get('smooth') else rounded(line, bevel, ring)
            shape = turned([(max(0, p[0]), p[1]) for p in line], sides)
        else:
            closed = part.get('closed', False)
            path = distinct(part['points'], closed)
            path = distinct(flowing(path, closed) if part.get('smooth', True) else rounded(path, bevel, closed), closed)
            end = part.get('end', part['radius'])
            shape = swept(path, [part['radius'] + (end - part['radius']) * i / max(1, len(path) - 1) for i in range(len(path))], part.get('sides', 12), closed)
            if shape.tight:
                tight.append(part['name'])
        mesh = bpy.data.meshes.new('part')
        mesh.from_pydata(shape.points, [], shape.faces)
        layer = mesh.uv_layers.new(name='UVMap')
        layer.data.foreach_set('uv', [value for face in shape.uvs for pair in face for value in pair])
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    if kind == 'lathe' and ring:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    if bm.calc_volume(signed=True) < 0:    # a profile drawn from top to bottom: turn the faces and set the picture upright
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        flip(bm, 1)
    bm.to_mesh(mesh)
    bm.free()
    for face in mesh.polygons:
        face.use_smooth = True
    mesh.set_sharp_from_angle(angle=radians(40))
    return mesh


def places(part):
    # All copies of a part as matrices.
    base = Matrix.Translation(part.get('at', (0, 0, 0))) @ Euler([radians(v) for v in part.get('turn', (0, 0, 0))]).to_matrix().to_4x4()
    found = [base]
    if 'row' in part:
        found = [Matrix.Translation(Vector(part['row']['step']) * i) @ m for m in found for i in range(part['row']['count'])]
    if 'ring' in part:
        count = part['ring']
        found = [Matrix.Rotation(2 * pi * i / count, 4, 'Z') @ m for m in found for i in range(count)]
    for axis in part.get('mirror', ''):
        flip = Matrix.Diagonal([-1 if name == axis else 1 for name in 'xyz'] + [1])
        found += [flip @ m for m in found]
    return found


def linear(text):
    parts = [int(text[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in parts] + [1]


materials = {}
for name, look in spec['materials'].items():
    mat = materials[name] = bpy.data.materials.new(name)
    mat.use_nodes = mat.use_backface_culling = True    # solid parts: engines need not draw the inside
    shader = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value = mat.diffuse_color = linear(look.get('color', '#b0b0b0'))
    shader.inputs['Metallic'].default_value = look.get('metal', 0)
    shader.inputs['Roughness'].default_value = look.get('rough', .5)
    if look.get('glow'):
        shader.inputs['Emission Color'].default_value = linear(look.get('color', '#b0b0b0'))
        shader.inputs['Emission Strength'].default_value = look['glow']
    if look.get('alpha', 1) < 1:
        shader.inputs['Alpha'].default_value, mat.surface_render_method = look['alpha'], 'BLENDED'
    if 'image' in look:
        node = mat.node_tree.nodes.new('ShaderNodeTexImage')
        image = node.image = bpy.data.images.load(os.path.join(os.path.dirname(spec_file), look['image']))
        if not image.size[0]:
            raise ValueError('Blender cannot read the picture ' + look['image'])
        mat.node_tree.links.new(node.outputs['Color'], shader.inputs['Base Color'])
        if look.get('glow'):
            mat.node_tree.links.new(node.outputs['Color'], shader.inputs['Emission Color'])
        if image.channels == 4:
            dots = np.empty(len(image.pixels), np.float32)
            image.pixels.foreach_get(dots)
            if dots[3::4].min() < .99:
                if look.get('alpha', 1) < 1:
                    raise ValueError(look['image'] + ' has transparent pixels of its own; leave out "alpha"')
                cut = mat.node_tree.nodes.new('ShaderNodeMath')    # glTF reads this as a clean cut-out
                cut.operation = 'ROUND'
                mat.node_tree.links.new(node.outputs['Alpha'], cut.inputs[0])
                mat.node_tree.links.new((node.outputs['Alpha'] if model.endswith('.fbx') else cut.outputs[0]), shader.inputs['Alpha'])

root = bpy.data.objects.new(spec['name'], None)
scene.collection.objects.link(root)
objects, facts, looks, tight = [], [], [], []
for part in spec['parts']:
    try:
        mesh = build(part)
    except ValueError as exc:
        raise ValueError(part['name'] + ': ' + str(exc)) from None
    fit_picture(mesh, part['material'])
    mesh.materials.append(materials[part['material']])
    mesh.name = part['name']
    mirrored = None
    spots = places(part)
    for i, matrix in enumerate(spots):
        data = mesh
        if matrix.determinant() < 0:    # a mirrored object would arrive with a negative scale
            if mirrored is None:
                mirrored = reflect(mesh, part)
            data, matrix = mirrored, matrix @ Matrix.Diagonal((-1, 1, 1, 1))
        obj = bpy.data.objects.new(part['name'] + (str(i + 1) if len(spots) > 1 else ''), data)
        obj.parent, obj.matrix_world = root, matrix
        scene.collection.objects.link(obj)
        objects.append(obj)
        looks.append(part['material'])
bpy.context.view_layer.update()


def triangles(obj):
    obj.data.calc_loop_triangles()
    co = np.array([(obj.matrix_world @ v.co)[:] for v in obj.data.vertices])
    return co, np.array([t.vertices[:] for t in obj.data.loop_triangles])


solids = [triangles(o) for o in objects]
low, high = np.min([c.min(0) for c, _ in solids], axis=0), np.max([c.max(0) for c, _ in solids], axis=0)
size = float((high - low).max())
gap = min(max(size * 2e-4, 1e-5), .001)
for obj in objects:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    open_edges = sum(len(e.link_faces) != 2 for e in bm.edges)
    bm.free()
    facts.append(dict(part=obj.name, open=open_edges))

# Two surfaces in one plane that look the same way flicker. Compare triangles of different parts plane by plane.
planes = {}
for i, (co, tri) in enumerate(solids):
    a, b, c = co[tri[:, 0]], co[tri[:, 1]], co[tri[:, 2]]
    normal = np.cross(b - a, c - a)
    area = np.linalg.norm(normal, axis=1)
    good = area > 1e-12
    normal = normal[good] / area[good, None]
    for corners, n in zip(np.stack([a, b, c], 1)[good], normal):
        d = float(corners.mean(0) @ n)
        if n[2] < -.9999 and abs(low[2]) < gap and abs(d) < gap:
            continue    # the underside that stands on the floor
        planes.setdefault((*np.round(n * 200).astype(int), round(d / gap)), []).append((i, corners, n, d))


def shared(p, q, n):
    # Area of the overlap of two triangles in one plane, by clipping.
    u = Vector(n).orthogonal().normalized()
    v = Vector(n).cross(u)
    axes = np.array([u[:], v[:]])
    poly, clip = [tuple(x) for x in p @ axes.T], q @ axes.T
    for k in range(3):
        (ax, ay), (bx, by) = clip[k], clip[(k + 1) % 3]
        def inside(z):
            return (bx - ax) * (z[1] - ay) - (by - ay) * (z[0] - ax)
        kept = []
        for s, e in zip(poly, poly[1:] + poly[:1]):
            fs, fe = inside(s), inside(e)
            if fs >= 0:
                kept.append(s)
            if fs * fe < 0:
                t = fs / (fs - fe)
                kept.append((s[0] + t * (e[0] - s[0]), s[1] + t * (e[1] - s[1])))
        poly = kept
        if len(poly) < 3:
            return 0
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))) / 2


flicker = {}
for key, first in planes.items():
    near = [row for step in (0, 1) for row in planes.get((*key[:3], key[3] + step), ())] if len(planes) < 200000 else first
    for x, one in enumerate(first):
        for two in near[x + 1:]:
            if one[0] == two[0] or abs(one[3] - two[3]) > gap or one[2] @ two[2] < .9999:
                continue
            if (one[1].min(0) > two[1].max(0) + gap).any() or (two[1].min(0) > one[1].max(0) + gap).any():
                continue
            area = shared(one[1], two[1], one[2])
            if area > (size * 1e-3) ** 2:
                pair = tuple(sorted((one[0], two[0])))
                old = flicker.get(pair, (0, None))
                flicker[pair] = (old[0] + area, ((one[1].mean(0) + two[1].mean(0)) / 2).tolist())
flicker = [dict(parts=[objects[i].name for i in pair], area=area, near=near, plain=looks[pair[0]] == looks[pair[1]] and 'image' not in spec['materials'][looks[pair[0]]]) for pair, (area, near) in sorted(flicker.items(), key=lambda item: -item[1][0])]

# Parts that touch or cross belong together. Anything else hangs in the air.
# Flat faces that rest on each other do not cross, so copies swollen by half the reach are compared too.
reach = min(max(size * .002, 2e-5), .002)
trees = [BVHTree.FromPolygons([Vector(p) for p in co], tri.tolist()) for co, tri in solids]
swollen = [BVHTree.FromPolygons([Vector(p) + obj.matrix_world.to_3x3() @ v.normal * (reach / 2) for p, v in zip(co, obj.data.vertices)], tri.tolist()) for obj, (co, tri) in zip(objects, solids)]
group = list(range(len(objects)))


def leader(i):
    while group[i] != i:
        i = group[i]
    return i


for i, (a, _) in enumerate(solids):
    for j in range(i + 1, len(solids)):
        b = solids[j][0]
        if leader(i) == leader(j) or (a.min(0) > b.max(0) + reach).any() or (b.min(0) > a.max(0) + reach).any():
            continue
        if trees[i].overlap(trees[j]) or swollen[i].overlap(swollen[j]) or any(trees[j].find_nearest(Vector(p), reach)[0] for p in a) or any(trees[i].find_nearest(Vector(p), reach)[0] for p in b):
            group[leader(j)] = leader(i)
teams = {}
for i, obj in enumerate(objects):
    teams.setdefault(leader(i), []).append(obj.name)
teams = sorted(teams.values(), key=len, reverse=True)

if model:
    if spec.get('join'):
        bpy.ops.object.select_all(action='DESELECT')
        for obj in objects:
            obj.data = obj.data.copy()
            obj.select_set(True)
        bpy.context.view_layer.objects.active = objects[0]
        bpy.ops.object.join()
        objects = [bpy.context.view_layer.objects.active]
        objects[0].name = objects[0].data.name = spec['name'] + 'Mesh'
    if model.endswith('.blend'):
        for image in bpy.data.images:
            if image.source == 'FILE':
                image.pack()
        bpy.ops.wm.save_as_mainfile(filepath=model, copy=True)
    elif model.endswith('.fbx'):
        bpy.ops.export_scene.fbx(filepath=model, apply_scale_options='FBX_SCALE_UNITS', add_leaf_bones=False, bake_anim=False, path_mode='COPY', embed_textures=True)
    else:
        bpy.ops.export_scene.gltf(filepath=model, export_format='GLB')

if sheet:
    middle, reach = Vector((low + high) / 2), float(np.linalg.norm(high - low)) / 2
    ground = bpy.data.objects.new('ground', bpy.data.meshes.new('ground'))
    far = reach * 40
    ground.data.from_pydata([(x * far, y * far, float(low[2]) - reach * .001) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)])
    grey = bpy.data.materials.new('ground')
    grey.use_nodes = True
    next(n for n in grey.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.32, .32, .33, 1)
    ground.data.materials.append(grey)
    scene.collection.objects.link(ground)
    scene.world = bpy.data.worlds.new('sky')
    scene.world.use_nodes = True
    next(n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND').inputs['Color'].default_value = (.5, .55, .62, 1)
    for energy, angle, way in ((3, .15, (-.55, -.65, .9)), (.8, 1, (.9, -.3, .5))):
        sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
        sun.data.energy, sun.data.angle = energy, angle
        sun.rotation_euler = Vector(way).to_track_quat('Z', 'Y').to_euler()
        scene.collection.objects.link(sun)
    scene.render.engine = 'CYCLES'
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = 'CPU', 48, False
    offered = [item.identifier for item in scene.view_settings.bl_rna.properties['view_transform'].enum_items]
    scene.view_settings.view_transform = next((v for v in ('Khronos PBR Neutral', 'Standard') if v in offered), scene.view_settings.view_transform)
    scene.render.image_settings.file_format = 'PNG'
    eye = scene.camera = bpy.data.objects.new('eye', bpy.data.cameras.new('eye'))
    scene.collection.objects.link(eye)
    eye.data.clip_end = far * 4
    pages = []
    for way, pixels in (((-.62, -1, .55), 720), ((0, -1, .06), 240), ((-1, 0, .06), 240), ((0, -.001, 1), 240)):
        way = Vector(way).normalized()
        turn = way.to_track_quat('Z', 'Y')
        # Fit the corners of the box into the picture.
        corners = [turn.inverted() @ (Vector((x, y, z)) - middle) for x in (low[0], high[0]) for y in (low[1], high[1]) for z in (low[2], high[2])]
        slope = tan(eye.data.angle / 2) * .88
        eye.location = middle + way * max(c.z + max(abs(c.x), abs(c.y)) / slope for c in corners)
        eye.rotation_euler = turn.to_euler()
        eye.data.clip_start = reach * .01
        scene.render.resolution_x = scene.render.resolution_y = pixels
        scene.render.filepath = '%s.%d.png' % (sheet, len(pages))
        bpy.ops.render.render(write_still=True)
        shot = bpy.data.images.load(scene.render.filepath)
        shot.colorspace_settings.name = 'Non-Color'
        data = np.empty(pixels * pixels * 4, np.float32)
        shot.pixels.foreach_get(data)
        pages.append(data.reshape(pixels, pixels, 4))
        os.remove(bpy.path.abspath(scene.render.filepath))
    page = np.concatenate([pages[0], np.concatenate(pages[:0:-1])], axis=1)
    out = bpy.data.images.new('sheet', page.shape[1], page.shape[0])
    out.colorspace_settings.name = 'Non-Color'
    out.pixels.foreach_set(page.ravel())
    out.filepath_raw, out.file_format = sheet, 'PNG'
    out.save()
print('WORKSHOP_MAKE ' + json.dumps(dict(size=(high - low).tolist(), lowest=float(low[2]), parts=facts, triangles=sum(len(t) for _, t in solids),
      flicker=flicker, gap=gap, teams=teams, tight=tight, materials=len(set(looks)))))
'''
NUMBER, POINT2, POINT3, POSITIVE, FLAG, WHOLE = 'a number', '[x, y]', '[x, y, z]', 'a number above 0', 'true or false', 'a whole number from 2 to 200'
SIDES, BEVEL = 'a whole number from 3 to 200', 'a number, 0 for none'
MAKE_COMMON = dict(name='text', shape='text', material='text', at=POINT3, turn=POINT3, ring=WHOLE, row='{"count": 5, "step": [x, y, z]}', mirror='"x", "y" or "xy"')
MAKE_SHAPES = {  # needed, then optional
    'box': (dict(size='three numbers above 0'), dict(bevel=BEVEL)),
    'cylinder': (dict(radius=POSITIVE, height=POSITIVE), dict(top='a number, 0 for a cone', bevel=BEVEL, sides=SIDES)),
    'ball': (dict(size='three numbers above 0'), dict(sides=SIDES)),
    'lathe': (dict(profile='at least 2 points [radius, height]'), dict(smooth=FLAG, bevel=BEVEL, sides=SIDES)),
    'plate': (dict(outline='at least 3 points [x, y]', height=POSITIVE), dict(holes='a list of outlines', bevel=BEVEL)),
    'pipe': (dict(points='at least 2 points [x, y, z]', radius=POSITIVE), dict(end=POSITIVE, closed=FLAG, smooth=FLAG, bevel=BEVEL, sides=SIDES)),
}
MAKE_LOOK = dict(color='"#rrggbb"', metal='0 to 1', rough='0 to 1', alpha='0 to 1', glow='0 or more', image='a file beside the description', size=POSITIVE)


def _distinct(line, closed):
    """The same rule as distinct() in MAKE_PROBE: points closer than 2 micrometres are one point."""
    kept = []
    for p in line:
        if not kept or math.dist(p, kept[-1]) > 2e-6:
            kept.append(p)
    while closed and len(kept) > 1 and math.dist(kept[0], kept[-1]) <= 2e-6:
        kept.pop()
    return kept


def _line_problem(line, closed):
    """Why a drawn line in a plane encloses no clear area, or None."""
    line = _distinct(line, closed)
    sides = list(zip(line, line[1:] + line[:1] if closed else line[1:]))
    if len(line) < 3 and closed:
        return 'has no area'
    for i, (a, b) in enumerate(sides):
        for j in range(i + 1, len(sides)):
            c, d = sides[j]
            if j == i + 1 or closed and not i and j == len(sides) - 1:    # neighbors share a point, they may only not fold back
                corner, a1, d1 = (b, a, d) if j == i + 1 else (a, b, c)
                u, v = [a1[k] - corner[k] for k in (0, 1)], [d1[k] - corner[k] for k in (0, 1)]
                if abs(u[0] * v[1] - u[1] * v[0]) <= 1e-9 * math.hypot(*u) * math.hypot(*v) and u[0] * v[0] + u[1] * v[1] > 0:
                    return f'folds back on itself at [{corner[0]:g}, {corner[1]:g}]'
            elif _sides_meet(a, b, c, d):
                return f'crosses or touches itself near [{c[0]:g}, {c[1]:g}]'
    return None


def _sides_meet(a, b, c, d, reach=2e-6):
    if max(a[0], b[0]) + reach < min(c[0], d[0]) or max(c[0], d[0]) + reach < min(a[0], b[0]) or max(a[1], b[1]) + reach < min(c[1], d[1]) or max(c[1], d[1]) + reach < min(a[1], b[1]):
        return False

    def turn(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    def away(p, q, r):    # distance of p from the side q r
        x, y = r[0] - q[0], r[1] - q[1]
        t = min(1, max(0, ((p[0] - q[0]) * x + (p[1] - q[1]) * y) / (x * x + y * y)))
        return math.hypot(p[0] - q[0] - t * x, p[1] - q[1] - t * y)
    if turn(a, b, c) * turn(a, b, d) < 0 and turn(c, d, a) * turn(c, d, b) < 0:
        return True
    return min(away(a, c, d), away(b, c, d), away(c, a, b), away(d, a, b)) <= reach


def _shape_problem(part):
    """What makes a drawn part ambiguous, or None. Blender would fill it in some way without a word."""
    if part['shape'] == 'lathe':
        line = part['profile']
        wrong = _line_problem(line, math.dist(line[0], line[-1]) <= 2e-6)
        return wrong and f'the profile {wrong}'
    if part['shape'] == 'pipe':
        closed = part.get('closed', False)
        least = 3 if closed else 2
        return f'a pipe needs {least} different points{" to close" if closed else ""}' if len(_distinct(part['points'], closed)) < least else None
    if part['shape'] != 'plate':
        return None
    lines = [('the outline', part['outline']), *((f'hole {i}', hole) for i, hole in enumerate(part.get('holes', []), 1))]
    for name, line in lines:
        wrong = _line_problem(line, True)
        if wrong:
            return f'{name} {wrong}'
    lines = [(name, _distinct(line, True)) for name, line in lines]
    sides = [list(zip(line, line[1:] + line[:1])) for _, line in lines]
    boxes = [[f(p[k] for p in line) for f in (min, max) for k in (0, 1)] for _, line in lines]

    def inside(p, outline):
        return sum((a[1] > p[1]) != (b[1] > p[1]) and p[0] < a[0] + (p[1] - a[1]) / (b[1] - a[1]) * (b[0] - a[0]) for a, b in outline) % 2 == 1
    for i in range(1, len(lines)):
        for j in range(i):
            if any(boxes[i][k] > boxes[j][k + 2] + 1e-5 or boxes[j][k] > boxes[i][k + 2] + 1e-5 for k in (0, 1)):
                continue    # far apart
            if any(_sides_meet(*one, *two) for one in sides[i] for two in sides[j]):
                return f'{lines[i][0]} touches {lines[j][0]}; draw the opening as part of the outline'
            if j and (inside(lines[i][1][0], sides[j]) or inside(lines[j][1][0], sides[i])):
                return f'{lines[i][0]} and {lines[j][0]} lie in each other'
        if not inside(lines[i][1][0], sides[0]):
            return f'{lines[i][0]} lies outside the outline'
    return None


def make_spec(file):
    """The checked description of a prop. A wrong key is named here, before Blender starts."""
    spec = _strict_json(file.read_text(encoding='utf-8-sig'))

    def number(value, low=-1e4, high=1e4):
        return isinstance(value, (int, float)) and not isinstance(value, bool) and low <= value <= high

    def points(value, size, least):
        return isinstance(value, list) and least <= len(value) <= 2000 and all(isinstance(p, list) and len(p) == size and all(map(number, p)) for p in value)

    tests = {NUMBER: number, POSITIVE: lambda v: number(v, 1e-6), FLAG: lambda v: isinstance(v, bool), POINT3: lambda v: points([v], 3, 1),
             WHOLE: lambda v: isinstance(v, int) and number(v, 2, 200), SIDES: lambda v: isinstance(v, int) and number(v, 3, 200), BEVEL: lambda v: number(v, 0), 'text': lambda v: isinstance(v, str) and 0 < len(v.strip()) <= 60 and v.isprintable(),
             'three numbers above 0': lambda v: points([v], 3, 1) and min(v) > 1e-6, 'a number, 0 for a cone': lambda v: number(v, 0),
             'at least 2 points [radius, height]': lambda v: points(v, 2, 2) and all(p[0] >= 0 for p in v),
             'at least 3 points [x, y]': lambda v: points(v, 2, 3), 'at least 2 points [x, y, z]': lambda v: points(v, 3, 2),
             'a list of outlines': lambda v: isinstance(v, list) and all(points(line, 2, 3) for line in v), '"x", "y" or "xy"': lambda v: v in ('x', 'y', 'xy'),
             '{"count": 5, "step": [x, y, z]}': lambda v: isinstance(v, dict) and set(v) == {'count', 'step'} and tests[WHOLE](v['count']) and points([v['step']], 3, 1),
             '"#rrggbb"': lambda v: isinstance(v, str) and re.fullmatch('#[0-9a-fA-F]{6}', v), '0 to 1': lambda v: number(v, 0, 1), '0 or more': lambda v: number(v, 0),
             'a file beside the description': lambda v: isinstance(v, str) and (file.parent / v).is_file()}

    def check(where, row, needed, allowed):
        if not isinstance(row, dict):
            raise ValueError(f'{where}: expected an object with {", ".join(needed or allowed)}')
        for key in needed:
            if key not in row:
                raise ValueError(f'{where}: "{key}" is missing ({needed[key]})')
        for key, value in row.items():
            wanted = needed.get(key) or allowed.get(key)
            if not wanted:
                raise ValueError(f'{where}: unknown key "{key}". Possible: {", ".join((*needed, *allowed))}')
            if not tests[wanted](value):
                raise ValueError(f'{where}: "{key}" has to be {wanted}')

    if not isinstance(spec, dict) or set(spec) - {'name', 'materials', 'parts', 'join'} or not {'name', 'materials', 'parts'} <= set(spec):
        raise ValueError('Expected {"name": ..., "materials": {...}, "parts": [...]} and, if wanted, "join": true')
    if not tests['text'](spec['name']) or not isinstance(spec.get('join', False), bool) or not isinstance(spec['materials'], dict) or not isinstance(spec['parts'], list):
        raise ValueError('"name" is text, "materials" an object, "parts" a list, "join" true or false')
    for name, look in spec['materials'].items():
        if not tests['text'](name):
            raise ValueError(f'material {name[:60]!r}: a name has 1 to 60 printable characters')
        check(f'material {name}', look, {}, MAKE_LOOK)
    total, names = 0, set()
    for at, part in enumerate(spec['parts'], 1):
        where = f"part {at}" + (f" ({part['name']})" if isinstance(part, dict) and isinstance(part.get('name'), str) else '')
        shape = part.get('shape') if isinstance(part, dict) else None
        if not isinstance(shape, str) or shape not in MAKE_SHAPES:
            raise ValueError(f'{where}: "shape" has to be one of {", ".join(MAKE_SHAPES)}')
        needed, allowed = MAKE_SHAPES[shape]
        common = dict(MAKE_COMMON)
        check(where, part, dict({key: common.pop(key) for key in ('name', 'shape', 'material')}, **needed), dict(allowed, **common))
        if part['material'] not in spec['materials']:
            raise ValueError(f"{where}: no material \"{part['material']}\". Described: {', '.join(spec['materials']) or 'none'}")
        if shape == 'lathe' and max(p[0] for p in part['profile']) <= 1e-6:
            raise ValueError(f'{where}: the whole profile lies on the axis')
        wrong = _shape_problem(part)
        if wrong:
            raise ValueError(f'{where}: {wrong}')
        copies = part.get('ring', 1) * part.get('row', {}).get('count', 1) * 2 ** len(part.get('mirror', ''))
        total += copies
        for name in [part['name']] if copies == 1 else [f"{part['name']}{i + 1}" for i in range(min(copies, 501))]:
            if name in names:
                raise ValueError(f'{where}: the name is used twice ({name}; copies are numbered)')
            names.add(name)
    if not 0 < total <= 500:
        raise ValueError(f'Expected 1 to 500 parts, copies included; this is {total}')
    return spec


def make_report(args):
    exe, file = find_blender(args.exe), args.file.resolve(strict=True)
    if not args.sheet and not args.out:
        raise ValueError('Name at least one result: --sheet look.png or --out model.glb')
    spec, wanted = make_spec(file), {}
    inputs = [file, *(file.parent / look['image'] for look in spec['materials'].values() if 'image' in look)]
    for key, endings in (('sheet', ('.png',)), ('out', ('.glb', '.fbx', '.blend'))):
        path = getattr(args, key)
        wanted[key] = path and path.parent.resolve(strict=True) / path.name
        if path and path.suffix.lower() not in endings:
            raise ValueError(f"--{key} has to end in {' or '.join(endings)}")
        if path and wanted[key].exists():
            if any(wanted[key].samefile(source) for source in inputs):
                raise ValueError(f'{path.name} belongs to the description. Choose another name for the result.')
            if not args.replace:
                raise ValueError(f'{path.name} exists. Add --replace to overwrite it.')
    with tempfile.TemporaryDirectory() as folder:    # an old result stays until the new one is complete
        drafts = {key: path and Path(folder).resolve() / f'draft{path.suffix.lower()}' for key, path in wanted.items()}
        report = _probe(exe, 'WORKSHOP_MAKE ', ['--python-expr', MAKE_PROBE, '--', str(file), *(str(drafts[key] or '') for key in ('sheet', 'out'))])
        for path in filter(None, drafts.values()):
            if not path.is_file():
                raise ValueError(f'Blender wrote no {path.suffix} file')
        for key, path in wanted.items():
            if path:
                shutil.copyfile(drafts[key], path)
    size, notes = report['size'], []
    seen = [row for row in report['flicker'] if not row['plain']]
    same = len(report['flicker']) - len(seen)
    for row in seen[:6]:
        a, b = row['parts']
        notes.append(f"CHECK flicker: {a} and {b} show {row['area'] * 1e4:.3g} cm2 in one plane near ({', '.join(f'{v + 0.:.3g}' for v in row['near'])}); move one by {max(.1, report['gap'] * 2000):.2g} mm or more")
    if len(seen) > 6:
        notes.append(f'CHECK flicker: {len(seen) - 6} more pairs')
    if same:
        a, b = next(row['parts'] for row in report['flicker'] if row['plain'])
        notes.append(f'NOTE {same} pairs share a plane and one plain color, such as {a} and {b}: invisible until the material gets an image')
    for team in report['teams'][1:7]:
        notes.append(f"CHECK loose: {', '.join(team[:4])}{' ...' if len(team) > 4 else ''} touches nothing")
    if len(report['teams']) > 7:
        notes.append(f"CHECK loose: {len(report['teams']) - 7} more")
    for name in report['tight']:
        notes.append(f'CHECK tight: {name} is thicker than its bend and folds into itself; widen the bend or make the pipe thinner')
    for row in report['parts']:
        if row['open']:
            notes.append(f"CHECK open: {row['part']} has {row['open']} open edges; end its profile at radius 0 or lead it back inside to its first point")
    if abs(report['lowest']) > max(size) * .002:
        notes.append(f"NOTE the lowest point is at {report['lowest']:.3g} m, not on the floor")
    lines = [f"{len(report['parts'])} parts, {report['triangles']} triangles, {report['materials']} materials, {' x '.join(f'{v:.3g}' for v in size)} m", *notes,
             *(f'Wrote {path}' for path in wanted.values() if path)]
    return report, any(note.startswith('CHECK') for note in notes), lines


# What the importers do with names, from the Godot documentation and an import into Godot 4.8.
GODOT_NODES = {'noimp': 'is left out', 'colonly': 'turns into an invisible collision body', 'convcolonly': 'turns into an invisible collision body',
               'col': 'gets a collision body', 'convcol': 'gets a collision body', 'occ': 'gets an occluder', 'occonly': 'turns into an invisible occluder',
               'navmesh': 'turns into an invisible navigation mesh', 'vehicle': 'becomes a VehicleBody3D', 'wheel': 'becomes a VehicleWheel3D', 'rigid': 'becomes a RigidBody3D and falls'}
GODOT_LOOKS = {'alpha': 'is drawn with transparency', 'vcol': 'is colored by vertex colors'}
ROBLOX_BODY = {'DynamicHead': (4000, ('Head',)), 'Torso': (1750, ('UpperTorso', 'LowerTorso')),
               **{side + limb: (1248, tuple(side + part for part in parts)) for side in ('Left', 'Right')
                  for limb, parts in (('Arm', ('UpperArm', 'LowerArm', 'Hand')), ('Leg', ('UpperLeg', 'LowerLeg', 'Foot')))}}


def godot_ending(name, endings):
    """The import hint Godot reads from a name: -col, _col or $col at the end, trailing digits ignored, or $col anywhere."""
    text = re.sub(r'[\d.\s]+$', '', name.lower())
    for ending in sorted(endings, key=len, reverse=True):
        if text.endswith(('-' + ending, '_' + ending)) or '$' + ending in text:
            return ending
    return None


class Gltf:
    """A .glb or .gltf without Blender."""
    def __init__(self, file):
        data = file.read_bytes()
        self.folder, self.binary = file.parent, None
        if data[:4] == b'glTF':
            if len(data) < 20 or struct.unpack_from('<I', data, 4)[0] != 2:
                raise ValueError('Expected glTF 2.0')
            at, text = 12, None
            while at + 8 <= len(data):
                length, kind = struct.unpack_from('<I4s', data, at)
                chunk = data[at + 8:at + 8 + length]
                if kind == b'JSON':
                    text = chunk
                elif kind == b'BIN\0' and self.binary is None:
                    self.binary = chunk
                at += 8 + length
            data = text or b''
        self.json = _strict_json(data.decode('utf-8-sig'))
        if not isinstance(self.json, dict) or 'asset' not in self.json:
            raise ValueError('This is no glTF file')
        self.buffers = {}

    def rows(self, name):
        return self.json.get(name, [])

    def view(self, index):
        view = self.rows('bufferViews')[index]
        if {'KHR_meshopt_compression', 'EXT_meshopt_compression'} & set(view.get('extensions', {})):
            raise ValueError('The file is compressed (meshopt). Check the uncompressed export.')
        number = view['buffer']
        if number not in self.buffers:
            uri = self.rows('buffers')[number].get('uri')
            self.buffers[number] = self.binary or b'' if uri is None else self.file(uri)
        start = view.get('byteOffset', 0)
        return self.buffers[number][start:start + view['byteLength']], view.get('byteStride')

    def file(self, uri):
        if uri.startswith('data:'):
            return base64.b64decode(uri.partition(',')[2])
        return (self.folder / unquote(uri)).read_bytes()

    def values(self, index):
        row = self.rows('accessors')[index]
        letter = {5120: 'b', 5121: 'B', 5122: 'h', 5123: 'H', 5125: 'I', 5126: 'f'}[row['componentType']]
        shape = struct.Struct('<' + letter * {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[row['type']])
        if 'bufferView' not in row or 'sparse' in row:
            raise ValueError('The file is compressed (Draco) or has sparse data. Check the uncompressed export.')
        data, stride = self.view(row['bufferView'])
        start = row.get('byteOffset', 0)
        scale = {'B': 255, 'H': 65535}.get(letter, 1) if row.get('normalized') else 1
        return [tuple(v / scale for v in found) if scale != 1 else found for found in (shape.unpack_from(data, start + i * (stride or shape.size)) for i in range(row['count']))]

    def image_size(self, row):
        data = self.view(row['bufferView'])[0] if 'bufferView' in row else self.file(row['uri'])
        if data[:8] == b'\x89PNG\r\n\x1a\n':
            return struct.unpack_from('>II', data, 16)
        if data[:4] == b'RIFF' and data[8:12] == b'WEBP' and len(data) >= 30:
            kind = data[12:16]
            if kind == b'VP8X':
                return tuple(1 + int.from_bytes(data[at:at + 3], 'little') for at in (24, 27))
            if kind == b'VP8L':
                bits = int.from_bytes(data[21:25], 'little')
                return 1 + (bits & 0x3FFF), 1 + (bits >> 14 & 0x3FFF)
            return tuple(v & 0x3FFF for v in struct.unpack_from('<HH', data, 26))
        at = 2
        while data[:2] == b'\xff\xd8' and at + 9 < len(data) and data[at] == 255:
            if 0xC0 <= data[at + 1] <= 0xCF and data[at + 1] not in (0xC4, 0xC8, 0xCC):
                return struct.unpack_from('>HH', data, at + 5)[::-1]
            at += 2 + struct.unpack_from('>H', data, at + 2)[0]
        return None


def godot_notes(gltf):
    notes = []

    def named(kind, rows, endings):
        for row in rows:
            name = row.get('name', '')
            ending = godot_ending(name, endings)
            if ending:
                meant = re.search('-' + ending + r'[\d.\s]*$', name.lower())    # with a hyphen somebody wrote it for Godot
                notes.append(f"{'NOTE' if meant else 'CHECK'} {kind} {name}: {endings[ending]} because of \"{ending}\"")
    joints = {i for skin in gltf.rows('skins') for i in skin['joints']}
    nodes = [node for i, node in enumerate(gltf.rows('nodes')) if i not in joints]
    named('object', [node for node in nodes if 'mesh' in node], GODOT_NODES)
    named('empty', [node for node in nodes if 'mesh' not in node], {key: GODOT_NODES[key] for key in ('noimp', 'vehicle', 'wheel')})
    objects = {node['mesh'] for node in nodes if 'mesh' in node and not godot_ending(node.get('name', ''), GODOT_NODES)}
    named('mesh data', [mesh for i, mesh in enumerate(gltf.rows('meshes')) if i in objects], {key: GODOT_NODES[key] for key in ('col', 'convcol', 'occ')})
    named('material', gltf.rows('materials'), GODOT_LOOKS)
    clips = [clip.get('name', '') for clip in gltf.rows('animations')]
    loops = [name for name in clips if re.match('loop|cycle', name.lower()) or re.search(r'(loop|cycle)$', re.sub(r'[\d.\s]+$', '', name.lower()))]
    if clips:
        notes.append(f"NOTE clips that repeat: {', '.join(loops) or 'none'}; that play once: {', '.join(n for n in clips if n not in loops) or 'none'}. "
                     'A name that begins or ends with loop or cycle repeats')
    return notes


def roblox_notes(gltf, kind):
    notes, nodes = [], gltf.rows('nodes')
    meshes = [(node.get('name', f"mesh {node['mesh']}"), node) for node in nodes if 'mesh' in node]    # names may repeat
    cages = {name for name, _ in meshes if name.endswith(('_InnerCage', '_OuterCage'))}
    solid, counts = [name for name, _ in meshes if name not in cages], Counter()
    for name, node in meshes:
        parts = gltf.rows('meshes')[node['mesh']]['primitives']
        if any(part.get('mode', 4) != 4 for part in parts):
            notes.append(f'CHECK {name}: lines, points or strips instead of triangles')
        count = sum(gltf.rows('accessors')[part.get('indices', part['attributes']['POSITION'])]['count'] // 3 for part in parts)
        counts[name] += count
        if name in cages:
            continue
        if count > 20000:
            notes.append(f'CHECK {name}: {count} triangles, a mesh may have 20000')
        if len({part.get('material') for part in parts}) > 1:
            notes.append(f'CHECK {name}: {len(parts)} materials, a mesh may have one')
        if 'skin' in node:
            joints = gltf.rows('skins')[node['skin']]['joints']
            children = {child for joint in joints for child in nodes[joint].get('children', [])}
            roots = {at for at, joint in enumerate(joints) if joint not in children and nodes[joint].get('name', '').lower().startswith(('root', 'humanoidroot'))}
            most = held = 0
            for part in parts:
                sets = [(gltf.values(part['attributes'][f'JOINTS_{i}']), gltf.values(part['attributes'][f'WEIGHTS_{i}']))
                        for i in range(8) if f'JOINTS_{i}' in part['attributes']]
                for row in zip(*(zip(a, b) for a, b in sets)):
                    used = [joint for joint_row, weights in row for joint, weight in zip(joint_row, weights) if weight > 1e-4]
                    most, held = max(most, len(used)), held + bool(roots & set(used))
            if most > 4:
                notes.append(f'CHECK {name}: up to {most} bones per vertex, 4 are allowed')
            if held:
                notes.append(f'CHECK {name}: {held} vertices follow the root bone, which must move none')
    for skin in gltf.rows('skins'):
        scaled = [nodes[j].get('name', str(j)) for j in skin['joints'] if any(abs(v - 1) > 1e-3 for v in nodes[j].get('scale', (1, 1, 1)))]
        if scaled:
            notes.append(f"CHECK bones with a scale other than 1: {', '.join(scaled[:5])}")
    if len(gltf.rows('animations')) > 1:
        notes.append(f"CHECK {len(gltf.rows('animations'))} clips: a file may carry one, export the others separately")
    biggest = 4096 if kind == 'mesh' else 2048
    for at, image in enumerate(gltf.rows('images')):
        size = gltf.image_size(image)
        if not size:
            notes.append(f"NOTE image {image.get('name', at)}: size not checked, only PNG, JPEG and WebP are read")
        elif max(size) > biggest:
            notes.append(f"CHECK image {image.get('name', at)}: {size[0]} x {size[1]}, at most {biggest}{' in the Marketplace' if biggest == 2048 else ''}")
    if kind in ('rigid', 'layered'):
        if len(solid) != 1:
            notes.append(f'CHECK an accessory is one mesh, this file has {len(solid)}')
        for name in dict.fromkeys(solid):
            if counts[name] > 4000:
                notes.append(f'CHECK {name}: {counts[name]} triangles, an accessory may have 4000')
            lack = [name + cage for cage in ('_InnerCage', '_OuterCage') if name + cage not in cages]
            if kind == 'layered' and lack:
                notes.append(f"CHECK missing: {', '.join(lack)}")
    if kind == 'body':
        wanted = [part for _, parts in ROBLOX_BODY.values() for part in parts]
        lack = [part + '_Geo' for part in wanted if part + '_Geo' not in solid]
        more = Counter(solid) - Counter(part + '_Geo' for part in wanted)
        if more:
            notes.append(f"CHECK a body is 15 meshes, too many here: {', '.join(more)}")
        if lack:
            notes.append(f"CHECK missing meshes: {', '.join(lack)}")
        lack = [part + '_OuterCage' for part in wanted if not {part + '_OuterCage', part + '_Geo_OuterCage'} & cages]
        if lack:
            notes.append(f"CHECK missing outer cages: {', '.join(lack)}")
        for asset, (limit, parts) in ROBLOX_BODY.items():
            total = sum(counts.get(part + '_Geo', 0) for part in parts)
            if total > limit:
                notes.append(f"CHECK {asset}: {total} triangles in {' + '.join(parts)}, together {limit} are allowed")
    return notes


def engine_report(args):
    file = args.file.resolve(strict=True)
    if file.suffix.lower() not in ('.glb', '.gltf'):
        raise ValueError('Expected a .glb or .gltf file. For Roblox export one beside the .fbx to check it.')
    try:
        gltf = Gltf(file)
        notes = godot_notes(gltf) if args.target == 'godot' else roblox_notes(gltf, args.kind)
    except (KeyError, IndexError, TypeError, struct.error, UnicodeDecodeError) as exc:
        raise ValueError(f'Damaged glTF file: {type(exc).__name__} {exc}') from None
    failed = any(note.startswith('CHECK') for note in notes)
    count = len(gltf.rows('meshes'))
    lines = [f"{file.name} for {args.target}: {count} mesh{'es' * (count != 1)}, {len(gltf.rows('materials'))} materials, {len(gltf.rows('animations'))} clips", *notes]
    lines.append({'godot': 'Rename in Blender, or switch off nodes/use_name_suffixes in the import settings.' if failed else 'No name triggers an import rule by accident.',
                  'roblox': 'From the published limits, not an import. Holes and inner faces: intake.'}[args.target])
    return dict(target=args.target, notes=notes), failed, lines


def keys_report(args):
    names = ARKIT_KEYS if args.arkit else args.key
    if len(names) != len(set(names)) or not all(n.strip() for n in names):
        raise ValueError('Use distinct, nonempty channel names')
    return scene_probe(args, 'WORKSHOP_KEYS ', KEY_PROBE, names)


def _failure(run):
    """Blender repeats the whole --python-expr after a traceback. Report the exception, not our own source."""
    lines = f'{run.stderr}\n{run.stdout}'.strip().splitlines()
    trace = next((at for at, line in enumerate(lines) if line.startswith('Traceback')), len(lines))
    reason = next((line for line in lines[trace:] if re.match(r'[\w.]*(?:Error|Exception|Exit)\b', line)), None)
    return reason.removeprefix('ValueError: ') if reason else ' | '.join(lines[-4:]) or 'no output'


def _probe(exe, marker, arguments):
    try:
        run = subprocess.run([exe, '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '3',
                              *arguments], capture_output=True, encoding='utf-8', errors='replace', timeout=240, env=blender_env(exe))
    except subprocess.TimeoutExpired:  # its message would repeat the whole probe
        raise ValueError('Blender did not finish within 240 seconds. Use fewer frames or a lighter copy.') from None
    records = [row for row in run.stdout.splitlines() if row.startswith(marker)]
    if run.returncode or len(records) != 1:
        raise ValueError(f'Probe failed (exit {run.returncode}): {_failure(run)}')
    return _strict_json(records[0][len(marker):])


def caps_probe(exe):
    return _probe(find_blender(exe), 'WORKSHOP_CAPS ', ['--python-expr', CAPS_PROBE])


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


def quoted(path, windows):
    if not windows:
        return shlex.quote(path)
    return path if re.fullmatch(r'[\w./:~-]+', path) else f'"{path}"'    # cmd does not know single quotes


def show(text):
    """Print commands that run as they stand: from the reader's folder and, on Windows, without `python3`."""
    def command(match):
        script = match[1]
        if away:
            script = quoted((ROOT / script).as_posix(), os.name == 'nt')
        return f"{'python' if os.name == 'nt' else 'python3'} {script}"

    try:
        away = Path.cwd().resolve() != ROOT
    except OSError:    # the folder is gone
        away = True
    print(re.sub(r'python3 (scripts/\w+\.py)', command, text))


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):    # a closed or replaced stream has nothing to set
            # A pipe on Windows would use a code page without arrows. Folder names on Linux can hold any bytes.
            stream.reconfigure(encoding='utf-8', errors='surrogateescape', newline='\n')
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
    fit.add_argument('--overlay', type=Path, metavar='NEW.png', help='also draw the lines of the drawing over the render; needs Blender')
    fit.add_argument('--images', nargs=2, type=Path, metavar=('DRAWING', 'RENDER'), help='the two files the anchors were read in')
    fit.add_argument('--exe', help='Blender executable, for --overlay')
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
    strain = actions.add_parser('strain', help='find stretched or collapsed surface and abrupt frames on a trusted local mesh')
    strain.add_argument('file', type=Path)
    strain.add_argument('mesh', help='exact object name')
    span = strain.add_mutually_exclusive_group()
    span.add_argument('--range', nargs=2, type=int, metavar=('START', 'END'), help='every frame (default: scene range)')
    span.add_argument('--frames', nargs='+', type=int, metavar='FRAME', help='single poses; skips the motion check')
    strain.add_argument('--rest', type=int, metavar='FRAME', help='compare with this frame instead of the rest pose')
    strain.add_argument('--limit', type=float, default=2, help='length ratio that counts as stretched or squashed (default: 2)')
    cuts = actions.add_parser('cuts', help='compare direction and speed across camera cuts in a trusted local scene')
    cuts.add_argument('file', type=Path)
    cuts.add_argument('carrier', help='object the eye follows into the cut, or Armature:Bone')
    cuts.add_argument('--into', help='object or Armature:Bone it follows after the cut (default: the same)')
    cuts.add_argument('--at', nargs='+', type=int, metavar='FRAME', help='first frame of each new shot, instead of camera markers')
    cuts.add_argument('--window', type=int, default=2, help='frames measured on each side (default: 2)')
    grid = actions.add_parser('grid', help='write a gridded PNG of an image to read source-pixel coordinates for fit')
    grid.add_argument('image', type=Path)
    grid.add_argument('--out', type=Path, required=True, help='new PNG; never overwritten')
    grid.add_argument('--region', nargs=4, type=int, metavar=('X0', 'Y0', 'X1', 'Y1'), help='crop in source pixels')
    grid.add_argument('--step', type=int, default=0, help='pixels between lines (default: chosen for the view)')
    grid.add_argument('--mark', nargs=2, type=float, action='append', default=[], metavar=('X', 'Y'),
                      help='draw a numbered cross to check a reading; repeat for more')
    intake = actions.add_parser('intake', help='check a generated, scanned or downloaded model for hidden faults before editing it')
    intake.add_argument('file', type=Path, help='trusted local .blend, .glb, .gltf, .obj or .fbx')
    intake.add_argument('--mesh', help='one object by its exact name, also from another scene (default: every mesh of the active scene)')
    layers = actions.add_parser('layers', help='check that a part stays under its cover: skin under clothes, scalp under hair, a gem under its trim')
    layers.add_argument('file', type=Path, help='trusted local .blend, .glb, .gltf, .obj or .fbx')
    layers.add_argument('part', help='the inner part: exact name of an object or material')
    layers.add_argument('cover', nargs='+', help='what lies over it: one or more objects or materials')
    layers.add_argument('--frames', nargs='+', type=int, metavar='FRAME', help='poses to check (default: the saved frame)')
    layers.add_argument('--reach', type=float, default=0, help='how far apart the two may be, in scene units (default: 2%% of the part)')
    layers.add_argument('--points', type=int, default=20000, help='sampled points per frame (default: 20000)')
    feet = actions.add_parser('feet', help='measure whether planted feet slide, and how fast a walk in place has to travel')
    feet.add_argument('file', type=Path, help='trusted local .blend, .glb, .gltf or .fbx')
    feet.add_argument('bone', nargs='*', help='foot bones, toes follow along (default: found by name)')
    feet.add_argument('--clip', action='append', help='one action by its exact name, repeat for more (default: the scene of a .blend, else every clip)')
    feet.add_argument('--range', nargs=2, type=int, metavar=('START', 'END'), help='frames (default: the whole clip)')
    feet.add_argument('--floor', type=float, default=0, help='height of the floor in scene units (default: 0)')
    feet.add_argument('--rig', help='armature, if several fit')
    make = actions.add_parser('make', help='build a prop from a short JSON description, look at it and check it')
    make.add_argument('file', type=Path, help='the description, see section part-kit')
    make.add_argument('--sheet', type=Path, help='write a .png with four views')
    make.add_argument('--out', type=Path, help='write the model: .glb, .fbx or .blend')
    make.add_argument('--replace', action='store_true', help='overwrite these two files')
    engine = actions.add_parser('engine', help='check a .glb against the import rules of Godot or the limits of Roblox, without Blender')
    engine.add_argument('target', choices=('godot', 'roblox'))
    engine.add_argument('file', type=Path, help='.glb or .gltf')
    engine.add_argument('--kind', choices=('mesh', 'rigid', 'layered', 'body'), default='mesh', help='Roblox: plain mesh, rigid or layered accessory, or character body (default: mesh)')
    engine.add_argument('--json', action='store_true', help='print every finding')
    for probe in (strain, cuts, grid, intake, layers, feet, make):
        probe.add_argument('--exe', help='Blender executable')
        probe.add_argument('--json', action='store_true', help='print every measurement')
    caps = actions.add_parser("caps", help="probe what the installed Blender offers (engines, nodes, APIs); runs it read-only")
    caps.add_argument("--exe", help="Blender executable (default: PATH, then the usual install folder)")
    caps.add_argument("--json", action="store_true", help="print the raw probe record")
    args = parser.parse_args()
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))  # an orderly exit stops Blender and removes an unfinished grid
    if args.command == "list":
        print("\n".join(f"{key}: {item['choose_when']}" for key, item in cards.items()))
    elif args.command in ("subject", "find", "section", "style"):
        try:
            if args.command == "subject":
                show(subject_text(args.words))
            elif args.command == "find":
                show(find_text(args))
            elif args.command == "style":
                show(style_text(args))
            else:
                show(section_text(args))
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
            if bool(args.overlay) != bool(args.images):
                raise ValueError('--overlay and --images DRAWING RENDER belong together')
            job = _strict_json(args.file.read_text(encoding='utf-8'))
            report, notes = fit_report(job), []
            if args.overlay:
                report['overlay'], notes = overlay_report(args, job)
        except (OSError, ValueError, OverflowError, RecursionError, subprocess.SubprocessError) as exc:
            parser.exit(2, f'Invalid fit: {exc}\n')
        print(json.dumps(report, indent=2) if args.json else readable([*fit_text(report).split('\n'), *notes]))
        raise SystemExit(int(any(r['status'] != 'within' for r in report['checks'])))
    elif args.command == 'orbit':
        try:
            report = orbit_report(args)
        except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
            parser.exit(2, f'{exc}\n')
        changed = report['max_delta'] > report['tolerance'] or bool(report['blocked'])
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            status = 'DRIFT' if report['max_delta'] > report['tolerance'] else 'UNCLEAR' if changed else 'STABLE'
            print(readable([f"{status} {report['object']}: max {report['max_delta']:.6g} "
                            f"at {report['worst_degrees']} degrees (limit {report['tolerance']:.6g})", *blocked_note(report), report['scope']]))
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
            print(readable([f"{report['object']}: {len(rows) - len(failures)}/{len(rows)} moving keys at {report['weights']}",
                            report['scope'], *failures]))
        raise SystemExit(int(bool(failures)))
    elif args.command in ('strain', 'cuts', 'grid', 'intake', 'layers', 'feet', 'make', 'engine'):
        try:
            report, failed, lines = dict(strain=strain_report, cuts=cuts_report, grid=grid_report,
                                         intake=intake_report, layers=layers_report, feet=feet_report, make=make_report, engine=engine_report)[args.command](args)
        except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
            parser.exit(2, f'{exc}\n')
        print(json.dumps(report, indent=2) if args.json else readable(lines))
        raise SystemExit(int(failed))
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
