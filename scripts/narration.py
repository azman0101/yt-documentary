"""Reproducible local narration; no paid services or voice cloning."""
import argparse
import hashlib
import html
import json
import re
import subprocess
import textwrap
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIGNAL_VERSION = 'trim-pad-v1'
QA_VERSION = 'fr-numbers-camelcase-ffmpeg-v3'

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

def extract(text):
    match = re.search(r'^## Pilote[^\n]*\n(.*?)(?=^## |\Z)', text, re.M | re.S)
    if not match:
        raise ValueError('Section Pilote absente')
    result = match[1].strip()
    if any(line.startswith(('#', '|', '**')) for line in result.splitlines()):
        raise ValueError('Instructions dans le texte de narration')
    return result + '\n'

def extract_voiceover(text):
    match = re.search(r'^## (?:Après le pilote\s*:\s*)?voix off proposée\s*\n(.*?)(?=^## |\Z)', text, re.M | re.S | re.I)
    if not match:
        raise ValueError('Section de voix off absente')
    result = match[1].strip()
    if any(line.startswith(('#', '|', '**')) for line in result.splitlines()):
        raise ValueError('Instructions présentes dans le texte de voix off')
    return result

def extract_documentary():
    conductor = (ROOT/'editorial/conducteur.md').read_text()
    sections = [('Ouverture', extract(conductor))]
    chapters = sorted((ROOT/'editorial').glob('chapitre-*.md'))
    if not chapters:
        raise ValueError('Aucun chapitre éditorial trouvé')
    for path in chapters:
        source = path.read_text()
        title = source.splitlines()[0].lstrip('# ').strip()
        sections.append((title, extract_voiceover(source)))
    return sections

def normalize(text, rules):
    changes = []
    for rule in rules:
        if not rule.get('enabled', True):
            continue
        pattern = r'\b' + re.escape(rule['term']) + r'\b'
        if rule.get('context') and not re.search(rule['context'], text):
            continue
        updated = re.sub(pattern, lambda _: rule['replacement'], text)
        if updated != text:
            changes.append(rule['term'])
        text = updated
    return text, changes

def generate_tts(model, text, cfg, max_tokens):
    """Dispatch to the API that matches the configured Qwen model family."""
    mode = cfg.get('mode', 'voice_design' if 'VoiceDesign' in cfg.get('model', '') else 'custom_voice')
    options = {'text': text, 'language': cfg.get('language', 'French'),
               'instruct': cfg['instruct'], 'temperature': cfg['temperature'],
               'max_tokens': max_tokens}
    if mode == 'voice_design':
        return list(model.generate_voice_design(**options))
    if mode == 'custom_voice':
        if not cfg.get('speaker'):
            raise ValueError('Le mode custom_voice exige un speaker')
        return list(model.generate_custom_voice(speaker=cfg['speaker'], **options))
    raise ValueError(f'Mode de synthèse inconnu : {mode}')

def subtitle_units(sentence, width=42, max_lines=2):
    words = sentence.split()
    result = []
    while words:
        part = []
        while words:
            candidate = ' '.join((*part, words[0]))
            if len(textwrap.wrap(candidate,width=width,break_long_words=False,break_on_hyphens=False)) > max_lines:
                break
            part.append(words.pop(0))
        if not part:
            raise ValueError(f'Mot trop long pour un sous-titre : {words[0]}')
        result.append(' '.join(part))
    return result

def segments(text, mode='sentence'):
    if mode == 'paragraph':
        return [s.strip() for s in text.split('\n\n') if s.strip()]
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text.strip()) if s.strip()]
    result = []
    for sentence in sentences:
        result.extend(subtitle_units(sentence))
    return result

def canonical(text):
    text = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', text)
    text = unicodedata.normalize('NFKC', text).lower().replace('’', "'")
    from num2words import num2words
    # French thousands separators, then integer expansion on both sides.
    text = re.sub(r'\b\d{1,3}(?:[. \u00a0]\d{3})+\b', lambda m: re.sub(r'\D','',m.group()), text)
    text = re.sub(r'\b\d+\b', lambda m: num2words(int(m.group()),lang='fr'), text)
    return ' '.join(re.findall(r'\w+', text))

def distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        next_row = [i]
        for j, y in enumerate(b, 1):
            next_row.append(min(next_row[-1]+1, row[j]+1, row[j-1]+(x != y)))
        row = next_row
    return row[-1]

def scores(expected, actual):
    a, b = canonical(expected), canonical(actual)
    return {'wer': distance(a.split(), b.split()) / max(1, len(a.split())),
            'cer': distance(a, b) / max(1, len(a))}

def run(command):
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout

def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    temp.replace(path)

def report(rows, out):
    cards = []
    for row in rows:
        key = row['key']
        cards.append(f'''<article id="s{row['index']}"><h2>{html.escape(row.get('chapter', 'Pilote'))} · segment {row['index']+1}</h2>
<audio controls src="{html.escape(row['audio'])}"></audio>
<div class="texts"><p>{html.escape(row['editorial'])}</p><p>{html.escape(row['tts'])}</p></div>
<pre>{html.escape(json.dumps(row.get('qa', {}), ensure_ascii=False, indent=2))}</pre>
<p>Termes à écouter : {html.escape(', '.join(row['sensitive']))}</p>
<label><input type="checkbox" data-key="{key}">Écoute humaine validée pour cette empreinte</label></article>''')
    page = '''<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Le prix d’un départ — contrôle narration</title><style>body{background:#101b2c;color:#eee;font:18px system-ui;max-width:1100px;margin:40px auto;padding:20px}article{border-top:2px solid #e8a24b;padding:24px 0}.texts{display:grid;grid-template-columns:1fr 1fr;gap:30px}audio{width:100%}pre{white-space:pre-wrap}button{padding:12px}</style>
<h1>Le prix d’un départ</h1><p>Voix synthétique • Travail interne • Une transcription correcte ne garantit pas la prononciation.</p>
<p>Gauche : éditorial. Droite : texte TTS. Validation conservée dans ce navigateur et exportable.</p>
<audio controls src="narration.wav"></audio><button id="export">Exporter les validations</button>''' + '\n'.join(cards) + '''
<script>document.querySelectorAll('[data-key]').forEach(x=>{x.checked=localStorage.getItem(x.dataset.key)==='yes';x.onchange=()=>localStorage.setItem(x.dataset.key,x.checked?'yes':'no')});document.querySelector('#export').onclick=()=>{const v={};document.querySelectorAll('[data-key]').forEach(x=>v[x.dataset.key]=x.checked);const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(v,null,2)],{type:'application/json'}));a.download='validations.json';a.click()};</script></html>'''
    (out/'listen.html').write_text(page)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['extract', 'generate'])
    parser.add_argument('--limit', type=int)
    parser.add_argument('--mode', choices=['sentence', 'paragraph'], default='sentence')
    parser.add_argument('--retries', type=int, default=1)
    parser.add_argument('--qa-model', default='small')
    parser.add_argument('--full-documentary', action='store_true', help='Générer le texte complet dans exports/documentaire-complet, sans remplacer le pilote.')
    parser.add_argument('--output-dir', type=Path, help='Dossier de sortie; disponible avec --full-documentary pour préserver un master existant.')
    args = parser.parse_args()
    if args.full_documentary:
        sections = extract_documentary()
        text = '\n\n'.join(body.strip() for _, body in sections).strip()+'\n'
        out = args.output_dir or Path('exports/documentaire-complet')
        out = out if out.is_absolute() else ROOT/out
        out.mkdir(parents=True, exist_ok=True)
        editorial_path = out/'documentaire.txt'
        digest_path = out/'documentaire.sha256'
        units = [(chapter, sentence) for chapter, body in sections for sentence in segments(body, args.mode)]
    else:
        if args.output_dir:
            parser.error('--output-dir exige --full-documentary')
        text = extract((ROOT/'editorial/conducteur.md').read_text())
        editorial_path = ROOT/'editorial/pilote.txt'
        digest_path = ROOT/'editorial/pilote.sha256'
        out = ROOT/'exports'
        units = [('Ouverture', sentence) for sentence in segments(text, args.mode)]
    editorial_path.write_text(text)
    digest_path.write_text(hashlib.sha256(text.encode()).hexdigest()+f'  {editorial_path.name}\n')
    if args.action == 'extract':
        if args.full_documentary:
            print(f'Texte complet extrait : {len(units)} segments, {len(text.split())} mots')
        return
    import numpy as np
    import soundfile as sf
    import mlx.core as mx
    from importlib.metadata import version
    from huggingface_hub import snapshot_download
    from mlx_audio.tts.utils import load_model
    from faster_whisper import WhisperModel
    cfg = json.loads((ROOT/'config/narration.json').read_text())
    rules = json.loads((ROOT/'config/pronunciation.json').read_text())['rules']
    cache = out/'segments'; cache.mkdir(parents=True, exist_ok=True)
    began = time.perf_counter()
    model_path = snapshot_download(cfg['model'], revision=cfg['revision'])
    download_seconds = time.perf_counter()-began
    began = time.perf_counter()
    model = load_model(model_path)
    load_seconds = time.perf_counter()-began
    # One model per process, sequential GPU baseline. ASR stays on CPU.
    asr = WhisperModel(args.qa_model, device='cpu', compute_type='int8')
    rows = []; hits = 0; generated_seconds = 0
    expected_units = units
    if args.limit is not None:
        units = units[:args.limit]
    for idx, (chapter, editorial) in enumerate(units):
        spoken, changed = normalize(editorial, rules)
        sensitive = [r['term'] for r in rules if re.search(r'\b'+re.escape(r['term'])+r'\b', editorial)]
        cap = min(2048, max(180, len(spoken)*5))
        selected = None
        for attempt in range(args.retries+1):
            params = {**cfg, 'seed':cfg['seed']+attempt, 'text':spoken, 'max_tokens':cap,
                      'signal_version':SIGNAL_VERSION, 'mlx_audio':version('mlx-audio'), 'mlx':version('mlx')}
            key = digest(params); wav = cache/f'{key}.flac'; metadata = cache/f'{key}.json'
            if wav.exists() and metadata.exists():
                row = json.loads(metadata.read_text()); hits += 1
            else:
                mx.random.seed(params['seed'])
                began = time.perf_counter()
                results = generate_tts(model, spoken, cfg, cap)
                mx.eval([r.audio for r in results])
                elapsed = time.perf_counter()-began; generated_seconds += elapsed
                sr = results[0].sample_rate
                raw = np.concatenate([np.asarray(r.audio).reshape(-1) for r in results])
                sf.write(cache/f'{key}.raw.flac', raw, sr)
                active = np.flatnonzero(np.abs(raw)>0.008)
                if len(active):
                    raw = raw[max(0,active[0]-int(.12*sr)):min(len(raw),active[-1]+int(.20*sr))]
                audio = np.pad(raw, (int(.12*sr),int(.24*sr)))
                sf.write(wav, audio, sr)
                row = {'key':key,'audio':f'segments/{key}.flac','duration':len(audio)/sr,
                       'generation_seconds':elapsed,'rtf':elapsed/(len(audio)/sr),'attempt':attempt,
                       'params':params,'peak_mlx_bytes':mx.get_peak_memory()}
                save(metadata, row)
            if not row.get('qa') or row['qa'].get('asr_model') != args.qa_model or row['qa'].get('version') != QA_VERSION:
                # Decode explicitly with FFmpeg: ASR ndarray input must be mono float32 at 16 kHz.
                pcm = subprocess.run(['ffmpeg','-v','error','-i',str(wav),'-f','f32le','-ac','1','-ar','16000','pipe:1'],check=True,capture_output=True).stdout
                asr_audio = np.frombuffer(pcm,dtype='<f4').copy()
                transcript, _ = asr.transcribe(asr_audio, language='fr', beam_size=5, word_timestamps=True, condition_on_previous_text=False)
                chunks = list(transcript)
                recognized = ' '.join(s.text.strip() for s in chunks)
                qa = scores(spoken, recognized)
                audio, sr = sf.read(wav)
                blocks = [np.max(np.abs(audio[i:i+int(.1*sr)])) for i in range(0,len(audio),int(.1*sr))]
                longest = current = 0
                for peak in blocks:
                    current = current+1 if peak < .008 else 0; longest = max(longest,current)
                alerts = []
                if qa['wer']>.25: alerts.append('transcription')
                if not 4 < len(spoken)/row['duration'] < 28: alerts.append('duration')
                if longest*.1 > 2: alerts.append('silence')
                if np.max(np.abs(audio)) >= .999: alerts.append('clipping')
                words = canonical(recognized).split()
                if any(words[i:i+3] == words[i+3:i+6] for i in range(len(words)-5)): alerts.append('repetition')
                qa.update(version=QA_VERSION, transcript=recognized, asr_model=args.qa_model, alerts=alerts,
                    max_silence_seconds=longest*.1, human_review='pending',
                    words=[{'word':w.word,'start':w.start,'end':w.end} for s in chunks for w in (s.words or [])])
                row['qa']=qa; save(metadata,row)
            row.update(index=idx, chapter=chapter, editorial=editorial, tts=spoken, changed=changed, sensitive=sensitive)
            selected = row
            if not row['qa']['alerts']: break
        rows.append(selected)
        save(out/'manifest.json', rows); report(rows,out)
        print(json.dumps({'segment':idx+1,'duration':selected['duration'],'qa':selected['qa']['alerts']},ensure_ascii=False),flush=True)
    audio_seconds=sum(r['duration'] for r in rows)
    selected_generation_seconds=sum(r.get('generation_seconds',0) for r in rows)
    peak_mlx_bytes=max((r.get('peak_mlx_bytes',0) for r in rows),default=0)
    save(out/'metrics.json', {'model':cfg,'download_seconds':download_seconds,'load_seconds':load_seconds,
        'generation_seconds_this_run':generated_seconds,
        'generation_seconds_selected_segments':selected_generation_seconds,
        'audio_seconds':audio_seconds,
        'real_time_factor':selected_generation_seconds/max(audio_seconds,0.001),
        'peak_mlx_bytes_max':peak_mlx_bytes,
        'cache_hits':hits,'segments':len(rows),'expected_segments':len(expected_units),
        'complete':len(rows)==len(expected_units),'cloud_cost':0,'electricity_cost':'not measured'})
    if any(r['qa']['alerts'] for r in rows):
        raise SystemExit('QA failures: inspect listen.html before assembly')
    if len(rows) != len(expected_units):
        raise SystemExit('Narration partielle : le manifeste est conservé pour reprise, aucun master complet n’a été assemblé.')
    (out/'concat.txt').write_text(''.join(f"file '{r['audio']}'\n" for r in rows))
    run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',str(out/'concat.txt'),'-c:a','flac',str(out/'narration-original.flac')])
    # Measured two-pass loudness, never speed up the voice to fit a timeline.
    proc = subprocess.run(['ffmpeg','-hide_banner','-i',str(out/'narration-original.flac'),'-af','loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json','-f','null','-'],capture_output=True,text=True,check=True)
    loud = json.JSONDecoder().raw_decode(proc.stderr[proc.stderr.rfind('{'):])[0]; save(out/'loudness.json',loud)
    filt = 'loudnorm=I=-16:TP=-1.5:LRA=11:linear=true:'+':'.join(f'{k}={loud[v]}' for k,v in [('measured_I','input_i'),('measured_TP','input_tp'),('measured_LRA','input_lra'),('measured_thresh','input_thresh'),('offset','target_offset')])
    run(['ffmpeg','-y','-v','error','-i',str(out/'narration-original.flac'),'-af',filt,'-ar','24000','-ac','1','-c:a','pcm_s16le',str(out/'narration.wav')])
    run(['ffmpeg','-y','-v','error','-i',str(out/'narration.wav'),'-c:a','flac',str(out/'narration.flac')])
    from artifact_integrity import write_receipt
    write_receipt(out,editorial_path)

if __name__ == '__main__':
    main()
