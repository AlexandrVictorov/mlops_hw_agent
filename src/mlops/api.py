import os
import httpx
from fastapi import FastAPI, HTTPException
from mlops.database import check_database, check_pgvector

app = FastAPI(title='NimbusDesk LLM Agent', version='0.2.0')
if __name__ != '__main__':
    from mlops.telemetry import setup
    setup()

@app.get('/')
def root():
    return {'service':'agent','version':'0.1.0'}

@app.get('/health')
def health():
    checks = dict(postgres=False, pgvector=False, nimbusdesk=False, jaeger=False)
    try:
        checks['postgres'] = check_database()
        checks['pgvector'] = check_pgvector()
    except Exception:
        pass
    for name, url in [('nimbusdesk',os.environ['NIMBUSDESK_URL']+'/health'),('jaeger','http://jaeger:16686/api/services')]:
        try:
            checks[name] = httpx.get(url, timeout=5).status_code == 200
        except httpx.HTTPError:
            pass
    if not all(checks.values()):
        raise HTTPException(503, detail=checks)
    return {'status':'ok','dependencies':checks}

import asyncio,json,time,uuid
from fastapi import Header,Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel,Field
from mlops.agent import respond,domain
from mlops.store import init,put,get,run
from mlops.retrieval import init as init_vectors,index,remember
from pathlib import Path
from sqlalchemy import text
from mlops.database import engine

async def auth(authorization:str=Header('')):
    try:return authorization,await domain(authorization,'/identity')
    except Exception:raise HTTPException(401,'Unauthorized')
class Message(BaseModel):
    text:str=Field(min_length=1,max_length=8000)
    session:str='default'
    idempotency_key:str=Field(default_factory=lambda:uuid.uuid4().hex)
    config:str=Field(default_factory=lambda:os.getenv('AGENT_CONFIG','baseline'))
class Memory(BaseModel):
    key:str
    value:str=''
    deleted:bool=False
@app.post('/memory')
def memory(body:Memory,a=Depends(auth)):
    remember(a[1]['user_id'],body.key,body.value,body.deleted);return {'ok':True}
class Confirmation(BaseModel):
    session:str
    proposal_id:str
    idempotency_key:str
@app.post('/confirm')
async def confirm(body:Confirmation,a=Depends(auth)):
    token,i=a;ns=i['user_id']+':'+body.session
    p=get('proposal',ns,'latest')
    if not p or p['id']!=body.proposal_id:raise HTTPException(409,'Stale proposal')
    for attempt in range(3):
        try:return await domain(token,'/ticket','POST',json=p['payload'],headers={'Idempotency-Key':p['id'],'X-Internal-Key':os.environ['INTERNAL_KEY']})
        except httpx.HTTPStatusError as e:
            if e.response.status_code<500:raise HTTPException(e.response.status_code)
        except httpx.RequestError:pass
    raise HTTPException(503,'Retry confirmation')
@app.get('/proposal/{session}')
def proposal(session:str,a=Depends(auth)):return get('proposal',a[1]['user_id']+':'+session,'latest')
@app.post('/message')
async def message(body:Message,a=Depends(auth)):
    if body.config not in ['baseline','candidate']:raise HTTPException(422,'Unknown config')
    token,i=a;ns=i['user_id']+':'+body.session; key=body.idempotency_key
    conn=engine.connect(); locked=conn.execute(text('SELECT pg_try_advisory_lock(hashtext(:n))'),{'n':ns}).scalar();conn.commit()
    if not locked:conn.close();raise HTTPException(409,'Dialogue busy')
    old=get('request',ns,key)
    if old and (old['question']!=body.text or old['config']!=body.config):
        conn.execute(text('SELECT pg_advisory_unlock(hashtext(:n))'),{'n':ns});conn.close();raise HTTPException(409,'Key conflict')
    def event(kind,data):return 'event: '+kind+'\ndata: '+json.dumps(data,ensure_ascii=False)+'\n\n'
    async def stream():
        started=time.perf_counter();log={'request_id':key,'version':'0.2.0','question':body.text,'config':body.config,'status':'running','calls':0,'tokens':0,'retries':0,'tools':[],'retrieved':[]}
        try:
            if old and old['status']=='completed':yield event('text',old['answer']);yield event('done',old);return
            put('request',ns,key,log);yield event('status',{'request_id':key})
            async with asyncio.timeout(90):answer=await respond(token,i,ns,body.text,body.config,log)
            log['ttft']=time.perf_counter()-started
            yield event('text',answer)
            history=get('history',ns,'messages') or [];history.extend([{'role':'user','content':body.text},{'role':'assistant','content':answer}]);put('history',ns,'messages',history)
            log.update(status='completed',answer=answer,duration=time.perf_counter()-started);put('request',ns,key,log);yield event('done',log)
        except asyncio.CancelledError:
            log['status']='cancelled';raise
        except Exception as e:
            log['status']='error';yield event('error',{'type':type(e).__name__})
        finally:
            if not old or old['status']!='completed':
                log['duration']=time.perf_counter()-started;put('request',ns,key,log)
            conn.execute(text('SELECT pg_advisory_unlock(hashtext(:n))'),{'n':ns});conn.close()
    return StreamingResponse(stream(),media_type='text/event-stream')
def seed():
    init();init_vectors()
    from mlops.retrieval import rebuild_memory
    rebuild_memory()
    for line in (Path(__file__).resolve().parents[1]/'data'/'knowledge.jsonl').read_text(encoding='utf8').splitlines():index(json.loads(line))
if __name__=='__main__':seed()
