"""A/B/C voice test: one French excerpt, N engines, equal loudness, blind page, unblinded scoring.

  ab_test.py text                         write editorial/ab-extrait.txt (paragraphs 1 and 3 of the revised pilot)
  ab_test.py synth qwen|google|elevenlabs produce exports/ab/raw/<engine>__<voice>.<ext>
  ab_test.py prepare                      normalise raw files, build exports/ab/blind.html + key (kept apart)
  ab_test.py score results.json           join exported ratings with the key
"""
import argparse
import base64
import html
import json
import os
import random
import re
import statistics
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from narration import ROOT, run, save, generate_tts

AB = ROOT/'exports/ab'; RAW = AB/'raw'
PARAGRAPHS = (0, 2)  # 0-based: OneClickVisa/appât, Anthropic/prime/affectation
CRITERIA = {'naturel': 'Naturel de la voix', 'prosodie': 'Prosodie et rythme', 'accent': 'Absence d’accent étranger',
            'termes': 'Prononciation des termes (OneClickVisa, Anthropic, chiffres)', 'documentaire': 'Ton de documentaire'}

def excerpt(pilot):
    paragraphs = [p.strip() for p in pilot.split('\n\n') if p.strip()]
    return '\n\n'.join(paragraphs[i] for i in PARAGRAPHS) + '\n'

def excerpt_text():
    return excerpt((ROOT/'editorial/pilote.txt').read_text())

def pauses(stderr, minimum=0.25):
    found = [float(x) for x in re.findall(r'silence_duration: ([\d.]+)', stderr)]
    found = [d for d in found if d >= minimum]
    return {'count': len(found), 'longest': max(found, default=0.0), 'total': sum(found)}

def metrics(path, characters):
    duration = float(json.loads(run(['ffprobe', '-v', 'error', '-show_format', '-of', 'json', str(path)]))['format']['duration'])
    log = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(path), '-af', 'atrim=start=0.3,asetpts=N/SR/TB,areverse,atrim=start=0.3,asetpts=N/SR/TB,areverse,silencedetect=n=-40dB:d=0.25', '-f', 'null', '-'],
                         capture_output=True, text=True, check=True).stderr
    p = pauses(log)
    duration -= 0.6  # uniform edge padding added by normalise()
    active = max(0.1, duration - p['total'])
    return {'duration': round(duration, 2), 'chars_per_second_active': round(characters/active, 1),
            'pauses': p['count'], 'longest_pause': round(p['longest'], 2), 'pause_total': round(p['total'], 2)}

def normalise(src, dst):
    """Trim edge silence only (inner pauses are part of the performance), then two-pass -16 LUFS / -1.5 dBTP."""
    edge = 'silenceremove=start_periods=1:start_threshold=-50dB'
    trim = f'{edge},areverse,{edge},areverse'
    first = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(src), '-af', trim+',loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                           capture_output=True, text=True, check=True)
    loud = json.JSONDecoder().raw_decode(first.stderr[first.stderr.rfind('{'):])[0]
    measured = ':'.join(f'{k}={loud[v]}' for k, v in [('measured_I', 'input_i'), ('measured_TP', 'input_tp'), ('measured_LRA', 'input_lra'), ('measured_thresh', 'input_thresh'), ('offset', 'target_offset')])
    run(['ffmpeg', '-y', '-v', 'error', '-i', str(src), '-af', f'{trim},loudnorm=I=-16:TP=-1.5:LRA=11:linear=true:{measured},apad=pad_dur=0.3,adelay=300:all=1',
         '-ar', '24000', '-ac', '1', '-map_metadata', '-1', '-c:a', 'flac', str(dst)])
    return loud

def page(tracks, text):
    rows = []
    for label, path in tracks:
        sliders = ''.join(f'<label>{html.escape(t)} <input type="range" min="1" max="5" value="3" data-l="{label}" data-c="{c}"><output>3</output></label>' for c, t in CRITERIA.items())
        data = base64.b64encode(path.read_bytes()).decode()
        rows.append(f'<section><h2>Piste {label}</h2><audio controls src="data:audio/flac;base64,{data}"></audio>{sliders}'
                    f'<textarea data-l="{label}" data-c="notes" placeholder="Notes : accent, coupures, termes mal dits"></textarea></section>')
    ranking = ''.join(f'<label>Rang {i+1} <select data-rank="{i}">' + ''.join(f'<option>{l}</option>' for l, _ in tracks) + '</select></label>' for i in range(len(tracks)))
    script = '''const R={};document.querySelectorAll('input[type=range]').forEach(x=>{R[x.dataset.l]??={};R[x.dataset.l][x.dataset.c]=+x.value;x.oninput=()=>{x.nextElementSibling.value=x.value;R[x.dataset.l][x.dataset.c]=+x.value}});
document.querySelector('#export').onclick=()=>{document.querySelectorAll('textarea').forEach(t=>{R[t.dataset.l].notes=t.value});
const rank=[...document.querySelectorAll('select')].map(s=>s.value);const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify({ratings:R,ranking:rank},null,2)],{type:'application/json'}));a.download='ab-results.json';a.click()}'''
    return ('<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Test de voix — écoute aveugle</title>'
            '<style>body{background:#101b2c;color:#eee;font:18px system-ui;max-width:900px;margin:40px auto;padding:20px}section{border-top:2px solid #e8a24b;padding:20px 0}'
            'audio,textarea{width:100%}label{display:block;margin:8px 0}select{margin-left:8px}</style>'
            '<h1>Test de voix • écoute aveugle</h1><p>Même texte, même niveau sonore. Écouter au casque, deux fois, dans un ordre différent. Les pistes ne disent ni moteur ni voix.</p>'
            f'<blockquote>{html.escape(text).replace(chr(10), "<br>")}</blockquote>' + ''.join(rows) +
            f'<section><h2>Classement final</h2>{ranking}<p>Une piste inutilisable pour un documentaire doit être classée dernière, avec la raison en note.</p><button id="export">Exporter les résultats</button></section><script>{script}</script></html>')

def prepare():
    raw = sorted(p for p in RAW.glob('*__*') if p.suffix in {'.wav', '.flac', '.mp3'})
    if len(raw) < 2:
        raise SystemExit('Au moins deux pistes dans exports/ab/raw/ (nom : moteur__voix.ext).')
    text = excerpt_text(); AB.mkdir(parents=True, exist_ok=True)
    order = list(raw); random.SystemRandom().shuffle(order)
    key, tracks = {}, []
    for i, src in enumerate(order):
        label = chr(65+i); dst = AB/f'blind-{label}.flac'
        loud = normalise(src, dst)
        key[label] = {'source': src.name, 'engine': src.stem.split('__')[0], 'voice': src.stem.split('__', 1)[1],
                      'input_lufs': float(loud['input_i']), **metrics(dst, len(text))}
        tracks.append((label, dst))
    (AB/'blind.html').write_text(page(tracks, text)); save(AB/'blind.key.json', key)
    print(f'{len(tracks)} pistes. Page : {AB/"blind.html"}. Clé (ne pas ouvrir avant l’écoute) : {AB/"blind.key.json"}')

def score(path):
    key = json.loads((AB/'blind.key.json').read_text()); res = json.loads(path.read_text())
    print('engine/voice'.ljust(34), *[c.ljust(12) for c in CRITERIA], 'moyenne', 'rang', 'pauses  chars/s')
    for label, info in sorted(key.items(), key=lambda kv: res['ranking'].index(kv[0])):
        r = res['ratings'][label]; vals = [r[c] for c in CRITERIA]
        print(f"{info['engine']}/{info['voice']}".ljust(34), *[str(v).ljust(12) for v in vals], f'{statistics.mean(vals):.2f}   ', res['ranking'].index(label)+1,
              f"  {info['pauses']} (max {info['longest_pause']} s)  {info['chars_per_second_active']}")
        if r.get('notes'): print('   notes :', r['notes'])

def write_raw(name, data):
    RAW.mkdir(parents=True, exist_ok=True); (RAW/name).write_bytes(data)

def post(url, headers, body, timeout=120):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json', **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def synth_google(a, text):
    """Chirp 3 HD via the existing OIDC token (TOKEN, PROJECT). No price is hard-coded: give the rate you verified."""
    rate = float(os.environ.get('GOOGLE_RATE_USD_PER_M', 'nan')); budget = float(os.environ.get('MAX_COST_USD', '0'))
    estimate = len(text)*len(a.voice)*rate/1e6
    print(json.dumps({'characters': len(text), 'estimated_usd': estimate, 'voices': len(a.voice)}))
    if not a.voice or not estimate <= budget or not a.execute:
        raise SystemExit('Estimation affichée. Relancer avec --execute, GOOGLE_RATE_USD_PER_M (tarif vérifié) et MAX_COST_USD suffisant.')
    headers = {'Authorization': 'Bearer '+os.environ['TOKEN'], 'x-goog-user-project': os.environ['PROJECT']}
    for voice in a.voice:
        began = time.perf_counter()
        out = json.loads(post('https://texttospeech.googleapis.com/v1/text:synthesize', headers, {'input': {'text': text},
              'voice': {'languageCode': 'fr-FR', 'name': voice}, 'audioConfig': {'audioEncoding': 'LINEAR16', 'sampleRateHertz': 24000}}))
        write_raw(f'google__{voice}.wav', base64.b64decode(out['audioContent'], validate=True))
        print(voice, f'{time.perf_counter()-began:.1f} s')

def synth_elevenlabs(a, text):
    """Key from ELEVENLABS_API_KEY (environment only). --voice takes voice ids; add the name after a colon for the file label."""
    if not a.execute: raise SystemExit(f'{len(text)} caractères × {len(a.voice)} voix. Relancer avec --execute.')
    for entry in a.voice:
        voice_id, _, label = entry.partition(':')
        audio = post(f'https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128', {'xi-api-key': os.environ['ELEVENLABS_API_KEY']},
                     {'text': text, 'model_id': a.model or 'eleven_multilingual_v2', 'language_code': 'fr'})
        write_raw(f'elevenlabs__{label or voice_id}.mp3', audio)

def synth_qwen(a, text):
    import numpy as np
    import soundfile as sf
    import mlx.core as mx
    from huggingface_hub import snapshot_download
    from mlx_audio.tts.utils import load_model
    cfg = json.loads((ROOT/'config/narration.json').read_text())
    model = load_model(snapshot_download(a.model or cfg['model'], revision=None if a.model else cfg['revision']))
    mode = cfg.get('mode', 'voice_design' if 'VoiceDesign' in cfg.get('model', '') else 'custom_voice')
    if mode == 'voice_design' and a.voice:
        raise SystemExit('--voice sélectionne un speaker CustomVoice; VoiceDesign utilise la consigne de config/narration.json.')
    voices = [cfg.get('voice_label', 'A')] if mode == 'voice_design' else (a.voice or [cfg['speaker']])
    for voice in voices:
        mx.random.seed(cfg['seed'])
        selected_cfg = cfg if mode == 'voice_design' else {**cfg, 'speaker': voice}
        results = generate_tts(model, text, selected_cfg, 2048)
        mx.eval([r.audio for r in results])
        RAW.mkdir(parents=True, exist_ok=True)
        name = f'qwen__{voice}-{(a.model or cfg["model"]).split("/")[-1]}.flac'
        sf.write(RAW/name, np.concatenate([np.asarray(r.audio).reshape(-1) for r in results]), results[0].sample_rate)

def main():
    p = argparse.ArgumentParser(); sub = p.add_subparsers(dest='action', required=True)
    sub.add_parser('text'); sub.add_parser('prepare'); sc = sub.add_parser('score'); sc.add_argument('results', type=Path)
    sy = sub.add_parser('synth'); sy.add_argument('engine', choices=['qwen', 'google', 'elevenlabs'])
    sy.add_argument('--voice', action='append', default=[]); sy.add_argument('--model'); sy.add_argument('--execute', action='store_true')
    a = p.parse_args()
    if a.action == 'text':
        (ROOT/'editorial/ab-extrait.txt').write_text(excerpt_text()); print(excerpt_text())
    elif a.action == 'synth':
        text = excerpt_text()
        {'qwen': synth_qwen, 'google': synth_google, 'elevenlabs': synth_elevenlabs}[a.engine](a, text)
    elif a.action == 'prepare': prepare()
    else: score(a.results)

if __name__ == '__main__':
    main()
