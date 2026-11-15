"""Validate proposed C2 data; this does not execute an environment or policies."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
game = json.loads((ROOT / 'examples/c2/reference-game.proposed.json').read_text(encoding='utf-8'))
fixture = json.loads((ROOT / 'examples/c2/single-play-fixture.json').read_text(encoding='utf-8'))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def allocation(value, total):
    return isinstance(value, list) and len(value) == 3 and all(type(x) is int and x >= 0 for x in value) and sum(value) == total


offense_total = sum(game['personnel']['offense'])
defense_total = sum(game['personnel']['defense'])
require((offense_total, defense_total) == (5, 6), 'Unexpected roster totals')
kernel = game['kernel']
yards = kernel['yard_values']
total_weight = kernel['weight_total']
base = kernel['base_weights_by_target_then_actual_defense']
targets = ('deep', 'short', 'lateral')
require(set(base) == set(targets), 'Incomplete target coverage')
means = {}
positive = {}
for target, coverage_rows in base.items():
    require(set(coverage_rows) == set(targets), 'Incomplete defense coverage')
    means[target], positive[target] = {}, {}
    for defense, weights in coverage_rows.items():
        require(len(weights) == len(yards), 'Incorrect row length')
        require(all(type(w) is int and w >= 0 for w in weights) and sum(weights) == total_weight, 'Invalid base probability weights')
        means[target][defense] = sum(y * w for y, w in zip(yards, weights)) / total_weight
        positive[target][defense] = sum(w for y, w in zip(yards, weights) if y > 0) / total_weight

legal_matchups = 0
appearance_actuals = {}
for card in game['defensive_cards']:
    require(allocation(card['appearance'], defense_total), 'Illegal defensive appearance')
    require(allocation(card['actual'], defense_total), 'Illegal defensive execution')
    appearance_actuals.setdefault(tuple(card['appearance']), set()).add(tuple(card['actual']))
for possibilities in appearance_actuals.values():
    require(len(possibilities) == 3, 'An appearance lacks the three declared actual variants')

cost = kernel['defensive_disguise_cost']
for card in game['offensive_cards']:
    require(allocation(card['appearance'], offense_total), 'Illegal offensive appearance')
    require(len(card['variants']) == 2, 'Reference card must constrain QB to two variants')
    for variant in card['variants']:
        require(allocation(variant['allocation'], offense_total), 'Illegal offensive execution')
        for defense in game['defensive_cards']:
            weights = list(base[variant['target']][defense['actual_family']])
            if defense['appearance_family'] != defense['actual_family']:
                weights[yards.index(cost['from_yards'])] -= cost['transfer_weight']
                weights[yards.index(cost['to_yards'])] += cost['transfer_weight']
            require(min(weights) >= 0 and sum(weights) == total_weight, 'Invalid realized kernel')
            legal_matchups += 1
require(legal_matchups == 54, 'Unexpected legal matchup count')

dominance = []
for candidate in targets:
    for alternative in targets:
        if candidate != alternative:
            differences = [means[candidate][d] - means[alternative][d] for d in targets]
            if min(differences) >= 0 and max(differences) > 0:
                dominance.append([candidate, alternative])
require(not dominance, 'A pure target dominates another across all base actual defenses')

order = fixture['agent_order']
signs = [1, 1, 1, -1, -1]
require(order == ['O_HC', 'OC', 'QB', 'D_HC', 'DC'], 'Unexpected result ordering')
reference = fixture['yardage_by_variant']['deep']
masked = fixture['yardage_by_variant']['short']
for branch, outcome in [('reference', reference), ('masked', masked)]:
    require(fixture['expected'][branch]['yards'] == outcome, 'Fixture yard mismatch')
    require(fixture['expected'][branch]['returns'] == [sign * outcome for sign in signs], 'Fixture absolute return mismatch')
require(fixture['expected']['masking_minus_reference'] == [sign * (masked - reference) for sign in signs], 'Fixture difference mismatch')
require(fixture['expected']['identity_delta'] == fixture['expected']['cue_ignoring_delta'] == [0] * 5, 'Control expectation mismatch')

result = {
    'validation': 'passed',
    'environment_or_policy_execution': False,
    'legal_matchups': legal_matchups,
    'base_expected_yards': means,
    'base_positive_play_probability': positive,
    'pure_expected_yard_dominance_pairs': dominance,
    'disguise_expected_yard_cost_to_defense': cost['transfer_weight'] * (cost['to_yards'] - cost['from_yards']) / total_weight,
    'fixture_delta': fixture['expected']['masking_minus_reference'],
    'positive_play_rescore_delta': [sign * (int(masked > 0) - int(reference > 0)) for sign in signs],
    'limits': 'Structural and arithmetic validation only; no empirical balance, optimal-policy, or API-compliance claim.',
}
print(json.dumps(result, indent=2))
