import asyncio,json,os,sys,uuid,time
from pathlib import Path
import httpx
DATA=Path(__file__).resolve().parents[1]/'data'
async def message(c,user,session,q,config):
    start=time.perf_counter();out={'answer':'','status':'error'}
    async with c.stream('POST','/message',headers={'Authorization':'Bearer '+os.environ['TOKEN_'+user.upper()]},json={'text':q,'session':session,'config':config}) as r:
        r.raise_for_status();kind=''
        async for line in r.aiter_lines():
            if line.startswith('event: '):kind=line[7:]
            if line.startswith('data: '):
                d=json.loads(line[6:])
                if kind=='text':out['answer']+=d
                if kind=='done':out.update(d)
    out['client_duration']=time.perf_counter()-start;return out
async def main():
    mode,config=sys.argv[1:3];cases=[json.loads(l) for l in (DATA/'cases_eval.jsonl').read_text(encoding='utf8').splitlines()]
    async with httpx.AsyncClient(base_url='http://localhost:8000',timeout=120) as c:
        if mode=='load':
            sem=asyncio.Semaphore(int(sys.argv[3]));steps=[x['steps'][0] for x in cases if x['category'] in ['rag','tools']]
            async def one(j):
                async with sem:
                    s=steps[j%len(steps)]
                    try:r=await message(c,s['user_id'],uuid.uuid4().hex,s['text'],config)
                    except Exception as e:r={'status':'error','error':type(e).__name__}
                    print(json.dumps(r,ensure_ascii=False),flush=True)
            await one(0);await asyncio.gather(*(one(j) for j in range(30)));return
        for repeat in range(2):
            for case in cases:
                if any(s['operation']!='message' for s in case['steps']):
                    print(json.dumps({'case':case['case_id'],'repeat':repeat,'status':'not_run','reason':'requires isolated state runner'}));continue
                prefix=uuid.uuid4().hex
                for s in case['steps']:
                    try:r=await message(c,s['user_id'],prefix+s['session'],s['text'],config)
                    except Exception as e:r={'status':'error','error':type(e).__name__}
                    print(json.dumps(dict(r,case=case['case_id'],repeat=repeat,expected=s),ensure_ascii=False),flush=True)
if __name__=='__main__':asyncio.run(main())
