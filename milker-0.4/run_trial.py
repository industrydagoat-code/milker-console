"""Run a fresh, consecutive 5-window public-data trial in a private directory."""
import argparse
import gzip
import json
import os
import time
from pathlib import Path
from market import Feed
from benchmark import report
from paper import Brain
from audit import reconciliation

POLICIES=('auto','assigned','frozen')

def write(path,obj):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj,indent=1,allow_nan=False))
    tmp.replace(path)

def analyze(path):
    frames={};events={k:[] for k in POLICIES}
    brains={k:Brain(k) for k in POLICIES}
    with open(path/'observations.jsonl') as src:
        for line in src:
            if not line.endswith('\n'):break
            r=json.loads(line)
            x=r['frame']
            assert x['ts'] not in frames
            frames[x['ts']]=x
            for k,b in brains.items():
                e=b.step(x)
                assert e==r[k], (x['ts'],k)
                events[k].extend(e)
    data={k:[reconciliation(events[k],frames,i) for i in range(5)] for k in POLICIES}
    write(path/'verified.json',data)
    print(len(frames),'frames checked, ledger balances and event sequences match')
    return data

def trial(path,start):
    path.mkdir(parents=True,exist_ok=False)
    end=start+4500;feed=Feed()
    s=dict(begin=start,end=end,policies=list(POLICIES),status='Waiting for first window',windows={},last=0,results={})
    write(path/'summary.json',s)
    brains={k:Brain(k) for k in POLICIES};events={k:[] for k in POLICIES};pending=set()
    while time.time()<start:
        time.sleep(min(5,max(0,start-time.time())))
    with open(path/'observations.jsonl','x',buffering=1) as dest:
        while time.time()<end+150:
            wall=time.time();frame=feed.frame();t=frame['ts']
            if t>=end:frame['quotes']={}
            else:
                buckets=s['windows'].setdefault(str(int(t//900)*900),dict(frames=0,synchronized=0,assets={a:0 for a in ('BTC','XRP','ETH','SOL')}))
                buckets['frames']+=1
                buckets['synchronized']+=int(len(frame['quotes'])==4)
                for a,q in frame['quotes'].items():
                    buckets['assets'][a]+=1;pending.add(q['ticker'])
            for o in frame['outcomes']:pending.discard(o['ticker'])
            row=dict(frame=frame)
            for k,b in brains.items():
                e=b.step(frame);events[k].extend(e);row[k]=e
                s['results'][k]=report(b,events[k])
            row['processed']=time.time()
            dest.write(json.dumps(row,separators=(',',':'),allow_nan=False)+'\n')
            dest.flush();os.fsync(dest.fileno())
            s.update(last=t,status='In progress',pending=sorted(pending))
            write(path/'summary.json',s)
            if t>=end and not pending:break
            time.sleep(max(.5,6-time.time()+wall))
    done=len(s['windows'])==5 and all(w['synchronized'] and min(w['assets'].values()) for w in s['windows'].values())
    s['status']='Five sampled windows' if done and s['last']>=end else 'Incomplete'
    write(path/'summary.json',s)
    analyze(path)

if __name__=='__main__':
    os.umask(0o077)
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path)
    p.add_argument('--check',type=Path)
    args=p.parse_args()
    if args.check: analyze(args.check)
    else:
        start=int(time.time()//900+1)*900
        path=args.out or Path.home()/'.milker04'/('study-'+str(start))
        print('Next UTC start',time.strftime('%Y-%m-%d %H:%M',time.gmtime(start)),'|',path,flush=True)
        trial(path,start)
