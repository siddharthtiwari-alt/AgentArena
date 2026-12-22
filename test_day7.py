import unittest
import numpy as np
from arena import MAPS, run
from dqn import WIDTH, layout, init, predict, targets, gradients, train, policy
from day7 import split


class TestDQN(unittest.TestCase):
    def test_disjoint(self):
        training, test = split(MAPS)
        self.assertEqual(len({layout(b) for b in training+test+list(MAPS.values())}), 503)

    def test_mask_and_terminal(self):
        w = [np.zeros((WIDTH,32)), np.zeros(32), np.zeros(32), np.array([-4.])]
        w[0][0,0] = w[2][0] = 1
        x = np.zeros((2,4,WIDTH))
        x[:,1:,0] = 99
        np.testing.assert_allclose(targets(w, np.array([20,-1]), x, np.array([0,1])), [20,-4.8])

    def test_backprop(self):
        rng = np.random.default_rng(44)
        net = init(rng)
        x = rng.normal(size=(8,WIDTH))
        y = rng.normal(size=8)
        def loss():
            e = abs(predict(net,x)-y)
            return np.where(e<1, .5*e**2, e-.5).mean()
        for p,g in zip(net,gradients(net,x,y)):
            for index in np.ndindex(p.shape):
                old = p[index]
                p[index] = old + 1e-6
                plus = loss()
                p[index] = old - 1e-6
                minus = loss()
                p[index] = old
                self.assertAlmostEqual(g[index],(plus-minus)/2e-6,places=6)

    def test_eval_frozen(self):
        boards = list(MAPS.values())
        net = next(train(boards, 11, 40))[1]
        before = [p.copy() for p in net]
        for board in boards:
            self.assertNotEqual(run(board,policy(net))['status'], 'Invalid move')
        for x,y in zip(net,before):
            np.testing.assert_array_equal(x,y)
