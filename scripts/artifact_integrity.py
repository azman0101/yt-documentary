"""Bind assembled audio to the exact narration manifest and editorial text."""
import hashlib
import json
from pathlib import Path

def sha256(path):
    with Path(path).open('rb') as handle:
        return hashlib.file_digest(handle,'sha256').hexdigest()

def write_receipt(out, editorial):
    data={'manifest_sha256':sha256(out/'manifest.json'),
          'wav_sha256':sha256(out/'narration.wav'),
          'flac_sha256':sha256(out/'narration.flac'),
          'editorial_sha256':sha256(editorial)}
    path=out/'assembly.json';temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(data,indent=2)+'\n');temp.replace(path)

def verify_receipt(out, editorial):
    try:
        receipt=json.loads((out/'assembly.json').read_text())
        files={'manifest_sha256':out/'manifest.json','wav_sha256':out/'narration.wav',
               'flac_sha256':out/'narration.flac','editorial_sha256':editorial}
        if any(receipt.get(key)!=sha256(path) for key,path in files.items()):
            raise ValueError('empreintes différentes')
    except (OSError,ValueError,TypeError) as exc:
        raise SystemExit('Assemblage absent ou périmé : reconstruire la narration avant export ou rendu.') from exc
