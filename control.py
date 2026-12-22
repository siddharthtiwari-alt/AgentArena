"""No-model counterfactual. How much can the scaffolding accomplish?"""
from arena import distance,run
from day2 import BOARDS
from strategies import decide,astar


def away(obs):
    return max(obs.options,key=lambda a:distance(obs.options[a],obs.goal))


def evaluate():
    for title,board in BOARDS.items():
        def assisted(obs):
            return decide(obs,away(obs),'Hybrid')[0]
        def direct(obs):
            return astar(obs.board,obs.position,obs.goal)[0]
        print(title)
        for label,policy in [('Away',away),('Away + guard + planner',assisted),('Direct A*',direct)]:
            r = run(board,policy)
            print(f"  {label:24} {r['status']:11} {len(r['steps']):2} moves  SPL {r['spl']:.2f}")


if __name__=='__main__':
    evaluate()
