"""Run only the selected expert for each request in a batch."""
from contextlib import ExitStack
import json
from collect8 import ROOT, TRAIN, NAMES, measure, network, observe
from local_llm import model
from dqn import policy
from arena import bfs
from day8 import fit, route


def dispatch(router, batch, cap):
    observations = [observe(board) for board in batch]
    choices, _, _ = route(router, observations, cap)
    experts = {2: bfs}
    with ExitStack() as stack:
        if 0 in choices:
            experts[0] = policy(network())
        if 1 in choices:
            experts[1] = stack.enter_context(model())
        return [dict(expert=NAMES[a], **measure(experts[a], obs))
                for a, obs in zip(choices, observations)]


if __name__ == '__main__':
    data = json.loads((ROOT/'day8-actions.json').read_text())
    results = dispatch(fit(data[:TRAIN]), [r['board'] for r in data[TRAIN:]], 10)
    for i, result in enumerate(results, 1):
        print(i, result)
    print('Matches with recorded decisions:', sum(
        r['action']==row['runs'][r['expert']]['action']
        for r,row in zip(results,data[TRAIN:])), '/', len(results))
