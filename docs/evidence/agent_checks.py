"""Let the installed Claude Code and Codex load this checkout and report what they see. No account is needed.

    python3 docs/evidence/agent_checks.py

Uses whichever of `claude` and `codex` is on PATH, with empty settings in a temporary folder; your own stay untouched.
It shows that the skill is found and its lookup runs, not how a model uses it.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading

REPO = Path(__file__).resolve().parents[2]


def check(condition, message):
    if not condition:
        raise SystemExit(f'FAILED: {message}')


def run(*command, env):
    done = subprocess.run([str(c) for c in command], env=env, capture_output=True, encoding='utf-8', errors='replace', timeout=180)
    check(done.returncode == 0, f'{" ".join(map(str, command[1:]))}\n{done.stdout[-800:]}{done.stderr[-800:]}')
    return done.stdout


def claude(program, home):
    env = {**os.environ, 'CLAUDE_CONFIG_DIR': str(home)}
    print('CLAUDE', run(program, '--version', env=env).strip())
    run(program, 'plugin', 'validate', REPO, '--strict', env=env)
    run(program, 'plugin', 'marketplace', 'add', REPO, env=env)
    run(program, 'plugin', 'install', 'blender-workshop@noa3', env=env)
    details = run(program, 'plugin', 'details', 'blender-workshop@noa3', env=env)
    line = next((' '.join(x.split()) for x in details.splitlines() if 'Skills (' in x), '')
    print('CLAUDE loads:', line)
    check(line == 'Skills (1) blender-workshop', 'Claude Code does not list the skill')


def codex_skills(program, env, project):
    """`codex plugin list` says "installed" even if nothing is loaded, so ask for the skills themselves."""
    server = subprocess.Popen([program, 'app-server'], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, encoding='utf-8')
    guard = threading.Timer(60, server.kill)
    guard.start()
    try:
        def send(**message):
            server.stdin.write(json.dumps(message) + '\n')
            server.stdin.flush()

        def answer(number):
            for line in server.stdout:
                message = json.loads(line)
                if message.get('id') == number:
                    check('result' in message, f'Codex answered {message}')
                    return message['result']
            raise SystemExit('FAILED: Codex ended without an answer')

        send(id=1, method='initialize', params={'clientInfo': {'name': 'agent_checks', 'version': '1'}})
        answer(1)
        send(method='initialized')
        send(id=2, method='skills/list', params={'cwds': [str(project)], 'forceReload': True})
        found = answer(2)['data']
    finally:
        guard.cancel()
        server.kill()
        server.wait()
    check(not any(entry['errors'] for entry in found), f'Codex reports {[entry["errors"] for entry in found]}')
    return [skill for entry in found for skill in entry['skills'] if 'blender' in skill['name']]


def codex(program, home, project):
    env = {**os.environ, 'CODEX_HOME': str(home), 'HOME': str(project), 'USERPROFILE': str(project)}
    print('CODEX', run(program, '--version', env=env).strip().splitlines()[-1])
    run(program, 'plugin', 'marketplace', 'add', REPO, env=env)
    run(program, 'plugin', 'add', 'blender-workshop@noa3', env=env)
    skills = codex_skills(program, env, project)
    print('CODEX loads:', [skill['name'] for skill in skills])
    check(len(skills) == 1 and skills[0]['enabled'], 'Codex does not load the skill')
    script = Path(skills[0]['path']).parent / 'scripts/workshop.py'
    answer = run(sys.executable, '-B', script, 'find', '--', 'measure girth', env=env)
    check(answer.startswith('Section: tape-girth'), 'The installed lookup does not answer')
    if sys.platform.startswith('linux') and '--sandbox' in sys.argv:
        for command in (['find', '--', 'measure girth'], ['caps']):
            print('CODEX sandbox:', run(program, 'sandbox', '--', 'python3', '-B', script, *command, env=env).splitlines()[0])


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
    places = {name: Path(folder, name) for name in ('claude', 'codex', 'project')}
    for place in places.values():
        place.mkdir()
    programs = {name: shutil.which(name) for name in ('claude', 'codex')}
    check(any(programs.values()), 'Neither claude nor codex is on PATH')
    if programs['claude']:
        claude(programs['claude'], places['claude'])
    if programs['codex']:
        codex(programs['codex'], places['codex'], places['project'])
print('AGENT_CHECKS_OK', ', '.join(name for name, path in programs.items() if path))
