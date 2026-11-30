"""Replay workshop retrievals against two snapshots; use the real Hermes skill_view JSON.

Run with tiktoken 0.12.0 and pass the installed Hermes workspace and interpreter.
This does not start a provider session or estimate its cache hits.
"""

import argparse
from importlib import import_module
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


SLUG = "blender-workshop"
MIRROR = "Meine Mirror-Naht sieht geschlossen aus. Wie prüfe ich, ob sie wirklich verschweisst ist?"
FACE = "Wie erzeuge ich für eine originale Anime-Figur einen kontrollierbaren Gesichtsschatten?"
COMBINED = "Erstelle einen originalen Charakter im 90er-Anime-Look, der im Godot-Spiel aus der vorgesehenen Kamera gut lesbar ist."
FOLLOWUP = "Beim Herauszoomen verschwindet die Gesichtskontur."

CASES = {
    "mirror": (MIRROR, (('shell', 'card', 'model'), ('view', 'references/modeling.md')),
               (('shell', 'find', MIRROR),)),
    "face": (FACE, (('shell', 'subject', 'Koikatsu'), ('view', 'references/character-surfaces.md')),
             (('shell', 'find', FACE),)),
    "anime-godot": (COMBINED, (('shell', 'card', 'anime'), ('shell', 'card', 'game'),
                              ('view', 'references/character-surfaces.md'), ('view', 'references/game-assets.md')),
                    (('shell', 'find', '--style', 'anime-90s', '--target', 'godot', COMBINED),
                     ('shell', 'section', '--target', 'godot', 'godot-export'),
                     ('shell', 'section', '--style', 'anime-90s', '--target', 'godot', 'anime-90s-motion'))),
    # Same task as anime-godot: reuse all previously loaded text, including the entry point.
    "outline-followup": (FOLLOWUP, (), (('shell', 'find', '--target', 'godot', '--seen', 'godot-export', FOLLOWUP),)),
    "mirror-no-shell": (MIRROR, (('view', 'references/field-cards.md'), ('view', 'references/modeling.md')),
                        (('view', 'references/production-atlas.md'), ('view', 'references/quick/mirror-seam.md'))),
    "face-no-shell": (FACE, (('view', 'references/production-atlas.md'), ('view', 'references/character-surfaces.md')),
                      (('view', 'references/production-atlas.md'), ('view', 'references/quick/face-shadow.md'))),
}


def measure(root, work, hermes_python, hermes_source, side, tokenizer):
    home = work / side / "hermes-home"
    skill = home / "skills" / SLUG
    shutil.copytree(root / "skills" / SLUG, skill, ignore=shutil.ignore_patterns("__pycache__"))
    env = {**os.environ, "HERMES_HOME": str(home), "PYTHONPATH": str(hermes_source)}

    def view(path=None):
        cmd = "from tools.skills_tool import skill_view; import sys; print(skill_view(*sys.argv[1:]))"
        payload = subprocess.check_output([hermes_python, '-B', '-c', cmd, SLUG, *([path] if path else [])],
                                          cwd=work, env=env, text=True, timeout=30).rstrip('\n')
        result = json.loads(payload)
        if result.get('success') is not True:
            raise RuntimeError(result)
        return payload, result

    def tokens(text):
        return len(tokenizer.encode_ordinary(text))

    entry_payload, entry = view()
    raw = work / side / "entry.json"
    raw.write_text(entry_payload + '\n', encoding='utf-8')
    stats = {
        'entry_content': tokens(entry['content']),
        'entry_result': tokens(entry_payload),
        'listed_paths': sum(map(len, (entry.get('linked_files') or {}).values())),
        'linked_files_json': tokens(json.dumps(entry.get('linked_files'), ensure_ascii=False)),
        'cases': {},
    }
    for key, (prompt, before, after) in CASES.items():
        plan = before if side == 'before' else after
        is_followup = key == 'outline-followup'
        item = {'query': prompt, 'query_tokens': tokens(prompt), 'entry_tokens': 0 if is_followup else tokens(entry_payload),
                'retrievals': [], 'new_payload_tokens': 0, 'entry_reused': is_followup}
        for i, (kind, *args) in enumerate(plan, 1):
            if kind == 'view':
                payload, _ = view(*args)
            else:
                payload = subprocess.check_output([sys.executable, '-B', 'scripts/workshop.py', *args],
                                                  cwd=skill, text=True, timeout=10)
            (work / side / f'{key}-{i}.txt').write_text(payload, encoding='utf-8')
            item['retrievals'].append({'kind': kind, 'args': args, 'tokens': tokens(payload)})
            item['new_payload_tokens'] += tokens(payload)
        item['loaded_tokens'] = item['entry_tokens'] + item['new_payload_tokens']
        item['tool_calls'] = len(item['retrievals']) + int(not is_followup)
        stats['cases'][key] = item
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before', type=Path, required=True, help='Git archive/checkout of the baseline')
    parser.add_argument('--after', type=Path, help='candidate checkout; omit to measure only baseline')
    parser.add_argument('--hermes-python', type=Path, required=True)
    parser.add_argument('--hermes-source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True, help='new directory for raw payloads and summary')
    args = parser.parse_args()
    try:
        tiktoken = import_module('tiktoken')
    except ModuleNotFoundError:
        parser.error('install tiktoken==0.12.0 in the benchmark interpreter first')
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    tokenizer = tiktoken.get_encoding('o200k_base')
    # Do not resolve the virtualenv's Python symlink to its base interpreter.
    hermes_python = args.hermes_python.absolute()
    version = subprocess.check_output([hermes_python.with_name('hermes'), '--version'], text=True, timeout=20)
    result = {'tokenizer': tokenizer.name, 'tiktoken': tiktoken.__version__, 'hermes': version.splitlines()[0],
              'method': 'actual skill_view JSON; deterministic routing replay; shell stdout only; no provider/cache usage'}
    for side, path in (('before', args.before), ('after_', args.after)):
        if path is not None:
            result[side.rstrip('_')] = measure(path.resolve(), output, hermes_python,
                                               args.hermes_source.resolve(), side, tokenizer)
    (output / 'summary.json').write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    for side in ('before', 'after'):
        if side in result:
            row = result[side]
            print(f"{side}: entry {row['entry_content']} body / {row['entry_result']} full tokens; {row['listed_paths']} files")
            for key, item in row['cases'].items():
                print(f"  {key}: {item['new_payload_tokens']} follow-on / {item['loaded_tokens']} total; {item['tool_calls']} calls")


if __name__ == '__main__':
    main()
