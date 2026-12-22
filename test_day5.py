"""Check the protocol and replay every decision without starting Qwen3."""
from collections import Counter
import json
import unittest

from day5 import DATA,ALT
from team import STRATEGIES,tasks,play,evidence,amount_prompt,prompt,summary,vote,response_format
from travel import reference


class TeamTests(unittest.TestCase):
    def test_balance_and_pairs(self):
        cases=list(tasks())
        self.assertEqual(len(cases),24)
        self.assertEqual(Counter(reference(t)['id'] for t in cases),dict(A=8,B=8,C=8))
        for a,b in zip(cases[::2],cases[1::2]):
            self.assertNotEqual(reference(a)['id'],reference(b)['id'])
            self.assertEqual(sorted((t.depart,t.arrive,t.fare) for t in a.trains),
                             sorted((t.depart,t.arrive,t.fare) for t in b.trains))

    def test_majority_and_tie(self):
        self.assertEqual(vote('CAA'),'A')
        self.assertEqual(vote('ABC'),'A')
        self.assertEqual(vote('CBA'),'C')

    def test_information_boundaries(self):
        calls=[]
        def scripted(view,builder):
            facts,role,prior=view
            self.assertNotIn('target',facts)
            self.assertNotIn('name',facts)
            calls.append(role)
            return dict(Planner='A',Budget='B',Schedule='B',Critic='C',Judge='C').get(role,'A')
        row=play(next(tasks()),scripted)
        self.assertEqual(len(calls),9)
        trace=row['trace']
        for key in STRATEGIES['Vote']:
            self.assertEqual(trace[key]['heard'],{})
        self.assertEqual(trace['Critic']['heard'],dict(Planner='A',Budget='B',Schedule='B'))
        self.assertEqual(trace['Judge']['heard']['Critic'],'C')
        self.assertEqual(set(trace['Review 5']['heard']),set(STRATEGIES['Solo 5'][:-1]))
        self.assertEqual(row['results']['Vote']['pick'],'B')
        self.assertEqual(row['results']['Panel']['pick'],'C')

    def test_equal_call_budgets_and_formats(self):
        for left,right in [('Vote','Solo 3'),('Panel','Solo 5')]:
            self.assertEqual(list(map(response_format,STRATEGIES[left])),
                             list(map(response_format,STRATEGIES[right])))

    def test_choices_never_mask_a_train(self):
        for task in tasks():
            facts=evidence(task)
            for role in STRATEGIES['Panel']:
                view=(facts,role,{})
                self.assertEqual(set(prompt(view)[1]),set('ABC'))
                body,choices=amount_prompt(view)
                self.assertEqual(set(choices.values()),set('ABC'))
                for token in choices:
                    self.assertIn(json.dumps(token),body['grammar'])
                if role!='Planner':
                    self.assertNotIn('Answer A, B or C.',body['prompt'])

    def test_ambiguous_amounts_fail_closed(self):
        facts=evidence(next(tasks()))
        facts['quotes'][1]['total']=facts['quotes'][0]['total']
        with self.assertRaises(ValueError):
            amount_prompt((facts,'Judge',{}))

    def test_invalid_reply(self):
        with self.assertRaises(ValueError):
            play(next(tasks()),lambda *_:'D')

    def test_paired_scores(self):
        rows=[play(t,lambda v,_:'A' if v[1]=='Planner' else 'B') for t in list(tasks())[:2]]
        stats=summary(rows,'Panel')
        self.assertEqual((stats['fixed'],stats['spoiled'],stats['correct']),(1,1,1))

    def test_both_recordings(self):
        for path in (DATA,ALT):
            d=json.loads(path.read_text(encoding='utf-8'))
            self.assertEqual(d['strategies'],STRATEGIES)
            for i,(saved,task) in enumerate(zip(d['rows'],tasks(),strict=True)):
                def replay(view,builder):
                    facts,role,heard=view
                    self.assertEqual(heard,saved['trace'][role]['heard'])
                    pick=saved['trace'][role]['pick']
                    self.assertIn(pick,builder(view)[1].values())
                    return pick
                rebuilt=play(task,replay,solo_first=bool((i+i//2)%2),amounts=path==ALT)
                self.assertEqual(rebuilt['target'],saved['target'])
                self.assertEqual(rebuilt['facts'],saved['facts'])
                self.assertEqual(list(rebuilt['trace']),list(saved['trace']))
                for method,roles in STRATEGIES.items():
                    self.assertEqual(rebuilt['results'][method]['pick'],saved['results'][method]['pick'])
                    self.assertAlmostEqual(sum(saved['trace'][role]['ms'] for role in roles),
                                           saved['results'][method]['ms'],places=3)
