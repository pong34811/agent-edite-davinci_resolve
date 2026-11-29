"""Link .agents/skills -> skills/ so agents that only scan .agents/skills
(Codex, opencode, Antigravity, `npx skills`) still find the project skills.

Skills live in `skills/` (obra/superpowers layout). The link is local only
(`/.agents/skills` is git-ignored), so run this once per clone/PC:

    py -3.13 scripts/link_agent_skills.py          # create if missing
    py -3.13 scripts/link_agent_skills.py --check  # exit 1 if missing/wrong
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'skills'
LINK = ROOT / '.agents' / 'skills'


def link_ok():
    return LINK.exists() and LINK.resolve() == TARGET.resolve()


def main(argv):
    if link_ok():
        print(f'ok: {LINK} -> {TARGET}')
        return 0
    if '--check' in argv:
        print(f'missing: {LINK} (run scripts/link_agent_skills.py)')
        return 1
    if LINK.exists() or LINK.is_symlink():
        print(f'refusing: {LINK} exists and does not point to {TARGET}; move it away first')
        return 1
    LINK.parent.mkdir(exist_ok=True)
    if os.name == 'nt':
        subprocess.run(['cmd', '/c', 'mklink', '/J', str(LINK), str(TARGET)], check=True)
    else:
        LINK.symlink_to(Path('..') / 'skills', target_is_directory=True)
    print(f'created: {LINK} -> {TARGET}' if link_ok() else 'failed')
    return 0 if link_ok() else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
