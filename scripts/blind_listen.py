"""Build a portable blind review page; all media embedded, mapping kept separate."""
import argparse
import base64
import html
import json
import random
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('audio',nargs='+',type=Path);p.add_argument('--out',type=Path,default=Path('exports/blind.html'));a=p.parse_args()
items=list(a.audio);random.SystemRandom().shuffle(items)
parts=['<!doctype html><meta charset="utf-8"><title>Écoute aveugle</title><style>body{font:20px system-ui;max-width:900px;margin:50px auto}audio{width:100%}textarea{width:100%;height:100px}</style><h1>Écoute aveugle</h1><p>Évaluer intelligibilité, régularité, naturel et termes sensibles. Un seul candidat ne permet aucune comparaison.</p>'];mapping={}
for i,path in enumerate(items):
    label=chr(65+i);mapping[label]=path.name
    mime='audio/flac' if path.suffix=='.flac' else 'audio/wav'
    parts.append(f'<h2>Piste {label}</h2><audio controls src="data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"></audio><textarea aria-label="Notes {label}" placeholder="Notes d’écoute"></textarea>')
a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text('\n'.join(parts));a.out.with_suffix('.key.json').write_text(json.dumps(mapping,indent=2))
