"""Day 5. Role prompts, explicit ID messages and a matched-call control."""
import json
from collections import Counter
from time import perf_counter_ns
from travel import Desk, Task, Train, call, reference

ROLES = {
    'Planner':'You are a trip planner. Pick the cheapest eligible trip.',
    'Budget':'You are the budget specialist. Among valid options maximize remaining funds.',
    'Schedule':'You are the schedule specialist. Exclude time conflicts, then minimize eligible cost.',
    'Critic':'Audit all three nominations. Challenge any invalid or unnecessarily expensive nomination. Return your own best train.',
    'Judge':'Decide after hearing the nominations and the critic. You may overrule everyone. Return the cheapest eligible train.',
}
STRATEGIES = {
    'Planner': ['Planner'],
    'Budget': ['Budget'],
    'Schedule': ['Schedule'],
    'Vote': ['Planner','Budget','Schedule'],
    'Solo 3': ['Planner','Review 2','Review 3'],
    'Panel': ['Planner','Budget','Schedule','Critic','Judge'],
    'Solo 5': ['Planner','Review 2','Review 3','Review 4','Review 5'],
}
IDS = 'ABC'


def tasks():
    # Three pairs per family. A pair swaps the two best feasible services.
    families = [
        ('Early','Delhi-Agra',5000,600,[(1450,2100,900),(1720,1800,820),(1195,2850,695)]),
        ('Late','Pune-Mumbai',3200,300,[(975,1470,610),(1660,1920,1100),(1250,1255,999)]),
        ('Close fares','Jaipur-Ajmer',3000,250,[(955,960,1215),(1050,1051,1520),(1590,1600,1650)]),
        ('All eligible','Lucknow-Kanpur',4000,200,[(850,1290,1700),(1350,2070,2200),(1199,1801,2300)])]
    for group,(family,route,budget,extra,prices) in enumerate(families):
        for i,(low,high,third) in enumerate(prices):
            a,b,c = IDS[i:]+IDS[:i]
            for reverse in (False,True):
                winner,other = (b,a) if reverse else (a,b)
                times = {'Early':('06:00','09:00'),'Late':('10:00','12:30')}.get(family,('08:45','11:45'))
                # Vary which departure wins. Prices and availability are fixed before inference.
                slots = [('08:00','11:00'),('07:30','10:00')]
                if (i + group) % 2:
                    slots.reverse()
                rows = [Train(winner,*slots[0],low),Train(other,*slots[1],high),Train(c,*times,third)]
                yield Task(f'{family} {i+1}{"b" if reverse else "a"}',route,budget,extra,
                           '07:00','12:00',tuple(sorted(rows,key=lambda r:r.id)))


def evidence(task):
    desk = Desk(task)
    window = desk.execute(call('calendar'))
    trains = desk.execute(call('search',route=task.route))
    quotes = [desk.execute(call('quote',id=t['id'])) for t in trains]
    return dict(route=task.route,budget=task.budget,extra=task.extra,window=window,
                trains=trains,quotes=quotes)


def prompt(view):
    facts,role,messages = view
    lines = [f"Trip {facts['route']}, INR {facts['budget']} available. Total already includes extras.",
             'ID | eligibility | total INR | remaining INR | departure-arrival']
    for t,q in zip(facts['trains'],facts['quotes'],strict=True):
        lines.append(f"{t['id']} | {'VALID' if q['ok'] else 'INVALID'} | {q['total']} | {q['left']} | {t['depart']}-{t['arrive']}")
    lines.append(ROLES.get(role,ROLES['Planner']))
    if role.startswith('Review'):
        lines.append('Review your earlier choices independently against the evidence. Keep or revise.')
    if messages:
        lines.append('Earlier choices: '+', '.join(f'{k}={v}' for k,v in messages.items()))
    lines.append('Which VALID train has the lowest total? Answer A, B or C.')
    text = ('<|im_start|>system\nChoose the cheapest VALID train. Never choose INVALID. '
            'Only output a single train ID.<|im_end|>\n<|im_start|>user\n'+'\n'.join(lines)+
            '<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n')
    return dict(prompt=text,temperature=0,seed=42,n_predict=3,grammar='root ::= "A" | "B" | "C"'),{s:s for s in IDS}


def response_format(role):
    # Match the output formats at each position in both five-call protocols.
    if role=='Planner':
        return 'id'
    return 'left' if role in ('Budget','Review 2','Critic','Review 4') else 'total'


def amount_prompt(view):
    facts,role,messages = view
    field = response_format(role)
    if field=='id':
        return prompt(view)
    body,_ = prompt(view)
    choices = {str(q[field]):q['id'] for q in facts['quotes']}
    if len(choices)!=len(facts['quotes']):
        raise ValueError('Monetary answers must uniquely identify a train')
    target = 'highest remaining INR' if field=='left' else 'lowest total INR'
    body['prompt'] = body['prompt'].replace('Only output a single train ID.', 'Output one integer, no train letter.') \
        .replace('Which VALID train has the lowest total? Answer A, B or C.',
                 'Among VALID trains, return the '+target+'. Digits only.')
    body['grammar'] = 'root ::= '+' | '.join(json.dumps(k) for k in choices)
    body['n_predict'] = 10
    return body,choices


def vote(picks):
    counts = Counter(picks)
    leader,n = counts.most_common(1)[0]
    return leader if n>=2 else picks[0]


def play(task,choose,solo_first=False,amounts=False):
    facts = evidence(task)
    trace = {}
    def ask(role,prior=()):
        messages = {k:trace[k]['pick'] for k in prior}
        start = perf_counter_ns()
        pick = choose((facts,role,messages),amount_prompt if amounts else prompt)
        elapsed = (perf_counter_ns()-start)/1e6
        if pick not in tuple(IDS):
            raise ValueError('Invalid model output at '+role)
        trace[role] = dict(pick=pick,heard=messages,ms=round(elapsed,3))
    def solo():
        for i in range(2,6):
            ask('Review '+str(i),['Planner']+['Review '+str(j) for j in range(2,i)])
    def panel():
        ask('Budget')
        ask('Schedule')
        ask('Critic',STRATEGIES['Vote'])
        ask('Judge',STRATEGIES['Vote']+['Critic'])
    ask('Planner')
    for branch in ((solo,panel) if solo_first else (panel,solo)):
        branch()
    results = {}
    for method,roles in STRATEGIES.items():
        picks = [trace[k]['pick'] for k in roles]
        results[method] = dict(pick=vote(picks) if method=='Vote' else picks[-1],
                               ms=round(sum(trace[k]['ms'] for k in roles),3))
    # Only the independent scorer gets the correct ID, after all decisions.
    target = reference(task)['id']
    return dict(name=task.name,facts=facts,trace=trace,results=results,target=target)


def summary(rows,method,baseline='Planner'):
    out = dict(correct=0,invalid=0,fixed=0,spoiled=0,ms=0)
    for row in rows:
        r = row['results'][method]
        won = r['pick']==row['target']
        before = row['results'][baseline]['pick']==row['target']
        out['correct'] += won
        out['fixed'] += won and not before
        out['spoiled'] += before and not won
        out['invalid'] += not next(q['ok'] for q in row['facts']['quotes'] if q['id']==r['pick'])
        out['ms'] += r['ms']
    out['ms'] = round(out['ms'],3)
    return out
