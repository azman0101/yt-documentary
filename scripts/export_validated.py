"""Copy only a fully human-approved, automatically passing narration."""
import argparse
import json
import shutil
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('validations',type=Path);a=p.parse_args()
out=Path('exports');rows=json.loads((out/'manifest.json').read_text());approved=json.loads(a.validations.read_text())
if not rows or any(approved.get(r['key']) is not True or r['qa']['alerts'] for r in rows):
    raise SystemExit('Tous les segments doivent passer QA et validation humaine pour leur empreinte actuelle.')
from artifact_integrity import verify_receipt
verify_receipt(out,Path('editorial/pilote.txt'))
shutil.copy2(out/'narration.flac',out/'narration-validated.flac')
print('Export validé créé ; aucune publication.')
