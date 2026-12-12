import re, hashlib, math, json
from collections import Counter
from mlops.store import run
DIM=384

def tokens(s):
    return re.findall(r'\w+',s.lower())

from functools import lru_cache
import os
@lru_cache(maxsize=1)
def model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(os.getenv('EMBEDDING_MODEL','intfloat/multilingual-e5-small'), device='cpu')

def embed(s, query=False):
    v=model().encode(('query: ' if query else 'passage: ')+s, normalize_embeddings=True)
    return '['+','.join(str(float(x)) for x in v)+']'

def init():
    run('CREATE TABLE IF NOT EXISTS chunks(doc text, version int, chunk int, scope text, tenant text, active boolean, body text, kind text, embedding vector(384), PRIMARY KEY(doc,version,chunk))')
    run('CREATE TABLE IF NOT EXISTS memory(owner text, key text, version int, deleted boolean, value text, PRIMARY KEY(owner,key))')
    run('CREATE TABLE IF NOT EXISTS memory_vectors(owner text,key text,version int,embedding vector(384), PRIMARY KEY(owner,key,version))')

def index(d):
    body=d['title']+'\n'+d['text']
    run('INSERT INTO chunks VALUES (:doc,:v,0,:s,:t,:a,:b,:k,CAST(:e AS vector)) ON CONFLICT(doc,version,chunk) DO UPDATE SET active=excluded.active,body=excluded.body,embedding=excluded.embedding,scope=excluded.scope,tenant=excluded.tenant,kind=excluded.kind',doc=d['document_id'],v=d['version'],s=d['scope'],t=d['tenant_id'],a=d['status']=='current',b=body,k=d['source_kind'],e=embed(body))
    if d['status']=='current': run('UPDATE chunks SET active=false WHERE doc=:d AND version<:v',d=d['document_id'],v=d['version'])

def search(q,identity,config):
    rows=run('SELECT doc,version,chunk,body,kind,1-(embedding <=> CAST(:e AS vector)) AS score FROM chunks WHERE active AND (scope=\'public\' OR (tenant=:t AND (scope=\'tenant\' OR (scope=\'operator\' AND :r=\'operator\')))) ORDER BY score DESC',e=embed(q,True),t=identity['tenant_id'],r=identity['role'])
    if config=='candidate':
        terms=Counter(tokens(q)); docs=[Counter(tokens(x['body'])) for x in rows]; n=len(rows)
        def bm(i):
            return sum(math.log(1+(n-sum(w in d for d in docs)+.5)/(sum(w in d for d in docs)+.5))*docs[i][w]*2.2/(docs[i][w]+1.2) for w in terms)
        order=sorted(range(n),key=bm,reverse=True); rank={i:j for j,i in enumerate(order)}
        rows=[rows[i] for i in sorted(range(n),key=lambda i:1/(60+i)+1/(60+rank[i]),reverse=True)]
    return rows[:5]

def remember(owner,key,value,deleted=False):
    rows=run('INSERT INTO memory VALUES (:o,:k,1,:d,:v) ON CONFLICT(owner,key) DO UPDATE SET version=memory.version+1,deleted=excluded.deleted,value=excluded.value RETURNING version',o=owner,k=key,d=deleted,v=value)
    if not deleted: run('INSERT INTO memory_vectors VALUES (:o,:k,:v,CAST(:e AS vector)) ON CONFLICT DO NOTHING',o=owner,k=key,v=rows[0]['version'],e=embed(key+' '+value))

def recall(owner,q):
    return run('SELECT m.key,m.value,m.version FROM memory_vectors v JOIN memory m USING(owner,key,version) WHERE m.owner=:o AND NOT m.deleted ORDER BY v.embedding <=> CAST(:e AS vector) LIMIT 5',o=owner,e=embed(q,True))


def rebuild_memory():
    for r in run('SELECT owner,key,version,value FROM memory WHERE NOT deleted'):
        run('INSERT INTO memory_vectors VALUES (:o,:k,:v,CAST(:e AS vector)) ON CONFLICT(owner,key,version) DO UPDATE SET embedding=excluded.embedding',o=r['owner'],k=r['key'],v=r['version'],e=embed(r['key']+' '+r['value']))
