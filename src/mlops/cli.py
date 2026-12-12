import os,sys,json,uuid,httpx

def main():
    user=os.getenv('CLI_USER','alice');token=os.environ['TOKEN_'+user.upper()];base=os.getenv('AGENT_URL','http://agent:8000');session=os.getenv('SESSION','cli')
    with httpx.Client(base_url=base,headers={'Authorization':'Bearer '+token},timeout=120) as c:
        while True:
            try:q=input('> ')
            except EOFError:break
            if q=='/quit':break
            if q.startswith('/confirm '):print(c.post('/confirm',json={'session':session,'proposal_id':q.split()[1],'idempotency_key':uuid.uuid4().hex}).text);continue
            if q=='/proposal':print(c.get('/proposal/'+session).text);continue
            with c.stream('POST','/message',json={'text':q,'session':session}) as r:
                for line in r.iter_lines():print(line)
if __name__=='__main__':main()
