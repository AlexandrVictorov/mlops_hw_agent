import os,json,uuid
from pathlib import Path
from fastapi import FastAPI,HTTPException,Header,Depends
from pydantic import BaseModel,ConfigDict
from sqlalchemy import text
from mlops.database import engine,check_database
from mlops.store import init,put,get,items,run
app=FastAPI(title='NimbusDesk')
DATA=Path(__file__).resolve().parents[1]/'data'

def identity(authorization:str=Header('')):
    import hmac
    for user in ['alice','anton','olga','boris']:
        token=os.getenv('TOKEN_'+user.upper(),'')
        if token and hmac.compare_digest(authorization,'Bearer '+token):
            result=get('identity','global',user)
            if result:return result
    raise HTTPException(401,'Unauthorized')

@app.get('/health')
def health(): return {'status':'ok','database':check_database()}
@app.get('/identity')
def who(i=Depends(identity)): return i
@app.get('/account')
def account(i=Depends(identity)): return get('account','global',i['tenant_id'])
@app.get('/status/{service}')
def status(service:str,i=Depends(identity)):
    if service not in ['upload','auth','search']:raise HTTPException(422,'Unknown service')
    return get('status','global',service+':'+account(i)['region'])
@app.get('/ticket/{ticket}')
def ticket(ticket:str,i=Depends(identity)):
    t=get('ticket','global',ticket)
    if not t or t['tenant_id']!=i['tenant_id'] or (i['role']!='operator' and t['user_id']!=i['user_id']):raise HTTPException(404,'Not found')
    return t
class Ticket(BaseModel):
    model_config=ConfigDict(extra='forbid')
    service_id:str
    subject:str
    description:str
    priority:str='P3'
@app.post('/ticket')
def create(body:Ticket,idempotency_key:str=Header(...),x_internal_key:str=Header(''),i=Depends(identity)):
    if not os.getenv('INTERNAL_KEY') or x_internal_key!=os.getenv('INTERNAL_KEY'):raise HTTPException(403)
    if body.service_id not in ['upload','auth','search'] or body.priority not in ['P1','P2','P3']:raise HTTPException(422)
    k=i['user_id']+':'+idempotency_key; payload=body.model_dump()
    with engine.begin() as c:
        c.execute(text('SELECT pg_advisory_xact_lock(hashtext(:k))'),{'k':k})
        old=c.execute(text("SELECT data FROM records WHERE kind='idem' AND ns='global' AND key=:k"),{'k':k}).scalar()
        if old:
            if old['payload']!=payload:raise HTTPException(409)
            return old['result']
        t=dict(payload,ticket_id='T-'+uuid.uuid4().hex,user_id=i['user_id'],tenant_id=i['tenant_id'],status='open')
        for kind,key,data in [('ticket',t['ticket_id'],t),('idem',k,{'payload':payload,'result':t})]:
            c.execute(text("INSERT INTO records VALUES (:kind,'global',:key,CAST(:data AS jsonb))"),dict(kind=kind,key=key,data=json.dumps(data)))
        return t

def seed():
    init(); d=json.loads((DATA/'service_state.json').read_text(encoding='utf8'))
    for kind,group,key in [('identity','identities','user_id'),('account','accounts','tenant_id'),('status','service_statuses',None),('ticket','tickets','ticket_id')]:
        for x in d[group]:
            k=x[key] if key else x['service_id']+':'+x['region']
            run('INSERT INTO records VALUES (:k,\'global\',:i,CAST(:d AS jsonb)) ON CONFLICT DO NOTHING',k=kind,i=k,d=json.dumps(x))
if __name__=='__main__':seed()
