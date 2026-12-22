import json
from itertools import product
import unittest

from arena import Observation,legal,plan
from day2 import BOARDS,MODES,ROOT,episode
from strategies import astar,cycle,decide,memory_prompt
from local_llm import request_data


class Strategies(unittest.TestCase):
    def test_visit_counts_never_leak_between_episodes(self):
        a,b = (0,0),(1,0)
        for path,count in [((a,b,a,b,a),2),((a,),0)]:
            obs = Observation(('S.G',),a,(2,0),path)
            data,choices = memory_prompt(obs)
            self.assertIn('visits='+str(count),data['prompt'])
            self.assertEqual(choices,{'R':'RIGHT'})
            self.assertEqual(data['grammar'],request_data(obs)[0]['grammar'])

    def test_distinguish_revisits_and_cycles(self):
        self.assertEqual(cycle('AB','A'),0)
        self.assertEqual(cycle('ABA','B'),2)
        self.assertEqual(cycle('ABCDABC','D'),4)
        self.assertEqual(cycle('ABCD','A'),0)

    def test_guard_corrects_preferred_repeat(self):
        obs = Observation(('S.G','...'),(0,0),(2,0),((0,0),(1,0),(0,0)))
        self.assertEqual(decide(obs,'RIGHT','Memory')[0],'RIGHT')
        move,event = decide(obs,'RIGHT','Guard')
        self.assertEqual((move,event['source']),('DOWN','Guard'))

    def test_forced_backtrack_remains_legal(self):
        obs = Observation(('S.G',),(0,0),(2,0),((0,0),(1,0),(0,0)))
        self.assertEqual(decide(obs,'RIGHT','Guard')[0],'RIGHT')

    def test_astar_boundary(self):
        obs = Observation(('S.G','...'),(0,0),(2,0),((0,0),))
        self.assertEqual(decide(obs,'DOWN','Hybrid',4)[0],'DOWN')
        move,info = decide(obs,'DOWN','Hybrid',3)
        self.assertEqual((move,info['needed'],info['source']),('RIGHT',4,'A*'))
        self.assertEqual(decide(obs,'JUMP','Hybrid')[0],'JUMP')

    def test_exhaustive_small_boards(self):
        # 128 assignments of walls on a 3x3 grid with fixed start and goal.
        for cells in product('.#',repeat=7):
            raw = 'S'+''.join(cells)+'G'
            board = tuple(raw[i:i+3] for i in range(0,9,3))
            route = astar(board,(0,0),(2,2))
            expected = plan(board,(0,0),(2,2))
            if expected is None:
                self.assertIsNone(route)
                continue
            self.assertEqual(len(route),len(expected))
            p = (0,0)
            for action in route:
                p = dict(legal(board,p))[action]
            self.assertEqual(p,(2,2))

    def test_hybrid_handles_bad_advice(self):
        for board in BOARDS.values():
            self.assertEqual(episode(board,lambda obs,_:next(iter(obs.options)),'Hybrid')['status'],'Delivered')

    def test_recorded_day2(self):
        data = json.loads((ROOT/'day2-results.json').read_text())
        self.assertEqual(data['limit'],18)
        self.assertEqual(list(data['players']),list(MODES))
        self.assertEqual(data['maps'],{k:list(v) for k,v in BOARDS.items()})
        for mode,rows in data['players'].items():
            for board,row in zip(BOARDS.values(),rows,strict=True):
                proposals = iter(step['proposal'] for step in row['steps'])
                checked = episode(board,lambda *_:next(proposals),mode)
                for key in ['status','spl','optimal']:
                    self.assertEqual(checked[key],row[key])
                for original,reproduced in zip(row['steps'],checked['steps'],strict=True):
                    self.assertEqual({k:v for k,v in original.items() if k!='ms'},
                                     {k:v for k,v in json.loads(json.dumps(reproduced)).items() if k!='ms'})
