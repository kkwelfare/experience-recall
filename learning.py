"""Local receipts for owner-bound revision results. No tool arguments or free text persisted."""
import hashlib,json,sqlite3,threading,re
from collections import OrderedDict
from pathlib import Path
from contextlib import closing
from .recall import ADVICE,verified,candidates

KEYS=('root_id','version','artifact','baseline','candidate')
OUTCOMES=('changed','irrelevant','missing','no_effect')
def digest(*items):
    return hashlib.sha256(json.dumps(items,sort_keys=True).encode()).hexdigest()

def connect(path):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    if path.is_symlink():raise ValueError
    path.touch(mode=0o600,exist_ok=True)
    db=sqlite3.connect(path,timeout=.25)
    db.execute('CREATE TABLE IF NOT EXISTS lessons(owner TEXT, family TEXT, revision TEXT, lesson TEXT, outcome TEXT, proof TEXT, PRIMARY KEY(owner,revision,lesson))')
    return db

class Learning:
    def __init__(self,path):
        self.path=Path(path);self.lock=threading.RLock();self.hosts=OrderedDict();self.latest=OrderedDict();self.events=OrderedDict()
    def put(self,table,k,v):
        table[k]=v;table.move_to_end(k)
        while len(table)>256:table.popitem(last=False)
    def host(self,session_id='',turn_id='',platform='',sender_id='',**kw):
        if platform not in ('discord','slack') or not all((session_id,turn_id,sender_id)):return
        with self.lock:
            k=session_id,turn_id;o=digest(session_id,platform,sender_id)
            self.put(self.hosts,k,o if self.hosts.get(k,o)==o else None)
    def transform(self,tool_name='',result=None,args=None,session_id='',turn_id='',**kw):
        if tool_name!='request_goal_revision' or not isinstance(result,str):return
        try:
            with self.lock:
                owner=self.hosts.get((session_id,turn_id))
                if not owner:return
                r=json.loads(result)
                if r.get('ok') is not True or r.get('advisory_only') is not True or r['key']!={k:args[k] for k in KEYS}:return
                key=r['key'];rev=digest(key);scope=digest(r['scope']);states=r['states']
                if not states or set(states)!=set(r['scope']['change']+r['scope']['preserve']):return
                fresh=args.get('checks',[])
                proof={item['id']:(digest(part),item['result'],bool(item.get('method'))) for part,items in r['evidence'].items() for item in items if item['id'] in r['active_ids'][part] and {k:v for k,v in item.items() if k!='id'} in fresh}
                todo={digest(p) for p,v in states.items() if v!='pass'}
                ids={x for group in r['active_ids'].values() for x in group}
                if 'change' in args:
                    for token,event in list(self.events.items()):
                        if event[:2]==(owner,rev):del self.events[token]
                self.put(self.latest,(owner,rev),(turn_id,scope,proof))
                if not todo or not ids:return
                text=' '.join(states)[:1200];eligible=['coverage']
                if re.search('肘|手首|掌|手のひら|腕|動画|動き|elbow|wrist|motion',text,re.I):eligible.append('sequence')
                eligible+=candidates(text+' の一部を修正して確認')
                for pattern,name in [('レイアウト|余白|行間|文字切れ','layout'),('口パク|口形','mouth'),('音声|発音','voice'),('引用|出典','source'),('絵柄|イラスト','image')]:
                    if re.search(pattern,text):eligible.append(name)
                eligible=list(dict.fromkeys(eligible));family=digest(key['root_id'],key['version'],key['artifact'],sorted(eligible))
                score={}
                if self.path.is_file():
                    with closing(sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True,timeout=.25)) as db:
                        for k,v in db.execute("select lesson,sum(case outcome when 'changed' then 2 when 'missing' then 1 when 'irrelevant' then -1 else 0 end) from lessons where owner=? and family=? and revision!=? group by lesson",(owner,family,rev)):score[k]=v
                # Never remove the partial-verification warning. Rank only eligible static lessons.
                ranked=sorted(eligible[1:],key=lambda k:-score.get(k,0))
                picks=verified(['coverage']+[k for k in ranked if score.get(k,0)>=0])
                picks.sort(key=lambda k:-score.get(k,0))
                receipt=digest(owner,rev,scope,sorted(ids),sorted(todo),picks)
                self.put(self.events,receipt,(owner,rev,scope,ids,todo,picks,family,eligible))
                r['experience']={'advisory_only':True,'receipt':receipt,'lessons':{k:ADVICE[k] for k in picks},'other_eligible_ids':[k for k in eligible if k not in picks],'phase':'verification' if 'checks' in args else 'review','guidance':'Before reporting completion compare review_parts with the same candidate. After new evidence only, use experience_evaluate with this earlier receipt and a new check ID if the effect is known. Never infer approval.'}
                return json.dumps(r,ensure_ascii=False)
        except Exception:return None  # optional advisory must not swallow original result
    def evaluate(self,args=None,session_id='',turn_id='',**kw):
        try:
            if not turn_id:
                from approval.context import _approval_session_id,_approval_turn_id
                if session_id==_approval_session_id.get():turn_id=_approval_turn_id.get()
            with self.lock:
                if set(args)!=set(FIELDS):raise ValueError
                owner=self.hosts[session_id,turn_id];who,rev,scope,ids,todo,picks,family,eligible=self.events[args['receipt']]
                turn,current,proof=self.latest[owner,rev];ref=args['check_id'];lesson=args['lesson'];out=args['outcome']
                if not owner or owner!=who or turn!=turn_id or current!=scope or ref in ids or ref not in proof:raise ValueError
                part,state,method=proof[ref]
                if not method or state=='unknown' or part not in todo or out not in OUTCOMES or lesson not in ADVICE:raise ValueError
                if (lesson in picks)==(out=='missing'):raise ValueError
                if out=='missing' and lesson not in eligible:raise ValueError
                with closing(connect(self.path)) as db,db:
                    db.execute('insert into lessons values(?,?,?,?,?,?)',(owner,family,rev,lesson,out,digest(ref)))
                return json.dumps(dict(ok=True,advisory_only=True,recorded=out))
        except Exception:return json.dumps(dict(ok=False,error='Need prior receipt, same owner and scope, new scoped observation this turn, and no prior rating.'))

FIELDS={'receipt':{'type':'string'},'check_id':{'type':'string'},'lesson':{'type':'string','enum':list(ADVICE)},'outcome':{'type':'string','enum':list(OUTCOMES)}}
