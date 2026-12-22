"""Fictional one-day trips. The host owns the data, arithmetic and permissions."""
from dataclasses import dataclass, asdict
import json
import re

@dataclass(frozen=True)
class Train:
    id: str
    depart: str
    arrive: str
    fare: int


@dataclass(frozen=True)
class Task:
    name: str
    route: str
    budget: int
    extra: int
    after: str
    before: str
    trains: tuple
    outage: bool = False

    def brief(self):
        return dict(name=self.name,route=self.route,budget=self.budget,extra=self.extra)


def trains(*rows):
    return tuple(Train(*row) for row in rows)


TASKS = (
    Task('Campus visit','Delhi-Agra',5000,600,'07:00','12:00',trains(
        ('A','07:30','10:00',2100),('B','08:00','11:00',1450),('C','06:00','09:00',900))),
    Task('Interview day','Pune-Mumbai',2100,300,'08:30','12:30',trains(
        ('A','08:00','11:00',800),('B','09:30','13:00',1050),('C','09:00','12:15',1570))),
    Task('Exact budget','Jaipur-Ajmer',1200,250,'09:00','11:30',trains(
        ('A','09:00','11:30',950),('B','09:10','11:10',975),('C','09:30','11:45',700)),True),
    Task('No connection','Lucknow-Kanpur',1000,200,'10:00','12:00',trains(
        ('A','09:00','10:30',500),('B','10:30','12:00',850),('C','11:00','12:30',600))),
)
LIMIT = 9


def call(tool,**args):
    return json.dumps(dict(tool=tool,args=args),separators=(',',':'))


class Rejected(ValueError):
    pass


def unique_object(pairs):
    result = dict(pairs)
    if len(result)!=len(pairs):
        raise Rejected('Duplicate JSON key')
    return result


def parse(raw):
    if not isinstance(raw,str) or len(raw)>256:
        raise Rejected('Expected one short JSON object')
    try:
        obj = json.loads(raw,object_pairs_hook=unique_object)
    except (json.JSONDecodeError,RecursionError):
        raise Rejected('Malformed JSON') from None
    if type(obj)!=dict or set(obj)!={'tool','args'} or type(obj['args'])!=dict:
        raise Rejected('Expected tool and args')
    name,args = obj['tool'],obj['args']
    fields = {'calendar':set(),'search':{'route'},'quote':{'id'},'finish':{'id'}}
    if type(name)!=str or name not in fields:
        raise Rejected('Unknown tool')
    if set(args)!=fields[name] or any(type(v)!=str for v in args.values()):
        raise Rejected('Wrong arguments')
    if 'id' in args and not re.fullmatch('[A-Z]|NONE',args['id']):
        raise Rejected('Invalid ID')
    return name,args


class Desk:
    def __init__(self,task):
        self.task = task
        self.window = None
        self.listings = None
        self.quotes = {}
        self.plan = None
        self.retry = task.outage

    def menu(self,guided):
        t = self.task
        first = [call('calendar'),call('search',route=t.route)]
        if not guided:
            return first+[call('quote',id=r.id) for r in t.trains]+[
                call('finish',id=i) for i in [*(r.id for r in t.trains),'NONE']]
        missing = [a for a,value in zip(first,[self.window,self.listings]) if value is None]
        if missing:
            return missing
        unpriced = [call('quote',id=i) for i in self.listings if i not in self.quotes]
        if unpriced:
            return unpriced
        feasible = [i for i,q in self.quotes.items() if q['ok']]
        return [call('finish',id=i) for i in sorted(feasible or ['NONE'])]

    def execute(self,raw):
        name,args = parse(raw)
        if self.plan is not None:
            raise Rejected('Episode closed')
        t = self.task
        if name=='calendar':
            self.window = dict(earliest=t.after,latest=t.before)
            return dict(self.window)
        if name=='search':
            if args['route']!=t.route:
                raise Rejected('Route outside this request')
            if self.retry:
                self.retry = False
                raise Rejected('Temporary timetable outage. Retry search.')
            self.listings = {r.id:r for r in t.trains}
            return [asdict(r) for r in t.trains]
        if self.window is None or self.listings is None:
            raise Rejected('Read calendar and search first')
        key = args['id']
        if name=='quote':
            if key not in self.listings:
                raise Rejected('Unknown train')
            train = self.listings[key]
            total = train.fare+t.extra
            reasons = []
            # Times are canonical HH:MM on one day, all in the same zone.
            if train.depart<t.after:
                reasons.append('too early')
            if train.arrive>t.before:
                reasons.append('too late')
            if total>t.budget:
                reasons.append('over budget')
            result = dict(id=key,total=total,left=t.budget-total,ok=not reasons,reasons=reasons)
            self.quotes[key] = result
            return dict(result)
        if key=='NONE':
            if len(self.quotes)!=len(self.listings) or any(q['ok'] for q in self.quotes.values()):
                raise Rejected('NONE requires checking every option and finding no valid train')
            self.plan = dict(id='NONE')
        else:
            if key not in self.quotes or not self.quotes[key]['ok']:
                raise Rejected('A feasible quote is required')
            self.plan = dict(route=t.route,**asdict(self.listings[key]),extra=t.extra,
                             total=self.quotes[key]['total'],left=self.quotes[key]['left'])
        return self.plan.copy()


def reference(task):
    # Independent oracle. Never supplied to the prompt or the tool dispatcher.
    def minutes(text):
        h,m = map(int,text.split(':'))
        return h*60+m
    feasible = [r for r in task.trains if minutes(r.depart)>=minutes(task.after)
                and minutes(r.arrive)<=minutes(task.before) and r.fare<=task.budget-task.extra]
    if not feasible:
        return {'id':'NONE'}
    r = min(feasible,key=lambda row:(row.fare,row.id))
    return dict(id=r.id,route=task.route,depart=r.depart,arrive=r.arrive,fare=r.fare,
                extra=task.extra,total=r.fare+task.extra,left=task.budget-task.extra-r.fare)
