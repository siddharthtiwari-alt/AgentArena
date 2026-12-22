"""Replay without a model. Check dispatch, episode budgets and independent results."""
from dataclasses import replace
import json
import unittest
from day3 import MODES,ROOT,episode,request
from travel import TASKS,LIMIT,Desk,Rejected,call,parse,reference


class ToolTests(unittest.TestCase):
    def test_reject_invalid_envelopes(self):
        for raw in [None, '[]', 'a'*257, 'not json', '{"tool":"buy","args":{}}',
                    '{"tool":"finish","args":{"id":"A","id":"B"}}',
                    '{"tool":"calendar","args":{},"price":0}',
                    call('quote',id=1),call('calendar',extra='bad'),call('finish'),call('search',route=True)]:
            with self.subTest(raw=raw),self.assertRaises(Rejected):
                parse(raw)

    def test_preconditions_and_route(self):
        desk = Desk(TASKS[0])
        for raw in [call('quote',id='A'),call('finish',id='NONE'),call('search',route='other')]:
            with self.assertRaises(Rejected):
                desk.execute(raw)
        self.assertIsNone(desk.plan)
        self.assertIsNone(desk.listings)

    def test_quote_and_verify(self):
        t = TASKS[0]
        d = Desk(t)
        d.execute(call('calendar'))
        d.execute(call('search',route=t.route))
        with self.assertRaises(Rejected):
            d.execute(call('quote',id='Z'))
        self.assertEqual(d.execute(call('quote',id='C'))['reasons'],['too early'])
        with self.assertRaises(Rejected):
            d.execute(call('finish',id='C'))
        with self.assertRaises(Rejected):
            d.execute(call('finish',id='NONE'))
        q = d.execute(call('quote',id='B'))
        self.assertEqual((q['total'],q['left']),(2050,2950))
        self.assertEqual(d.execute(call('finish',id='B')),reference(t))
        with self.assertRaises(Rejected):
            d.execute(call('calendar'))

    def test_exact_budget_retry(self):
        t = TASKS[2]
        r = episode(t,'Rules')
        self.assertEqual(r['plan']['left'],0)
        self.assertEqual(len(r['events']),7)
        self.assertFalse(r['events'][1]['accepted'])
        self.assertTrue(r['events'][2]['accepted'])
        self.assertEqual(r['events'][1]['call'],r['events'][2]['call'])

    def test_no_solution_needs_all_quotes(self):
        t = TASKS[3]
        d = Desk(t)
        d.execute(call('calendar'))
        d.execute(call('search',route=t.route))
        for k in 'ABC':
            with self.assertRaises(Rejected):
                d.execute(call('finish',id='NONE'))
            d.execute(call('quote',id=k))
        self.assertEqual(d.execute(call('finish',id='NONE')),{'id':'NONE'})

    def test_cheapest_and_tie(self):
        t = TASKS[0]
        a,b,c = t.trains
        tied = replace(t,trains=(b,replace(a,fare=b.fare),c))
        self.assertEqual(reference(tied)['id'],'A')
        self.assertEqual(episode(tied,'Rules')['plan']['id'],'A')
        self.assertEqual([reference(t)['id'] for t in TASKS],['B','C','A','NONE'])

    def test_bounded_refusal_and_invalid_menu(self):
        r = episode(TASKS[0],'Guided',lambda *_:call('finish',id='A'))
        self.assertEqual(r['status'],'Step limit')
        self.assertEqual(len(r['events']),LIMIT)
        self.assertFalse(any(e['accepted'] for e in r['events']))

    def test_observation_boundary(self):
        t = TASKS[0]
        menu = Desk(t).menu(True)
        body,choices = request((t.brief(),[],menu))
        self.assertNotIn(t.before,body['prompt'])
        self.assertNotIn(str(t.trains[1].fare),body['prompt'])
        self.assertEqual(list(choices),menu)
        self.assertNotIn('finish',body['grammar'])

    def test_replay_recording(self):
        data = json.loads((ROOT/'day3-results.json').read_text())
        self.assertEqual(data['limit'],LIMIT)
        self.assertEqual(len(data['rows']),len(MODES)*len(TASKS))
        for (mode,t),saved in zip(((m,t) for m in MODES for t in TASKS),data['rows'],strict=True):
            actions = iter(e['call'] for e in saved['events'])
            result = episode(t,mode,lambda *_:next(actions))
            for row in (result,saved):
                for e in row['events']:
                    e.pop('ms')
            self.assertEqual(result,saved)
