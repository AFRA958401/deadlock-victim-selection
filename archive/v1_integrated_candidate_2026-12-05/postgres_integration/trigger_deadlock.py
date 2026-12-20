"""Reproducible PostgreSQL deadlock-detection integration check.
This validates engine detection/rollback, NOT the proposed victim-selection policy.
Requires psycopg (v3) or psycopg2, and a local PostgreSQL instance.
"""
import os, threading, time
DSN=os.getenv('PG_DSN','host=localhost port=55432 dbname=deadlock_lab user=deadlock_lab password=deadlock_lab_pw')
try:
    import psycopg
    connect=lambda: psycopg.connect(DSN)
except ImportError:
    try:
        import psycopg2
        connect=lambda: psycopg2.connect(DSN)
    except ImportError as e:
        raise SystemExit('Install psycopg[binary] or psycopg2-binary before running this check') from e
barrier=threading.Barrier(2); results=[]; lock=threading.Lock()
def worker(name, first, second):
    conn=connect(); conn.autocommit=False
    try:
        cur=conn.cursor(); cur.execute('SET deadlock_timeout = \'500ms\'')
        cur.execute('BEGIN'); cur.execute('UPDATE deadlock_items SET value=value+1 WHERE id=%s',(first,))
        barrier.wait(timeout=10); time.sleep(.2)
        cur.execute('UPDATE deadlock_items SET value=value+1 WHERE id=%s',(second,))
        conn.commit(); outcome='committed'
    except Exception as ex:
        try: conn.rollback()
        except Exception: pass
        outcome=f'aborted: {getattr(ex, "sqlstate", getattr(ex, "pgcode", "unknown"))} {ex.__class__.__name__}'
    finally:
        conn.close()
    with lock: results.append((name,outcome))
threads=[threading.Thread(target=worker,args=('A',1,2),daemon=True),threading.Thread(target=worker,args=('B',2,1),daemon=True)]
for t in threads:t.start()
for t in threads:t.join(15)
if any(t.is_alive() for t in threads): raise SystemExit('FAIL: worker timed out; possible deadlock not resolved')
print('Transaction outcomes:',results)
if sum('40P01' in outcome for _,outcome in results) != 1: raise SystemExit('FAIL: expected exactly one PostgreSQL deadlock error 40P01')
if sum(outcome=='committed' for _,outcome in results) != 1: raise SystemExit('FAIL: expected exactly one transaction commit')
conn=connect(); cur=conn.cursor(); cur.execute('SELECT id,value FROM deadlock_items ORDER BY id'); final_rows=cur.fetchall(); print('Final row values:',final_rows); cur.close(); conn.close()
if final_rows != [(1,1),(2,1)]: raise SystemExit(f'FAIL: rollback invariant violated; expected [(1,1),(2,1)], got {final_rows}')
print('PASS: engine detected a deadlock, aborted exactly one transaction, and preserved expected committed state. This does not test a custom recovery policy.')
