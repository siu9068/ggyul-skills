# Cause sweep brief

During the fix, look for the same mistaken rule in other descriptions of that behaviour.
Search by the actual condition, value, affected actor and supporting source. Inspect matching units
only. Skip unrelated claims that happen to share a category. Repository: `{REPO}` (read only). Atlas: `{ATLAS}` (read only; load it with
python and look at the units in your scope).

List the units with `audit.units` from `{SCRIPTS}/audit.py`:

    python3 -c "import sys,json; sys.path.insert(0,'{SCRIPTS}'); import audit; us=audit.units(json.load(open('{ATLAS}'))); ..."

Each unit has a `uid` and a `payload`. Write the units you changed as `{"uid": whole payload}` to the
output file your task names, following `{DIR}/FIX.md` for shape, build rules and style. Read the code
for every change; never change a claim you have not checked against the code.

The recurring kinds, each with confirmed examples from this round (the claim, what the code does, where):

{CAUSES}

Check each match against the source. Preserve a true short description. Correct contradictions
and misleading omissions together. Report the changed uids and reasons.
