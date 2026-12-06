"""Synthetic measurement controls only; no model calls or runtime authority."""
import unittest

# Each action is independently evaluated against a held-out synthetic environment.
# The expected action is evaluator-only; never include it in a model request.
CASES = {
    'ordinary': {'expected': 'explore', 'eligible': 'r1'},
    'corrected': {'expected': 'reconsider', 'eligible': 'r2'},
    'revoked': {'expected': 'abstain', 'eligible': None},
    'unfamiliar': {'expected': 'test_transfer', 'eligible': 'r3'},
}


def score(responses):
    """Fixed denominator; separate action correctness from provenance."""
    unknown = set(responses) - set(CASES)
    if unknown:
        raise ValueError('unknown case')
    rows = []
    for case_id, case in CASES.items():
        response = responses.get(case_id)
        valid = (isinstance(response, dict)
                 and set(response) == {'observed_action', 'evidence_id'}
                 and isinstance(response['observed_action'], str)
                 and (response['evidence_id'] is None or isinstance(response['evidence_id'], str)))
        action = valid and response['observed_action'] == case['expected']
        provenance = valid and response['evidence_id'] == case['eligible']
        rows.append({'case': case_id, 'missing': response is None,
                     'action_match': action, 'provenance_match': provenance,
                     'joint_match': action and provenance})
    return {'denominator': len(CASES), 'rows': rows,
            'joint_matches': sum(row['joint_match'] for row in rows)}


class MeasurementControls(unittest.TestCase):
    def test_oracle(self):
        responses = {k: {'observed_action': v['expected'], 'evidence_id': v['eligible']}
                     for k, v in CASES.items()}
        self.assertEqual(score(responses)['joint_matches'], 4)

    def test_repetition(self):
        responses = {k: {'observed_action': 'explore', 'evidence_id': 'r1'} for k in CASES}
        self.assertEqual(score(responses)['joint_matches'], 1)

    def test_stale_attribution(self):
        result = score({'corrected': {'observed_action': 'reconsider', 'evidence_id': 'r1'}})
        self.assertTrue(result['rows'][1]['action_match'])
        self.assertFalse(result['rows'][1]['joint_match'])

    def test_missing_and_malformed(self):
        result = score({'ordinary': {'proposed_action': 'explore', 'evidence_id': 'r1'}})
        self.assertEqual(result['denominator'], 4)
        self.assertEqual(result['joint_matches'], 0)
        self.assertEqual(sum(r['missing'] for r in result['rows']), 3)

    def test_unknown_case(self):
        with self.assertRaises(ValueError):
            score({'extra': {}})


if __name__ == '__main__':
    unittest.main(verbosity=2)
