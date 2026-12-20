"""Repeated PostgreSQL engine deadlock detection/rollback check.

Infrastructure validation only: does not implement or test the proposed policy.
Run: python repeated_deadlock_benchmark.py --rounds 100 --csv pg_deadlock_runs.csv
"""
import argparse, csv, os, threading, time
from datetime import datetime, timezone
DSN = os.getenv('PG_DSN','host=localhost port=55432 dbname=deadlock_lab user=deadlock_lab password=deadlock_lab_pw')
try:
    import psycopg
    connect=lambda: psycopg.connect(DSN)
except ImportError:
    try:
        import psycopg2
        connect=lambda: psycopg2.connect(DSN)
    except ImportError as e:
        raise SystemExit('Install psycopg[binary] or psycopg2-binary') from e

def run_round(round_id):
    barrier=threading.Barrier(2); outcomes={}; lock=threading.Lock()
    def worker(name, first, second):
        conn=connect(); started=time.perf_counter(); code=''; outcome='error'
        try:
            cur=conn.cursor(); cur.execute("SET deadlock_timeout='200ms'")
            cur.execute('BEGIN'); cur.execute('UPDATE deadlock_items SET value=value+1 WHERE id=%s',(first,))
            barrier.wait(timeout=8)
            cur.execute('UPDATE deadlock_items SET value=value+1 WHERE id=%s',(second,))
            conn.commit(); outcome='committed'
        except Exception as exc:
            code=getattr(exc,'sqlstate',getattr(exc,'pgcode',''))
            try: conn.rollback()
            except Exception: pass
            outcome='aborted' if code=='40P01' else 'error'
        finally:
            conn.close()
        with lock: outcomes[name]=(outcome,code,round((time.perf_counter()-started)*1000,3))
    ts=[threading.Thread(target=worker,args=('A',1,2)),threading.Thread(target=worker,args=('B',2,1))]
    for t in ts:t.start()
    for t in ts:t.join(12)
    if any(t.is_alive() for t in ts): raise RuntimeError(f'round {round_id}: worker timeout')
    if sum(x[0]=='committed' for x in outcomes.values())!=1 or sum(x[1]=='40P01' for x in outcomes.values())!=1:
        raise RuntimeError(f'round {round_id}: unexpected outcomes {outcomes}')
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT id,value FROM deadlock_items ORDER BY id'); rows=cur.fetchall()
    if rows != [(1,1),(2,1)]: raise RuntimeError(f'round {round_id}: rollback invariant mismatch: {rows}')
    return {'round':round_id,'utc':datetime.now(timezone.utc).isoformat(),'winner':next(k for k,v in outcomes.items() if v[0]=='committed'),
            'victim':next(k for k,v in outcomes.items() if v[1]=='40P01'),'A_ms':outcomes['A'][2],'B_ms':outcomes['B'][2],
            'sqlstate_A':outcomes['A'][1],'sqlstate_B':outcomes['B'][1],'verified_rows':str(rows)}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--rounds',type=int,default=100); ap.add_argument('--csv',default='pg_deadlock_runs.csv'); args=ap.parse_args()
    if args.rounds<1: ap.error('--rounds must be >= 1')
    allrows=[]
    for i in range(1,args.rounds+1):
        with connect() as conn:
            with conn.cursor() as cur: cur.execute('UPDATE deadlock_items SET value=0')
        row=run_round(i); allrows.append(row); print(f"{i}/{args.rounds}: victim={row['victim']} verified")
    with open(args.csv,'w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=allrows[0].keys()); writer.writeheader(); writer.writerows(allrows)
    print(f'PASS: {args.rounds} repetitions. CSV: {args.csv}')
    print('Interpretation limit: validates PostgreSQL deadlock detection/rollback only, not a custom victim policy.')
if __name__=='__main__': main()
