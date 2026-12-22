"""A human policy with the same budget, tools and checker as Schema only."""
from day3 import TASKS,episode
from travel import parse


def ask_number(size):
    while True:
        text = input('Your choice (q to quit): ').strip()
        if text.lower()=='q':
            raise SystemExit
        if text in {str(n) for n in range(1,size+1)}:
            return int(text)-1
        print('Pick a number from 1 to',size)


def human(view,_):
    _,history,menu = view
    if history:
        print('Observation:',history[-1]['result'])
    print('\nMove',len(history)+1)
    for i,raw in enumerate(menu,1):
        name,args = parse(raw)
        print(i,name,*args.values())
    chosen = menu[ask_number(len(menu))]
    print('Request:',chosen)
    return chosen


if __name__=='__main__':
    print('Fictional trip lab. Find the cheapest feasible option in nine calls.')
    for i,t in enumerate(TASKS,1):
        print(i,t.name)
    try:
        task = TASKS[ask_number(len(TASKS))]
        print(task.brief())
        print('Read calendar and search. Quote each train, then finish with its ID or NONE.')
        result = episode(task,'Schema only',human)
        print(result['status'],'| Your plan:',result['plan'])
        print('Independent check:',result['expected'])
    except (EOFError,KeyboardInterrupt):
        print('Leaving trip lab.')
