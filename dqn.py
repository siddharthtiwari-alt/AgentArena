"""One shared network scores each legal (state, action) pair."""
from random import Random
import numpy as np
from arena import Observation, distance, legal, locate, plan, LIMIT

WIDTH = 12
GAMMA = .95


def layout(board):
    # Ignore start and goal, and group mirror images together.
    rows = tuple(r.replace('S', '.').replace('G', '.') for r in board)
    mirror = tuple(r[::-1] for r in rows)
    return min(rows, mirror, rows[::-1], mirror[::-1])


def generate(seed, count, used):
    rng = Random(seed)
    boards = []
    while len(boards) < count:
        cells = ['.'] * 35
        for i in rng.sample(range(35), rng.randint(5, 13)):
            cells[i] = '#'
        a, b = rng.sample([i for i, c in enumerate(cells) if c == '.'], 2)
        cells[a], cells[b] = 'S', 'G'
        board = tuple(''.join(cells[i:i+7]) for i in range(0, 35, 7))
        key = layout(board)
        if key in used:
            continue
        path = plan(board, locate(board, 'S'), locate(board, 'G'))
        if path and 5 <= len(path) <= LIMIT:
            used.add(key)
            boards.append(board)
    return boards


def features(obs):
    here, goal, history = obs.position, obs.goal, obs.history
    rows = []
    for dest in obs.options.values():
        d = distance(dest, goal)
        exits = [p for _, p in legal(obs.board, dest) if p != here]
        fresh = [p for p in exits if p not in history]
        rows.append([d/10, distance(here, goal)-d, d == 0,
                     abs(dest[0]-goal[0])/6, abs(dest[1]-goal[1])/4,
                     dest in history, history.count(dest)/LIMIT,
                     len(history)>1 and dest == history[-2],
                     len(exits)/3, len(fresh)/3,
                     any(distance(p, goal)<d for p in fresh),
                     len(history)/LIMIT])
    return np.asarray(rows, dtype=float)


def init(rng):
    return [rng.normal(0, (2/WIDTH)**.5, (WIDTH, 32)), np.zeros(32),
            rng.normal(0, .1, 32), np.zeros(1)]


def predict(net, x):
    w, b, v, c = net
    return np.maximum(0, x @ w + b) @ v + c


def gradients(net, x, y):
    w, b, v, c = net
    h = np.maximum(0, x @ w + b)
    error = h @ v + c - y
    # Huber loss limits the slope of large errors.
    delta = np.clip(error, -1, 1) / len(x)
    hidden = delta[:, None] * v * (h > 0)
    return [x.T @ hidden, hidden.sum(0), h.T @ delta, delta.sum(keepdims=True)]


def targets(net, rewards, successors, counts):
    scores = predict(net, successors)
    valid = np.arange(4) < counts[:, None]
    best = np.where(valid, scores, -np.inf).max(axis=1)
    return rewards + GAMMA * np.where(counts == 0, 0, best)


def train(boards, seed, episodes=2400):
    rng = Random(seed)
    net = init(np.random.default_rng(seed))
    target = [p.copy() for p in net]
    m, v = [[np.zeros_like(p) for p in net] for _ in range(2)]
    capacity = 8000
    states = np.zeros((capacity, WIDTH))
    successors = np.zeros((capacity, 4, WIDTH))
    counts = np.zeros(capacity, dtype=int)
    rewards = np.zeros(capacity)
    steps = updates = 0
    for episode in range(episodes):
        board = rng.choice(boards)
        goal = locate(board, 'G')
        history = [locate(board, 'S')]
        obs = Observation(board, history[0], goal, tuple(history))
        x = features(obs)
        epsilon = max(.05, 1 - episode/1800)
        for tick in range(LIMIT):
            a = rng.randrange(len(x)) if rng.random() < epsilon else predict(net, x).argmax()
            dest = list(obs.options.values())[a]
            history.append(dest)
            obs = Observation(board, dest, goal, tuple(history))
            done = dest == goal or tick == LIMIT-1
            following = features(obs) if not done else []
            i = steps % capacity
            states[i] = x[a]
            counts[i] = len(following)
            if not done:
                successors[i, :len(following)] = following
            rewards[i] = 20 if dest == goal else -1
            steps += 1
            if steps >= 256 and steps % 2 == 0:
                ids = rng.sample(range(min(steps, capacity)), 64)
                y = targets(target, rewards[ids], successors[ids], counts[ids])
                grads = gradients(net, states[ids], y)
                updates += 1
                # Adam with bias correction.
                for j, g in enumerate(grads):
                    m[j] = .9*m[j] + .1*g
                    v[j] = .999*v[j] + .001*g*g
                    net[j] -= .002 * (m[j]/(1-.9**updates)) / (
                        np.sqrt(v[j]/(1-.999**updates)) + 1e-8)
                if updates % 200 == 0:
                    target = [p.copy() for p in net]
            if done:
                break
            x = following
        if episode+1 in (200, 800, episodes):
            yield episode+1, [p.copy() for p in net]


def best_index(scores):
    # BLAS implementations can differ by a few ulps for identical features.
    # Resolve numerical ties in the arena's fixed legal move order.
    return int(np.argmax(scores >= scores.max() - 1e-12))


def policy(net):
    def act(obs):
        return list(obs.options)[best_index(predict(net, features(obs)))]
    return act
