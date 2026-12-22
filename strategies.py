"""Day 2. Episode memory, cycle checks and an optional A* safety check."""
from collections import Counter
from heapq import heappop, heappush
from arena import LIMIT, distance, legal
from local_llm import request_data


def memory_prompt(obs):
    body, choices = request_data(obs)
    visits = Counter(obs.history)
    lines = ['Memory: prefer G first, then unvisited cells. Avoid repeated routes.']
    for letter, action in choices.items():
        cell = obs.options[action]
        label = 'GOAL' if cell == obs.goal else 'NEW' if not visits[cell] else 'VISITED'
        lines.append(f'{letter}: {label}, visits={visits[cell]}')
    body['prompt'] = body['prompt'].replace('Pick one letter.', '\n'.join(lines)+'\nPick one letter.')
    return body,choices


def cycle(history, candidate):
    """Would this choice repeat a full suffix twice, e.g. ABAB or ABCDABCD?"""
    path = tuple(history)+(candidate,)
    for k in range(2,len(path)//2+1):
        if path[-k:]==path[-2*k:-k]:
            return k
    return 0


def astar(board,start,goal):
    """Return a shortest action tuple. A* never reads the referee's BFS result."""
    queue = [(distance(start,goal),0,start)]
    cost = {start:0}
    parent = {}
    while queue:
        _,g,pos = heappop(queue)
        if g != cost[pos]:
            continue
        if pos == goal:
            path = []
            while pos != start:
                pos,action = parent[pos]
                path.append(action)
            return tuple(reversed(path))
        for action,nxt in legal(board,pos):
            if g+1 < cost.get(nxt,float('inf')):
                cost[nxt] = g+1
                parent[nxt] = pos,action
                heappush(queue,(g+1+distance(nxt,goal),g+1,nxt))
    return None


def decide(obs,proposal,mode,limit=LIMIT):
    options = obs.options
    if proposal not in options:
        return proposal,dict(proposal=proposal,period=0,source='Invalid')
    cell = options[proposal]
    period = cycle(obs.history,cell)
    visits = Counter(obs.history)
    info = dict(proposal=proposal,period=period,source='Qwen3',visits=visits[cell])
    if mode in ('Baseline','Memory'):
        return proposal,info
    if mode not in ('Guard','Hybrid'):
        raise ValueError(mode)
    action = proposal
    if period:
        alternatives = [a for a,p in options.items() if not cycle(obs.history,p)]
        if alternatives:
            action = min(alternatives,key=lambda a:(visits[options[a]],distance(options[a],obs.goal)))
            info['source']='Guard'
    info['after_guard']=action
    if mode=='Hybrid':
        remaining = limit - (len(obs.history)-1)
        suffix = astar(obs.board,options[action],obs.goal)
        info['remaining']=remaining
        info['needed']=None if suffix is None else 1+len(suffix)
        # Rescue only when the tentative move would make on-time delivery impossible.
        if suffix is None or 1+len(suffix)>remaining:
            route = astar(obs.board,obs.position,obs.goal)
            if route and route[0]!=action:
                action = route[0]
                info['source']='A*'
    return action,info
