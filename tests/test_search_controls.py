import unittest
from vp8sbse.search import run_search


class SearchChecks(unittest.TestCase):
    def test_seeded_and_interactive_match_through_review(self):
        n = 37
        seed_suites = [[int(i in (1, 5, 10)) for i in range(n)]]
        preference = {'max_cost': 25, 'recall_weight': 2, 'coverage_weight': 1}
        for budget in (31, 120, 160):
            evaluations = {'seeded': [], 'interactive': []}
            def evaluator_for(method):
                def evaluate(bits):
                    evaluations[method].append(bits[:])
                    selected = sum(bits)
                    return {'recall': sum(bits[::3]) / 13, 'coverage': selected / n,
                            'cost': selected, 'severity': 0}
                return evaluate
            seeded = run_search('seeded', evaluator_for('seeded'), n, budget, 42,
                                population_size=40, seed_suites=seed_suites)
            interactive = run_search('interactive', evaluator_for('interactive'), n, budget, 42,
                                     population_size=40, seed_suites=seed_suites, preference=preference)
            checkpoint = max(1, budget // 2)
            self.assertEqual(evaluations['seeded'][:checkpoint], evaluations['interactive'][:checkpoint])
            self.assertEqual(next(x['front'] for x in seeded['history'] if x['evaluations'] == checkpoint),
                             interactive['review']['front'])
            self.assertEqual(interactive['review']['evaluations'], checkpoint)
            self.assertEqual(seeded['evaluations'], budget)
            self.assertEqual(interactive['evaluations'], budget)

    def test_sampled_greedy_builds_suites_within_budget(self):
        counts=[]
        def evaluate(bits):
            counts.append(sum(bits))
            return {'recall': sum(bits)/100, 'coverage': sum(bits)/100, 'cost': sum(bits)}
        result=run_search('sampled_greedy', evaluate, 100, 40, 2, population_size=10)
        self.assertEqual(result['evaluations'],40)
        self.assertGreater(max(counts),1)
        self.assertTrue(all(counts))

if __name__ == '__main__':
    unittest.main()
