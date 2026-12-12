import json
from sqlalchemy import text
from mlops.database import engine

def run(sql, **params):
    with engine.begin() as c:
        r=c.execute(text(sql),params)
        return [dict(x) for x in r.mappings()] if r.returns_rows else []

def put(kind, namespace, key, value):
    run('INSERT INTO records(kind,ns,key,data) VALUES (:k,:n,:i,CAST(:d AS jsonb)) ON CONFLICT(kind,ns,key) DO UPDATE SET data=excluded.data',k=kind,n=namespace,i=key,d=json.dumps(value,ensure_ascii=False))

def get(kind, namespace, key):
    rows=run('SELECT data FROM records WHERE kind=:k AND ns=:n AND key=:i',k=kind,n=namespace,i=key)
    return rows[0]['data'] if rows else None

def items(kind, namespace):
    return [r['data'] for r in run('SELECT data FROM records WHERE kind=:k AND ns=:n ORDER BY key',k=kind,n=namespace)]

def init():
    run('CREATE TABLE IF NOT EXISTS records(kind text, ns text, key text, data jsonb NOT NULL, PRIMARY KEY(kind,ns,key))')
