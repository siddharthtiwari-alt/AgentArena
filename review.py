"""Day 4: keep a proposed finish reversible until the model has reviewed it."""
from dataclasses import replace
from itertools import combinations
from time import perf_counter
from day3 import request
from travel import Desk, LIMIT, TASKS, Rejected, call, parse, reference
import json


def cases():
    base = TASKS[0]
    a,b,c = base.trains
    def variant(name,rows):
        return replace(base,name=name,trains=tuple(replace(r,id=k) for k,r in zip('ABC',rows,strict=True)))
    # Same two admissible fares and the same early departure. Vary ID and fare independently.
    return (base,variant('AB reversed',(b,a,c)),
            variant('AC lower C',(a,c,b)),variant('AC lower A',(b,c,a)),
            variant('BC lower C',(c,a,b)),variant('BC lower B',(c,b,a)),*TASKS[1:])


def review_request(view):
    quotes,draft,delta,ids = view
    # Two matched reviews of the same draft. No grader feedback enters either prompt.
    evidence = '\n'.join(f'Train {k}: total INR {quotes[k]["total"]}' for k in ids)
    if delta is not None:
        evidence += '\nComparison tool (positive savings means a cheaper alternative):\n'
        evidence += '\n'.join(f'Switching from {draft} to {k} saves INR {v:+d}' for k,v in delta.items())
    prompt = ('<|im_start|>system\nReview a provisional trip. Choose the lowest total among the feasible trains. '
              'Keep the draft if it is cheapest. Otherwise switch. Break equal costs by earliest letter. '
              'Return only one train letter.<|im_end|>\n<|im_start|>user\n'
              f'Draft: {draft}\nAll listed trains are feasible.\n'+evidence+
              '\nCheapest train letter:<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n')
    return dict(prompt=prompt,temperature=0,seed=42,n_predict=3,
                grammar='root ::= '+' | '.join(json.dumps(k) for k in ids)),{k:k for k in ids}


def compare(quotes,draft,ids):
    """Signed differences only. The controller does not choose a winner."""
    return {k:quotes[draft]['total']-quotes[k]['total'] for k in ids if k!=draft}


def collect(task,choose):
    desk = Desk(task)
    events = []
    for _ in range(LIMIT):
        menu = desk.menu(True)
        start = perf_counter()
        raw = choose((task.brief(),events,menu),request)
        ms = round((perf_counter()-start)*1000,2)
        if raw not in menu:
            raise Rejected('Draft call outside legal menu')
        tool,args = parse(raw)
        if tool=='finish':
            return desk,events,dict(call=raw,menu=menu,ms=ms,id=args['id'])
        try:
            result = desk.execute(raw)
            ok = True
        except Rejected as exc:
            result = {'error':str(exc)}
            ok = False
        events.append(dict(call=raw,menu=menu,result=result,accepted=ok,ms=ms))
    raise Rejected('No draft within call limit')


def run_case(task,choose):
    desk,events,proposal = collect(task,choose)
    draft = proposal['id']
    ids = [parse(k)[1]['id'] for k in proposal['menu']]
    reviews = []
    delta = {}
    final = draft
    if len(ids)>1:
        def review(tag,information,options):
            start = perf_counter()
            answer = choose((desk.quotes,draft,information,options),review_request)
            if answer not in options:
                raise Rejected('Invalid review response')
            reviews.append(dict(tag=tag,options=options,choice=answer,
                                ms=round((perf_counter()-start)*1000,2)))
            return answer
        review('Totals only',None,ids)
        delta = compare(desk.quotes,draft,ids)
        final = review('With comparison',delta,ids)
        # Sensitivity checks never determine the submitted answer.
        review('Totals reversed',None,ids[::-1])
        review('Comparison reversed',delta,ids[::-1])
    plan = desk.execute(call('finish',id=final))
    expected = reference(task)  # Called only after the original-order comparison branch submits.
    return dict(task=task.brief(),events=events,draft=proposal,window=desk.window,
                quotes=desk.quotes,options=ids,delta=delta,reviews=reviews,
                plan=plan,expected=expected,correct=plan==expected)


def evaluate(choose):
    rows = []
    for task in cases():
        row = run_case(task,choose)
        rows.append(row)
        print(f"{task.name:16} draft {row['draft']['id']:4} reviews",
              [r['choice'] for r in row['reviews']], 'final',row['plan']['id'],
              'expected',row['expected']['id'],flush=True)
    return dict(rows=rows,limit=LIMIT)
