#!/usr/bin/env python3
"""Check an asset build-spec before any modelling, then hold the build to it.

The spec is one checked description of the asset; the builder takes it as the
only input with a fixed seed and hashes its output. Same spec -> same bytes.

Expected shape:
{
  "name": "sea-crate",
  "unit": "m",                          // optional, only "m" is accepted
  "parts": [
    {"id": "body", "dims": [0.4, 0.3, 0.5], "known_dims": "published"},
    {"id": "lid", "dims": [0.4, 0.3, 0.04], "known_dims": "guessed:low",
     "parent": "body",
     "joint": {"type": "hinge", "axis": "x", "offset": [0.0, -0.15, 0.27]}}
  ],
  "facts": [{"what": "overall height", "value": 0.54,
             "known": "measured", "source": "caliper photo, 2026-11"}],
  "target": "godot", "renderer": "eevee", "notes": "...",   // optional
  "materials": ["paint", "rope"]                             // optional
}
Every part says how its dimensions are known: measured, published, derived or
guessed:low|medium|high. measured/published facts need a source. Exit 0 = OK,
1 = fix the spec (one line per problem), 2 = the file itself is unusable.
Adapted in spirit from github.com/rtmandreyev/construct (Apache-2.0); this is
the workshop's own minimal validator with the builder-hash contract.
"""
import json
import math
import re
import sys

TOP_KEYS = {'name', 'unit', 'parts', 'facts', 'target', 'renderer', 'notes', 'materials'}
PART_KEYS = {'id', 'dims', 'known_dims', 'parent', 'joint'}
JOINT_KEYS = {'type', 'axis', 'offset'}
JOINT_TYPES = {'hinge', 'ball', 'slider', 'fixed'}
AXES = {'x', 'y', 'z'}
TAG = re.compile(r'^(measured|published|derived|guessed:(low|medium|high))$')
FACT_KEYS = {'what', 'value', 'known', 'source'}


def positive3(value):
    return (isinstance(value, list) and len(value) == 3
            and all(isinstance(c, (int, float)) and math.isfinite(c) and c > 0 for c in value))


def finite3(value):
    return (isinstance(value, list) and len(value) == 3
            and all(isinstance(c, (int, float)) and math.isfinite(c) for c in value))


def check(spec):
    problems = []
    if not isinstance(spec, dict):
        return ['spec: a JSON object is expected; fix: keep the shape shown in this help']
    for key in sorted(set(spec) - TOP_KEYS):
        problems.append(f'spec key {key!r}: unknown; fix: allowed are {sorted(TOP_KEYS)}')
    name = spec.get('name')
    if not (isinstance(name, str) and name.strip()):
        problems.append('spec.name: a non-empty string is required; fix: name the asset')
    if spec.get('unit', 'm') != 'm':
        problems.append('spec.unit: only "m" is accepted; fix: convert to metres and keep one unit')
    parts = spec.get('parts')
    if not (isinstance(parts, list) and parts):
        problems.append('spec.parts: at least one part is required; fix: list the named parts')
        parts = []
    ids, by_id = set(), {}
    for index, part in enumerate(parts):
        where = f'part[{index}]'
        if not isinstance(part, dict):
            problems.append(f'{where}: an object is expected; fix: use the body/lid shape above')
            continue
        for key in sorted(set(part) - PART_KEYS):
            problems.append(f'{where} key {key!r}: unknown; fix: allowed are {sorted(PART_KEYS)}')
        pid = part.get('id')
        if not (isinstance(pid, str) and pid.strip()):
            problems.append(f'{where}.id: a non-empty string is required; fix: name the part')
            continue
        where = f'part {pid!r}'
        if pid in ids:
            problems.append(f'{where}.id: duplicate; fix: every id once')
            continue
        ids.add(pid)
        by_id[pid] = part
        if 'dims' in part and not positive3(part['dims']):
            problems.append(f'{where}.dims: three positive finite numbers in metres are required; fix: [x, y, z] outer size')
        known = part.get('known_dims')
        if known is None:
            problems.append(f'{where}.known_dims: missing; fix: measured | published | derived | guessed:low|medium|high')
        elif not (isinstance(known, str) and TAG.match(known)):
            problems.append(f'{where}.known_dims: {known!r} is not a known tag; fix: measured | published | derived | guessed:low|medium|high')
        if 'parent' in part and part['parent'] is not None:
            parent = part['parent']
            if not isinstance(parent, str):
                problems.append(f'{where}.parent: a part id or null is required; fix: reference one part id')
            elif parent == pid:
                problems.append(f'{where}.parent: a part cannot contain itself; fix: pick another parent')
        joint = part.get('joint')
        if joint is not None:
            if not isinstance(joint, dict):
                problems.append(f'{where}.joint: an object {sorted(JOINT_KEYS)} is expected; fix: use type/axis/offset')
                continue
            for key in sorted(set(joint) - JOINT_KEYS):
                problems.append(f'{where}.joint key {key!r}: unknown; fix: allowed are {sorted(JOINT_KEYS)}')
            jtype = joint.get('type')
            if jtype not in JOINT_TYPES:
                problems.append(f'{where}.joint.type: {jtype!r} is not a known joint; fix: one of {sorted(JOINT_TYPES)}')
            if jtype in ('hinge', 'slider') and joint.get('axis') not in AXES:
                problems.append(f'{where}.joint.axis: hinge and slider need "x", "y" or "z"; fix: set the motion axis')
            if 'offset' in joint and not finite3(joint['offset']):
                problems.append(f'{where}.joint.offset: three finite numbers in metres; fix: offset from the parent pivot')

    for pid, part in by_id.items():
        parent = part.get('parent')
        seen, walker = {pid}, parent
        while isinstance(walker, str) and walker in by_id:
            if walker in seen:
                problems.append(f'part {pid!r}.parent: cycle through {sorted(set(by_id) & seen)}; fix: one parent per part, no loops')
                break
            seen.add(walker)
            walker = by_id[walker].get('parent')
        if isinstance(parent, str) and parent and parent not in by_id:
            problems.append(f'part {pid!r}.parent: {parent!r} is not a listed part; fix: add it or point at an existing id')

    facts = spec.get('facts', [])
    if not isinstance(facts, list):
        problems.append('spec.facts: a list is required; fix: list the size facts or remove the key')
        facts = []
    for index, fact in enumerate(facts):
        where = f'fact[{index}]'
        if not isinstance(fact, dict):
            problems.append(f'{where}: an object is expected; fix: use what/value/known/source')
            continue
        for key in sorted(set(fact) - FACT_KEYS):
            problems.append(f'{where} key {key!r}: unknown; fix: allowed are {sorted(FACT_KEYS)}')
        if not (isinstance(fact.get('what'), str) and fact['what'].strip()):
            problems.append(f'{where}.what: a non-empty string is required; fix: name the size')
        value = fact.get('value')
        if not (isinstance(value, (int, float)) and math.isfinite(value)):
            problems.append(f'{where}.value: a finite number in metres is required; fix: give the measured number')
        known = fact.get('known')
        if not (isinstance(known, str) and TAG.match(known)):
            problems.append(f'{where}.known: {known!r} is not a known tag; fix: measured | published | derived | guessed:low|medium|high')
        elif known in ('measured', 'published') and not (isinstance(fact.get('source'), str) and fact['source'].strip()):
            problems.append(f'{where}.source: measured/published facts need a source; fix: say where it comes from')
    materials = spec.get('materials', [])
    if not (isinstance(materials, list) and all(isinstance(m, str) and m.strip() for m in materials)):
        problems.append('spec.materials: a list of non-empty names; fix: ["paint", "rope"] or remove the key')
    return sorted(problems)


def summary(spec):
    parts = spec.get('parts', [])
    dims = [p.get('known_dims', '') for p in parts if isinstance(p, dict)]
    joints = sum(1 for p in parts if isinstance(p, dict) and p.get('joint') is not None)
    tallies = {tag: sum(1 for d in dims if d == tag or d.startswith(tag + ':'))
               for tag in ('measured', 'published', 'derived', 'guessed')}
    return (f'SPEC OK: {spec.get("name")}; parts={len(parts)} (joints={joints}); dims: '
            f'measured={tallies["measured"]} published={tallies["published"]} '
            f'derived={tallies["derived"]} guessed={tallies["guessed"]}; '
            'contract: one builder, this spec as sole input, fixed seed; hash the output and rerun to compare')


def main(argv):
    if len(argv) != 2:
        print((__doc__ or '').strip().splitlines()[0], file=sys.stderr)
        print('usage: python3 buildspec.py SPEC.json', file=sys.stderr)
        return 2
    try:
        with open(argv[1], encoding='utf-8') as handle:
            spec = json.load(handle)
    except FileNotFoundError:
        print(f'problem: file {argv[1]!r} was not found; fix: pass the spec path', file=sys.stderr)
        return 2
    except json.JSONDecodeError as error:
        print(f'problem: spec {argv[1]} line {error.lineno} column {error.colno}: {error.msg}; '
              'fix: the file must be one JSON object', file=sys.stderr)
        return 2
    problems = check(spec)
    for problem in problems:
        print(f'problem: {problem}')
    if problems:
        return 1
    print(summary(spec))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
