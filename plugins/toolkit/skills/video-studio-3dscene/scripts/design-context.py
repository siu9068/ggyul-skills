"""Gather optional lexical context for the agent to synthesize a 3D scene design."""
# Adapted from viettranx/3dviz-pro-max (MIT, licenses/3dviz-pro-max-LICENSE.txt). The blueprint,
# host-probe and quality-brief options were removed: this skill vendors no blueprint records and
# renders through HyperFrames, so the host and delivery ceilings do not apply.
import argparse
import json

from catalog import load_catalog
from resolve import resolve
from search import search

# The knowledge kinds this skill vendors; each gets its top two candidates by default.
VENDORED_KINDS = ('style-profile', 'lighting-profile', 'composition-profile', 'motion-profile',
                  'material-profile')


def gather(query, manifest, records, sources, direction=None, kinds=VENDORED_KINDS, exclude_ids=()):
    if not query.strip():
        raise ValueError('A nonempty objective is required')
    if set(kinds) - set(VENDORED_KINDS):
        raise ValueError('Unknown or not vendored knowledge kind')
    groups = {'recipes': search(query, manifest, records, limit=3, direction=direction,
                               exclude_ids=exclude_ids, collection='recipes')}
    for kind in kinds:
        groups[kind] = search(query, manifest, records, limit=2, direction=direction,
                              exclude_ids=exclude_ids, collection='knowledge', kind=kind)
    ids = list(dict.fromkeys(result['id'] for group in groups.values()
                            for result in group['results']))
    context = resolve(ids, manifest, records, sources)
    next_step = ('Interpret the user constraints and negation yourself. Select useful '
                 'records, source every on-screen fact in claims.json, then synthesize one '
                 'scene with custom choices. Do not present this retrieval output as a '
                 'completed design or treat absent matches as a capability limit.')
    return {'objective': query, 'status': 'candidates' if ids else 'no-match',
            'candidate_groups': groups, 'context': context, 'next_step': next_step}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('query')
    parser.add_argument('--direction')
    parser.add_argument('--kind', action='append', choices=VENDORED_KINDS, default=[],
                        help='Limit knowledge groups; all vendored kinds by default')
    parser.add_argument('--exclude-id', action='append', default=[])
    args = parser.parse_args()
    try:
        manifest, records, sources = load_catalog(collection='all')
        print(json.dumps(gather(args.query, manifest, records, sources, args.direction,
                                args.kind or VENDORED_KINDS, args.exclude_id), indent=2))
    except (ValueError, OSError, KeyError) as error:
        parser.exit(2, f'{error}\n')


if __name__ == '__main__':
    main()
