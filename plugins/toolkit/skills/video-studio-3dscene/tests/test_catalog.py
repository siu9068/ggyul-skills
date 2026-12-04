"""Self-test for the vendored catalog scripts and the determinism edits. Run: python3 tests/test_catalog.py"""
import json
import re
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / 'scripts'))
from catalog import load_catalog  # noqa: E402
from resolve import resolve  # noqa: E402
from search import search  # noqa: E402

VENDORED = {'style-profile', 'lighting-profile', 'composition-profile', 'motion-profile', 'material-profile'}


def run(*args):
    out = subprocess.run([sys.executable, *args], cwd=SKILL, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


manifest, records, sources = load_catalog(collection='all')
recipes = [r for r in records if r['id'].startswith('recipe.')]
kinds = {r.get('knowledge_kind') for r in records if r['id'].startswith('knowledge.')}
assert len(recipes) == 224, len(recipes)
assert kinds == VENDORED, kinds

top = search('binary heap', manifest, records, collection='all')['results'][0]['id']
assert top == 'recipe.binary-heap-operations', top
# The lensing recipe answers its English and Korean names; the 'solar system' alias reaches Kepler orbits.
for q in ('black hole', 'gravitational lensing', '블랙홀'):
    hit = search(q, manifest, records, collection='recipes')['results'][0]['id']
    assert hit == 'recipe.black-hole-point-mass-lensing', (q, hit)
hit = search('solar system', manifest, records, collection='recipes')['results'][0]['id']
assert hit == 'recipe.kepler-equal-area-orbit', hit
# --related must name neighbours outside the vendored kinds instead of raising.
rel = resolve(['recipe.binary-heap-operations'], manifest, records, sources, related=True)
assert rel['records'][0]['id'] == 'recipe.binary-heap-operations'

# The CLI entry points work from any cwd.
assert run('scripts/search.py', 'refraction', '--limit', '3')['results']
ctx = run('scripts/design-context.py', 'binary heap operations explainer')
assert ctx['status'] == 'candidates' and 'style-profile' in ctx['candidate_groups']

# No code path in the templates may call Math.random (the one hit allowed is the error text).
calls = [f'{p.relative_to(SKILL)}:{i}' for p in (SKILL / 'templates').rglob('*.js')
         for i, line in enumerate(p.read_text().splitlines(), 1)
         if re.search(r'Math\.random\s*[(,)]|=\s*Math\.random', line)]
assert not calls, calls

print(f'OK catalog: {len(recipes)} recipes, kinds {sorted(kinds)}; binary heap -> {top}; '
      f'related_not_vendored={len(rel.get("related_not_vendored", []))}; no Math.random calls')
