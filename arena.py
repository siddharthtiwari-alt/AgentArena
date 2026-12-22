"""Day 1. Deterministic grid, interchangeable policies and an independent referee."""
from collections import deque
from dataclasses import dataclass
from time import perf_counter_ns

MAPS = {
    'Straight shot': ('.......','.......','S.....G','.......','.......'),
    'The detour': ('.......','...#...','S..#..G','...#...','...#...'),
    'Switchback': ('S.#....','..#.#..','..#.#.G','..#.#..','....#..'),
}
MOVES = {'RIGHT':(1,0),'UP':(0,-1),'DOWN':(0,1),'LEFT':(-1,0)}
LIMIT = 18


def locate(board, symbol):
    points = [(x,y) for y,row in enumerate(board) for x,c in enumerate(row) if c==symbol]
    if len(points)!=1:
        raise ValueError('Expected exactly one '+symbol)
    return points[0]


def legal(board, pos):
    x,y = pos
    for name,(dx,dy) in MOVES.items():
        a,b = x+dx,y+dy
        if 0<=b<len(board) and 0<=a<len(board[0]) and board[b][a]!='#':
            yield name,(a,b)


def distance(a,b):
    return abs(a[0]-b[0])+abs(a[1]-b[1])


@dataclass(frozen=True)
class Observation:
    board: tuple
    position: tuple
    goal: tuple
    history: tuple

    @property
    def options(self):
        return dict(legal(self.board,self.position))


def greedy(obs):
    # Only the distance after one step matters. MOVES resolves ties.
    return min(obs.options.items(),key=lambda item:distance(item[1],obs.goal))[0]


def plan(board,start,goal):
    # FIFO explores states in increasing path length. Remember one parent per cell.
    parents = {start:None}
    queue = deque([start])
    while queue:
        here = queue.popleft()
        if here==goal:
            path = []
            while here!=start:
                here,action = parents[here]
                path.append(action)
            return path[::-1]
        for action,there in legal(board,here):
            if there not in parents:
                parents[there] = (here,action)
                queue.append(there)
    return None


def bfs(obs):
    path = plan(obs.board,obs.position,obs.goal)
    return path[0] if path else None


def run(board, policy, limit=LIMIT):
    board = tuple(board)
    if not board or len(set(map(len,board)))!=1 or set(''.join(board))-set('SG.#'):
        raise ValueError('Invalid board')
    start,goal = locate(board,'S'),locate(board,'G')
    best = plan(board,start,goal)
    if best is None:
        raise ValueError('Goal is unreachable')
    history = [start]
    steps = []
    status = 'Step limit'
    for _ in range(limit):
        obs = Observation(board,history[-1],goal,tuple(history))
        before = perf_counter_ns()
        action = policy(obs)
        ms = (perf_counter_ns()-before)/1e6
        if not isinstance(action,str) or action not in obs.options:
            status = 'Invalid move'
            steps.append(dict(action=str(action),ms=round(ms,4),position=history[-1]))
            break
        history.append(obs.options[action])
        steps.append(dict(action=action,ms=round(ms,4),position=history[-1]))
        if history[-1]==goal:
            status = 'Delivered'
            break
    success = status=='Delivered'
    return dict(status=status,optimal=len(best),start=start,steps=steps,
                spl=round(len(best)/len(steps),4) if success else 0,
                decision_ms=round(sum(s['ms'] for s in steps),3))
