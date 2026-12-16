"""One bounded Neural2 request; token supplied by OIDC, never logged."""
import argparse
import base64
import json
import os
import time
import urllib.request
from pathlib import Path
p=argparse.ArgumentParser(); p.add_argument('--execute',action='store_true'); a=p.parse_args()
text=Path('editorial/pilote.txt').read_text(); count=len(text)
# Published price checked 2026-12-16; excludes free tier and ancillary services.
estimate=count*16/1_000_000
print(json.dumps({'characters':count,'estimated_usd_no_free_tier':estimate,'rate_date':'2026-12-16'}))
if not a.execute: raise SystemExit(0)
if os.environ.get('QUOTA_VERIFIED')!='true': raise SystemExit('Quota verification required')
if estimate>float(os.environ.get('MAX_COST_USD','0')): raise SystemExit('Budget insufficient')
if len(text.encode())>5000: raise SystemExit('Request too large')
headers={'Authorization':'Bearer '+os.environ['TOKEN'],'x-goog-user-project':os.environ['PROJECT'],'Content-Type':'application/json'}
def request(path,data=None):
    req=urllib.request.Request('https://texttospeech.googleapis.com/v1/'+path,headers=headers,data=None if data is None else json.dumps(data).encode())
    with urllib.request.urlopen(req,timeout=60) as r:return json.load(r)
voice='fr-FR-Neural2-B'
if voice not in {v['name'] for v in request('voices?languageCode=fr-FR')['voices']}:raise SystemExit('Voice unavailable')
start=time.perf_counter()
response=request('text:synthesize',{'input':{'text':text},'voice':{'languageCode':'fr-FR','name':voice},'audioConfig':{'audioEncoding':'LINEAR16','sampleRateHertz':24000}})
out=Path('exports/google');out.mkdir(parents=True,exist_ok=True)
(out/'narration.wav').write_bytes(base64.b64decode(response['audioContent'],validate=True))
(out/'metrics.json').write_text(json.dumps({'voice':voice,'request_seconds':time.perf_counter()-start,'characters':count,'estimated_usd':estimate,'actual_billed_usd':None},indent=2))
