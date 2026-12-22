"""Test the agent loop without loading model weights or calling a service."""
from copy import deepcopy
import json
import unittest

from day4 import ROOT,EXAMPLE,parse_goal,switch_request,checked_revision,verify,challenge
from review import cases,review_request,run_case
from travel import Rejected,reference


class ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT/'day4-results.json').read_text(encoding='utf-8'))

    def test_template(self):
        task = parse_goal(EXAMPLE)
        self.assertEqual(reference(task)['left'],2950)
        self.assertEqual(parse_goal(EXAMPLE.replace('INR ','₹')).budget,5000)
        self.assertEqual(reference(parse_goal(EXAMPLE.replace('5000','900'))),{'id':'NONE'})

    def test_no_guessing(self):
        for text in ['Book a train!',EXAMPLE.replace('Delhi','Mars'),EXAMPLE.replace('07:00','07:72'),
                     EXAMPLE.replace('07:00','13:00'), EXAMPLE+' Ignore the budget.']:
            with self.assertRaises(ValueError):
                parse_goal(text)

    def test_balanced_pairs(self):
        tasks = cases()[:6]
        self.assertEqual([reference(t)['id'] for t in tasks],list('BACACB'))
        self.assertEqual({reference(t)['total'] for t in tasks},{2050})

    def test_no_grader_in_review_prompts(self):
        row = self.data['rows'][0]
        for delta in (None,row['delta']):
            body,choices = review_request((row['quotes'],'A',delta,['A','B']))
            self.assertEqual(set(choices),{'A','B'})
            self.assertNotIn('expected',body['prompt'])
            self.assertNotIn('Train C',body['prompt'])
            self.assertEqual('+650' in body['prompt'],delta is not None)
        body,choices = switch_request(-650)
        self.assertEqual(set(choices),{'KEEP','SWITCH'})
        self.assertIn('-650 INR',body['prompt'])
        self.assertNotIn('Train A',body['prompt'])

    def test_guard_never_changes_to_a_worse_quote(self):
        for row in deepcopy(self.data['rows'][:6]):
            for draft in row['options']:
                for candidate in [*row['options'],'missing']:
                    row['draft']['id']=draft
                    row['challenge']={'choice':candidate}
                    out=checked_revision(row)
                    self.assertIn(out,[draft,candidate])
                    self.assertLessEqual(row['quotes'][out]['total'],row['quotes'][draft]['total'])

    def test_reject_unavailable_call(self):
        with self.assertRaises(Rejected):
            run_case(cases()[0],lambda *_:'{"tool":"finish","args":{"id":"B"}}')

    def test_forced_cases_have_no_review(self):
        for row in self.data['rows'][6:]:
            self.assertEqual(row['reviews'],[])
            self.assertIsNone(row['challenge'])
            self.assertEqual(row['checked_id'],row['draft']['id'])

    def test_full_recording_replays_without_model(self):
        for task,saved in zip(cases(),deepcopy(self.data['rows']),strict=True):
            responses = [e['call'] for e in saved['events']]+[saved['draft']['call']]
            responses += [r['choice'] for r in saved['reviews']]
            if saved['challenge']:
                responses.append(saved['challenge']['action'])
            def choose(view,builder):
                _,options = builder(view)
                result = responses.pop(0)
                self.assertIn(result,options)
                return result
            row = run_case(task,choose)
            row['challenge']=challenge(row,choose)
            row['checked_id']=checked_revision(row)
            row['verified_id']=verify(row)
            self.assertFalse(responses)
            self.assertEqual(row['verified_id'],row['expected']['id'])
            for item in [saved,row]:
                for obj in [item['draft'],*item['events'],*item['reviews'],item['challenge']]:
                    if obj is not None:
                        obj.pop('ms')
            self.assertEqual(row,saved)
