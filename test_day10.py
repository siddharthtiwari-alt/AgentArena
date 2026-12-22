"""Release checks that need only the local recordings and NumPy."""
import unittest
from day10 import ROOT, overview, read, render
from day9 import METHODS, experiment, grade, run


class ReleaseTests(unittest.TestCase):
    def test_index_current(self):
        self.assertEqual(render(),(ROOT/'index.html').read_text(encoding='utf8'))

    def test_links_and_metrics(self):
        studies = overview()
        self.assertEqual(len(studies),9)
        names = {f.name for f in ROOT.iterdir()}
        for i,study in enumerate(studies,1):
            for path in [study['source'],study['replay'],f'DAY{i}.md','REPORT.md']:
                self.assertIn(path,names)
            for v in study['scores'].values():
                self.assertTrue(0<=v<=1)

    def test_bandit_evidence(self):
        d = read('day9-results.json')
        for method in METHODS:
            events = run(d['rows'],0,method)
            self.assertEqual(events,d['examples'][method])
            for e in events:
                self.assertEqual(grade(d['rows'][e['i']],e['pick']),e['reward'])

    def test_transfer(self):
        from day7 import SEEDS, trace
        from dqn import policy
        import numpy as np
        with np.load(ROOT/'day7-weights.npz',allow_pickle=False) as weights:
            for seed in SEEDS:
                agent = policy([weights[f's{seed}_2400_{j}'] for j in range(4)])
                for row in read('day7-results.json')['Generated']['rows']:
                    recorded = row['runs'][f'S{seed} / 2400']
                    replay = trace(row['board'],agent)
                    self.assertEqual(recorded['path'],list(map(list,replay['path'])))
                    self.assertEqual(recorded['spl'],replay['spl'])
