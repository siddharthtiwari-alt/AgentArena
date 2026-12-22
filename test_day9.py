import unittest
from day9 import Router, run, read, dataset, DOMAINS, grade


class BanditTests(unittest.TestCase):
    def test_update(self):
        r = Router(7)
        r.feedback('Math',1,0)
        r.feedback('Math',0,1)
        self.assertEqual(r.counts('Math'),[[2,1],[1,2]])
        self.assertEqual(r.counts('Tools'),[[1,1],[1,1]])
        with self.assertRaises(ValueError):
            r.feedback('Math',1,2)

    def test_global(self):
        r = Router(0,'Global TS')
        r.feedback('Math',0,1)
        self.assertEqual(r.counts('Tools')[0],[2,1])

    def test_hide_counterfactuals(self):
        rows = dataset()
        original = run(rows,0,'Context TS')
        for e in original:
            rows[e['i']]['runs'][1-e['arm']] = None
        self.assertEqual(original,run(rows,0,'Context TS'))

    def test_live_single_call(self):
        rows = dataset()
        calls = []
        def only(row,a):
            calls.append(a)
            return row['runs'][a]
        events = run(rows,3,'Context TS',only)
        self.assertEqual(len(calls),120)
        self.assertEqual(calls,[e['arm'] for e in events])

    def test_grading(self):
        rows = dataset()
        for d in DOMAINS:
            self.assertEqual(sum(row['domain']==d for row in rows),24)
        self.assertFalse(grade({'target':'1050'},'105'))
        self.assertTrue(grade({'target':['UP','LEFT']},'LEFT'))
        for r in rows:
            if r['domain'] in DOMAINS[:3]:
                self.assertTrue(grade(r,r['runs'][0][0]))
