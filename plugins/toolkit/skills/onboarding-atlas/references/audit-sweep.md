# Cause sweep brief

The audit round found the same kinds of mistake again and again. The units the auditors flagged are being
fixed; your job is to find the same kinds of mistake in every other unit of your scope, fix them, and
write the fixed units back. Repository: `{REPO}` (read only). Atlas: `{ATLAS}` (read only; load it with
python and look at the units in your scope).

List the units with `audit.units` from `{SCRIPTS}/audit.py`:

    python3 -c "import sys,json; sys.path.insert(0,'{SCRIPTS}'); import audit; us=audit.units(json.load(open('{ATLAS}'))); ..."

Each unit has a `uid` and a `payload`. Write the units you changed as `{"uid": whole payload}` to the
output file your task names, following `{DIR}/FIX.md` for shape, build rules and style. Read the code
for every change; never change a claim you have not checked against the code.

The recurring kinds, each with confirmed examples from this round (the claim, what the code does, where):

{CAUSES}

For each kind, first establish the rule in this repository from the code (which classes map to which
status, how guards read metadata, which layers are registered where, which stages run what), then hold
every unit in your scope against it. Report each change in your final message as one line: uid, kind,
what changed. Under 200 words.
