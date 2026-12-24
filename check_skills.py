import json
from pathlib import Path

with (Path(__file__).resolve().parent / "skills-lock.json").open(encoding="utf-8") as f:
    data = json.load(f)
skills = data['skills']
for name in ['hyperframes', 'ponytail', 'threejs-animation', 'threejs-fundamentals', 'last30days', 'superpowers-using-superpowers', 'superpowers-brainstorming', 'superpowers-systematic-debugging', 'superpowers-executing-plans', 'superpowers-dispatching-parallel-agents', 'superpowers-test-driven-development', 'superpowers-verification-before-completion', 'superpowers-writing-skills', 'superpowers-diagnosing-superpowers', 'superpowers-receiving-code-review', 'superpowers-requesting-code-review', 'superpowers-subagent-driven-development', 'superpowers-finishing-a-development-branch', 'superpowers-writing-plans', 'superpowers-using-git-worktrees']:
    if name in skills:
        s = skills[name]
        print(name + ': source=' + s.get('source', '?') + ', path=' + s.get('skillPath', '?'))
    else:
        print(name + ': NOT FOUND')
