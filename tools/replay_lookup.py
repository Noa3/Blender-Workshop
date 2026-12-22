"""Replay the offline lookup against scored questions and, on request, against the phrases of an older release.

python3 tools/replay_lookup.py                  score docs/evidence/lookup-questions.json
python3 tools/replay_lookup.py --base v3.0      also: does every phrase listed in that Git revision open the same topic?

Exit 1 means that an old phrase now opens another topic.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile

REPO = Path(__file__).resolve().parents[1]
SKILL = 'skills/blender-workshop'


def answer(tree, question):
    """The opened topic and the suggested ones, as a reader of the reply sees them."""
    run = subprocess.run([sys.executable, '-B', 'scripts/workshop.py', 'find', '--', question], cwd=tree,
                         capture_output=True, text=True, timeout=60)
    opened = re.match(r'Section: ([\w-]+)', run.stdout)
    return opened and opened[1], re.findall(r'(?m)^- ([\w-]+): ', run.stdout)


def answers(tree, questions):
    with ThreadPoolExecutor(8) as pool:
        return list(pool.map(lambda question: answer(tree, question), questions))


def scores(tree):
    groups = json.loads((REPO / 'docs/evidence/lookup-questions.json').read_text(encoding='utf-8'))
    for name, rows in groups.items():
        if name == 'about':
            continue
        found = answers(tree, [row['q'] for row in rows])
        wrong = [(row['q'], opened) for row, (opened, _) in zip(rows, found) if opened and opened not in row['accept']]
        if any(row['accept'] for row in rows) and name != 'general':
            ranked = [[opened] if opened else near for opened, near in found]
            first = sum(topics[:1] != [] and topics[0] in row['accept'] for row, topics in zip(rows, ranked))
            listed = sum(any(topic in row['accept'] for topic in topics) for row, topics in zip(rows, ranked))
            print(f'{name}: accepted topic first {first}, among the first three {listed}, of {len(rows)}')
        else:
            print(f"{name}: opens a section {sum(bool(opened) for opened, _ in found)}, suggests {sum(bool(near) for _, near in found)}, of {len(rows)}")
        for question, opened in wrong:
            print(f'  misleading: {question} -> {opened}')


def changed_phrases(tree, base):
    with tempfile.TemporaryDirectory() as folder:
        archive = subprocess.run(['git', '-C', str(REPO), 'archive', base, SKILL], capture_output=True, check=True).stdout
        with tarfile.open(fileobj=io.BytesIO(archive)) as old:
            old.extractall(folder, filter='data')
        before = Path(folder) / SKILL
        catalog = json.loads((before / 'references/quick/catalog.json').read_text(encoding='utf-8'))
        phrases = sorted({phrase for entry in catalog.values() for field in ('terms', 'symptoms') for phrase in entry.get(field, ())})
        moved = [(phrase, a[0], b) for phrase, a, b in zip(phrases, answers(before, phrases), answers(tree, phrases)) if a[0] != b[0]]
    print(f'{base}: {len(phrases) - len(moved)} of {len(phrases)} listed phrases open the same topic')
    for phrase, old, (opened, near) in moved:
        print(f"  {phrase}: {old} -> {opened or 'suggestions: ' + ', '.join(near)}")
    return moved


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--skill', type=Path, default=REPO / SKILL, help='skill folder to measure (default: this checkout)')
    parser.add_argument('--base', help='Git revision whose listed phrases must keep their topic')
    args = parser.parse_args()
    scores(args.skill.resolve())
    raise SystemExit(int(bool(args.base and changed_phrases(args.skill.resolve(), args.base))))
