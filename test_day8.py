import unittest
import numpy as np
from day8 import context, fit, labels, route
from collect8 import NAMES, boards, observe, TRAIN, ROOT
from dqn import layout
import json


class TestRouting(unittest.TestCase):
    def test_layouts(self):
        self.assertEqual(len(set(map(layout,boards()))),120)

    def test_tied_paths(self):
        obs = observe(('S.', '.G'))
        runs = {k:dict(action=a) for k,a in zip(NAMES,['RIGHT','DOWN','RIGHT'])}
        self.assertEqual(labels(obs,runs), [1,1,1])

    def test_learned_choice(self):
        # Synthetic unit test only. Either non-planner can rank first.
        obs = observe(('SG', '..'))
        size = len(context(obs))
        for best in [0,1]:
            scores = np.array([.2,.2,1.])
            scores[best] = .8
            model = (np.zeros(size), np.ones(size), np.zeros((size,3)), scores, np.ones(3))
            picks,_,_ = route(model,[obs,obs],1)
            self.assertEqual(picks.tolist(), [2,best])

    def test_frozen(self):
        rows = json.loads((ROOT/'day8-actions.json').read_text())
        model = fit(rows[:TRAIN])
        obs = [observe(r['board']) for r in rows[TRAIN:]]
        for cap in (0,10,40):
            choices, estimates, gains = route(model,obs,cap)
            self.assertLessEqual(sum(choices==2),cap)
            self.assertTrue(np.all((estimates>=0)&(estimates<=1)))
            self.assertAlmostEqual(gains[choices==2].sum(),sum(sorted(gains,reverse=True)[:cap]))
        with self.assertRaises(ValueError):
            route(model,obs,-1)
