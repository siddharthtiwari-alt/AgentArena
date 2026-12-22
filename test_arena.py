import unittest
import json
from arena import MAPS, Observation, bfs, greedy, legal, run
from local_llm import request_data


class ArenaTests(unittest.TestCase):
    def test_known_distances(self):
        for board,length in zip(MAPS.values(),[6,10,16],strict=True):
            result = run(board,bfs)
            self.assertEqual(len(result['steps']),length)
            self.assertEqual(result['spl'],1)

    def test_wall_and_edges(self):
        self.assertEqual(dict(legal(('S#','..','G.'),(0,0))),{'DOWN':(0,1)})

    def test_no_teleport(self):
        r = run(('S.G',),lambda _: 'JUMP')
        self.assertEqual(r['status'],'Invalid move')
        self.assertEqual(r['steps'][0]['position'],r['start'])
        self.assertEqual(r['spl'],0)

    def test_success_at_limit(self):
        self.assertEqual(run(('S.G',),bfs,2)['spl'],1)
        self.assertEqual(run(('S.G',),bfs,1)['spl'],0)

    def test_detour_loops(self):
        r = run(MAPS['The detour'],greedy)
        self.assertEqual(r['status'],'Step limit')
        self.assertEqual(len(r['steps']),18)
        self.assertEqual(r['spl'],0)

    def test_long_successful_path(self):
        actions = iter(['RIGHT','LEFT','RIGHT','RIGHT'])
        self.assertEqual(run(('S.G',),lambda _:next(actions))['spl'],.5)

    def test_bad_map(self):
        for board in [('S#G',),('S.G','..'),('SSG',),('SG!',),('S.',)]:
            with self.assertRaises(ValueError):
                run(board,bfs)

    def test_grammar_contains_only_allowed_directions(self):
        body,choices = request_data(Observation(('S.G',),(0,0),(2,0),((0,0),)))
        self.assertEqual(choices,{'R':'RIGHT'})
        self.assertEqual(body['grammar'],'root ::= "R"')
        self.assertNotIn('optimal',body['prompt'])

    def test_recorded_trace(self):
        from day1 import ROOT
        data = json.loads((ROOT/'results.json').read_text(encoding='utf-8'))
        for rows in data['players'].values():
            for board,saved in zip(data['maps'].values(),rows,strict=True):
                commands = iter(step['action'] for step in saved['steps'])
                r = run(board,lambda _:next(commands),data['limit'])
                self.assertEqual((r['status'],r['spl']),(saved['status'],saved['spl']))
                self.assertEqual([list(s['position']) for s in r['steps']],
                                 [s['position'] for s in saved['steps']])
