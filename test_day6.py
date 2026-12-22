import unittest
from day6 import train, update, experiment, replay


class LearningTests(unittest.TestCase):
    def test_terminal(self):
        row = {'RIGHT': 0}
        update(row, 'RIGHT', 20, {})
        self.assertEqual(row['RIGHT'], 10)

    def test_best_successor(self):
        row = {'DOWN': 0}
        update(row, 'DOWN', -1, {'LEFT': -2, 'UP': 10})
        self.assertEqual(row['DOWN'], 4.25)

    def test_repeatable(self):
        board = ('S.G', '...')
        self.assertEqual(list(train(board, 3)), list(train(board, 3)))

    def test_reject_bad_trace(self):
        with self.assertRaises(ValueError):
            replay(('SG',), dict(start=[0,0], steps=[dict(action='RIGHT', position=[0,0])], spl=1))

    def test_benchmark(self):
        data = experiment()
        self.assertEqual(data['scores']['Baseline']['delivered'], 1)
        self.assertEqual(data['scores']['Q @ 500']['total'], 120)
        for m in data['maps']:
            for trial in m['trials']:
                self.assertTrue(all(v == 0 for v in trial[0]['start_values'].values()))
                self.assertEqual(trial[-1]['spl'], 1)
                for point in trial:
                    self.assertLessEqual(len(point['path']), 19)
                    self.assertLessEqual(point['wins'], point['episode'])
