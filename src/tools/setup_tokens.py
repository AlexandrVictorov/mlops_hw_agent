from pathlib import Path
import secrets
p=Path('.env')
lines=p.read_text(encoding='utf8').splitlines()
for key in ['INTERNAL_KEY','TOKEN_ALICE','TOKEN_ANTON','TOKEN_OLGA','TOKEN_BORIS']:
    found=False
    for i,line in enumerate(lines):
        if line.startswith(key+'='):
            found=True
            if not line.split('=',1)[1].strip(): lines[i]=key+'='+secrets.token_urlsafe(32)
    if not found: lines.append(key+'='+secrets.token_urlsafe(32))
p.write_text('\n'.join(lines)+'\n',encoding='utf8')
