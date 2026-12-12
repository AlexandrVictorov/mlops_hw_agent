import asyncio, json, os, sys, uuid
from pathlib import Path
import httpx
from mlops.experiment import message

async def main():
    config = sys.argv[1]
    cases = [json.loads(x) for x in (Path(__file__).resolve().parents[1]/'data'/'cases_custom.jsonl').read_text(encoding='utf8').splitlines()]
    async with httpx.AsyncClient(base_url='http://localhost:8000', timeout=120) as c:
        for repeat in range(2):
            for case in cases:
                prefix = 'custom-'+uuid.uuid4().hex
                keys = set()
                def emit(**kw):
                    print(json.dumps(dict(case=case['case_id'], config=config, repeat=repeat, **kw), ensure_ascii=False), flush=True)
                if case['fault']:
                    emit(status='not_run', reason='No controlled lost-write-response simulator; no ticket created')
                    continue
                try:
                    for n,s in enumerate(case['steps']):
                        u=s['user_id']; h={'Authorization':'Bearer '+os.environ['TOKEN_'+u.upper()]}
                        try:
                            if s['operation']=='message':
                                r=await message(c,u,prefix+s['session'],s['text'],config)
                            else:
                                key=prefix+'-'+s['memory_key']; keys.add((u,key))
                                # Preserve a meaningful semantic key while making it unique per attempt.
                                res=await c.post('/memory',headers=h,json={'key':key,'value':s.get('value',''),'deleted':s['operation']=='delete_memory'})
                                res.raise_for_status(); r={'status':'completed','memory_result':res.json()}
                            emit(step=n,expected=s,result=r)
                        except Exception as e:
                            emit(step=n,expected=s,result={'status':'error','error':type(e).__name__})
                finally:
                    for u,key in keys:
                        try:
                            r=await c.post('/memory',headers={'Authorization':'Bearer '+os.environ['TOKEN_'+u.upper()]},json={'key':key,'deleted':True}); r.raise_for_status()
                        except Exception as e: emit(status='cleanup_error',error=type(e).__name__)
if __name__=='__main__': asyncio.run(main())
