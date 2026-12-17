"""Deterministic original graphics. Timings follow actual narration segments."""
import argparse
import json
import subprocess
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from narration import ROOT

OUT=ROOT/'exports'
FONT=next((str(p) for p in (Path('/System/Library/Fonts/Supplemental/Arial.ttf'), Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')) if p.is_file()), None)
BOLD=next((str(p) for p in (Path('/System/Library/Fonts/Supplemental/Arial Bold.ttf'), Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')) if p.is_file()), None)
BG='#101b2c'; WHITE='#f2f0e9'; ORANGE='#f1a64a'; MUTED='#9aabc0'
def font(n,bold=False):
    path=BOLD if bold else FONT
    if path is None: raise SystemExit('Police manquante : installer Arial sur macOS ou fonts-dejavu-core sur Linux.')
    return ImageFont.truetype(path,n)
def stamp(t):
    ms=round(t*1000); return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
def caption(text):
    lines=textwrap.wrap(text,width=42,break_long_words=False,break_on_hyphens=False)
    if len(lines)>2:
        raise SystemExit(f'Sous-titre de plus de deux lignes après découpage : {text}')
    return '\n'.join(lines)
def source_for(text):
    low=text.lower()
    if 'reuters' in low:
        return 'Démenti de Skala rapporté par Reuters'
    if 'skala' in low:
        return 'Attribution : Anthropic / OpenAI • périmètres distincts'
    if 'source principale' in low or 'partie concernée' in low:
        return 'Transparence : Anthropic, source principale et partie concernée'
    if any(term in low for term in ('13 507','treize mille','cadenas','solde','oneclickvisa','écran','application')):
        return 'Sources : Anthropic / INPACT • 15 décembre 2026'
    if any(term in low for term in ('publicité','contacts','passeports','robot','recruteur')):
        return 'Source : Anthropic • rapport du 15 décembre 2026'
    if any(term in low for term in ('annonces','combats','prime','armée russe')):
        return 'Source : Anthropic • annonces et modèles financiers'
    if any(term in low for term in ('claude','anthropic')):
        return 'Source : Anthropic • usage de Claude'
    return 'Question de la rédaction • voir les références du dossier'
def image_card(row, i, total):
    im=Image.new('RGB',(1920,1080),BG); d=ImageDraw.Draw(im)
    d.text((100,65),'LE PRIX D’UN DÉPART',font=font(30,True),fill=WHITE)
    d.text((1320,70),'PILOTE • VOIX SYNTHÉTIQUE',font=font(24),fill=MUTED)
    d.line((100,130,1820,130),fill=ORANGE,width=3)
    text=row['editorial']; low=text.lower()
    if i < 5 or i==total-1:
        d.rounded_rectangle((1230,200,1630,730),radius=40,fill='#1d3049',outline=MUTED,width=3)
        d.text((1280,260),'RECONSTITUTION',font=font(23),fill=ORANGE)
        d.text((1270,390),'13 507 $',font=font(60,True),fill=WHITE)
        d.arc((1380,495,1480,600),180,360,fill=ORANGE,width=8)
        d.rounded_rectangle((1365,545,1495,635),radius=14,fill=ORANGE)
        title='Un solde affiché.\nUne promesse à vérifier.'
    elif 'in pact' in low or 'inpact' in low or 'accords' in low or 'bancaires' in low:
        title='Que signe le candidat ?'
        for k in range(3):
            x=1240+k*35; y=245+k*35
            d.rectangle((x,y,x+330,y+360),fill='#1d3049',outline=MUTED,width=2)
        for k in range(5): d.line((1340,380+k*42,1570,380+k*42),fill=MUTED,width=4)
        d.text((1260,735),'ILLUSTRATION',font=font(24),fill=ORANGE)
    elif 'combat' in low or 'travail' in low or 'annonces' in low:
        title='L’emploi annoncé.\nL’engagement prévu.'
        d.text((1170,310),'ANNONCE',font=font(30,True),fill=MUTED)
        d.text((1170,370),'Travail hors combat',font=font(36),fill=WHITE)
        d.line((1170,450,1630,450),fill=ORANGE,width=4)
        d.text((1170,510),'DOCUMENTS RAPPORTÉS',font=font(27,True),fill=MUTED)
        d.text((1170,570),'Engagement au combat',font=font(36),fill=WHITE)
    else:
        title='Suivre les documents.\nIdentifier les limites.'
        for k,label in enumerate(['APPLICATION','DOCUMENTS','COMPTE À OUVRIR']):
            y=270+k*155
            d.ellipse((1180,y,1204,y+24),fill=ORANGE)
            if k<2:d.line((1192,y+24,1192,y+155),fill=ORANGE,width=3)
            d.text((1240,y-8),label,font=font(30,True),fill=WHITE)
    d.multiline_text((100,300),title,font=font(56,True),fill=WHITE,spacing=18)
    d.text((100,610),'QUE POUVAIT-ON VÉRIFIER\nAVANT DE PARTIR ?',font=font(31),fill=ORANGE,spacing=10)
    source=source_for(text)
    d.text((100,785),source,font=font(25),fill=MUTED)
    d.rectangle((0,850,1920,1080),fill='#08101d')
    lines=textwrap.wrap(text, width=88)
    for k,line in enumerate(lines):
        d.text((960,880+k*48),line,anchor='mt',font=font(36),fill=WHITE)
    d.rectangle((100,1050,100+int(1720*(i+1)/total),1056),fill=ORANGE)
    return im

def validate_manifest(rows, editorial_text):
    if not isinstance(rows,list) or not rows:
        raise SystemExit('Manifeste vide ou invalide : générer la narration complète.')
    try:
        actual=' '.join(' '.join(r['editorial'].split()) for r in rows)
        expected=' '.join(editorial_text.split())
        if actual != expected:
            raise SystemExit('Narration partielle ou texte modifié : générer le pilote complet avant montage.')
        if any(not isinstance(r['duration'],(int,float)) or not 0 < r['duration'] < 600 for r in rows):
            raise SystemExit('Durée de segment invalide.')
        if any(r['qa']['alerts'] for r in rows):
            raise SystemExit('Alertes QA persistantes : contrôler les segments avant montage.')
    except (KeyError,TypeError) as exc:
        raise SystemExit('Manifeste incomplet : régénérer le rapport de narration.') from exc

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--silent',action='store_true'); args=parser.parse_args()
    if args.silent:
        from narration import segments
        texts=segments((ROOT/'editorial/pilote.txt').read_text())
        total=sum(len(t) for t in texts)
        rows=[{'editorial':t,'duration':86*len(t)/total,'qa':{'alerts':[]}} for t in texts]
    else:
        missing=[name for name in ('manifest.json','narration.wav') if not (OUT/name).is_file()]
        if missing:
            raise SystemExit('Narration absente ou incomplète ('+', '.join(missing)+'). Générer la narration avec uv run python scripts/narration.py generate ; pour une maquette muette, utiliser --silent.')
        rows=json.loads((OUT/'manifest.json').read_text())
        validate_manifest(rows,(ROOT/'editorial/pilote.txt').read_text())
        from artifact_integrity import verify_receipt
        verify_receipt(OUT,ROOT/'editorial/pilote.txt')
        probe=json.loads(subprocess.run(['ffprobe','-v','error','-show_format','-of','json',str(OUT/'narration.wav')],check=True,capture_output=True,text=True).stdout)
        if abs(float(probe['format']['duration'])-sum(r['duration'] for r in rows)) > .1:
            raise SystemExit('La durée de la piste ne correspond pas au manifeste : reconstruire la narration.')
    if any(r['qa']['alerts'] for r in rows): raise SystemExit('QA failures block render')
    if not args.silent and not (OUT/'narration.wav').exists(): raise SystemExit('Narration missing')
    frames=OUT/'frames'; frames.mkdir(parents=True, exist_ok=True)
    clips=[]; srt=[]; t=0
    for i,row in enumerate(rows):
        im=image_card(row,i,len(rows))
        if args.silent:
            d=ImageDraw.Draw(im); d.rectangle((1250,50,1900,115),fill=BG); d.text((1270,70),'MAQUETTE MUETTE • NON VALIDÉE',font=font(24),fill=ORANGE)
        im.save(frames/f'{i:02}.png')
        clips += [f"file 'frames/{i:02}.png'",f"duration {row['duration']:.6f}"]
        srt += [str(i+1),f"{stamp(t)} --> {stamp(t+row['duration'])}",caption(row['editorial']),'']
        t+=row['duration']
    credits=Image.new('RGB',(1920,1080),BG); d=ImageDraw.Draw(credits)
    d.text((100,180),'LE PRIX D’UN DÉPART',font=font(70,True),fill=WHITE)
    d.multiline_text((100,350),'Pilote de travail • Voix synthétique Qwen3-TTS\nGraphiques originaux • Reconstitution signalée\nSources : Anthropic • OpenAI • INPACT • Reuters\nLes observations des plateformes restent attribuées.\nPièces originales et droits à vérifier avant diffusion.',font=font(36),fill=MUTED,spacing=24)
    if args.silent:
        d.rectangle((80,330,1850,420),fill=BG); d.text((100,350),'MAQUETTE MUETTE • Narration Qwen non générée',font=font(36),fill=ORANGE)
    credits.save(frames/'credits.png'); clips += ["file 'frames/credits.png'",'duration 4',"file 'frames/credits.png'"]
    (OUT/'video-concat.txt').write_text('\n'.join(clips)+'\n')
    (OUT/'pilote.srt').write_text('\n'.join(srt))
    destination=OUT/('pilote-muet.mp4' if args.silent else 'pilote.mp4')
    cards=OUT/'cards-only.mp4'
    subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',str(OUT/'video-concat.txt'),'-r','25','-c:v','libx264','-preset','fast','-crf','20','-pix_fmt','yuv420p','-an',str(cards)],check=True)
    audio_input=['-f','lavfi','-i','anullsrc=r=24000:cl=mono'] if args.silent else ['-i',str(OUT/'narration.wav')]
    if not args.silent and (OUT/'opening-3d/opening.mp4').is_file():
        graph='[0:v]setpts=PTS-STARTPTS[opening];[1:v]trim=start=5,setpts=PTS-STARTPTS[tail];[opening][tail]concat=n=2:v=1:a=0[v]'
        inputs=['-i',str(OUT/'opening-3d/opening.mp4'),'-i',str(cards),*audio_input,'-i',str(OUT/'pilote.srt')]
        mapping=['-filter_complex',graph,'-map','[v]','-map','2:a','-map','3:s']
    else:
        inputs=['-i',str(cards),*audio_input,'-i',str(OUT/'pilote.srt')]
        mapping=['-map','0:v','-map','1:a','-map','2:s']
    subprocess.run(['ffmpeg','-y','-v','error',*inputs,*mapping,'-af','volume=-0.5dB,apad=pad_dur=4','-t',str(t+4),'-r','25','-c:v','libx264','-preset','fast','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-c:s','mov_text','-metadata:s:s:0','language=fra','-movflags','+faststart',str(destination)],check=True)
    probe=subprocess.run(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(destination)],capture_output=True,text=True,check=True)
    (OUT/'ffprobe.json').write_text(probe.stdout)
    data=json.loads(probe.stdout); v=next(s for s in data['streams'] if s['codec_type']=='video')
    assert (v['width'],v['height'],v['r_frame_rate'])==(1920,1080,'25/1')
    assert abs(float(data['format']['duration'])-(t+4))<.2
    print(f'Pilote 1080p25 : {t+4:.2f} secondes')
if __name__=='__main__':main()
