"""Render the complete narrated documentary as a sourced 1080p25 visual master.

Visuals are original editorial graphics, not evidence footage. The renderer keeps
chapter source references labelled as such and preserves explicit reconstruction
and editorial-reserve notes from the storyboard.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import math
import re
import subprocess
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXPORT = ROOT / 'exports' / 'documentaire-complet'
W, H = 1920, 1080
FPS = 25
VISUAL_VERSION = '4'
BG = '#0b111a'
PANEL = '#111d2a'
PANEL_2 = '#182637'
WHITE = '#f1f3f5'
MUTED = '#9babbc'
BLUE = '#78a9d2'
AMBER = '#e6a14a'
RED = '#ba5d56'
FONT_CANDIDATES = (
    Path('/System/Library/Fonts/Supplemental/Arial.ttf'),
    Path('/Library/Fonts/Arial.ttf'),
    Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),
)
BOLD_CANDIDATES = (
    Path('/System/Library/Fonts/Supplemental/Arial Bold.ttf'),
    Path('/Library/Fonts/Arial Bold.ttf'),
    Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = BOLD_CANDIDATES if bold else FONT_CANDIDATES
    path = next((p for p in candidates if p.is_file()), None)
    if path is None:
        raise SystemExit('Arial ou DejaVu Sans est nécessaire pour le rendu documentaire.')
    return ImageFont.truetype(str(path), size)


def run(command: list[str], **kwargs) -> subprocess.CompletedProcess:
    return subprocess.run(command, check=True, **kwargs)


def stamp(seconds: float) -> str:
    ms = max(0, round(seconds * 1000))
    return f'{ms // 3_600_000:02}:{ms // 60_000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}'


def quantized_durations(durations: list[float], fps: int) -> tuple[list[float], list[float]]:
    """Quantize cuts cumulatively so rounding never drifts across the film."""
    frame_cursor = 0
    seconds_cursor = 0.0
    rendered = []
    errors = []
    for duration in durations:
        seconds_cursor += duration
        target_frame = round(seconds_cursor * fps)
        rendered.append((target_frame - frame_cursor) / fps)
        frame_cursor = target_frame
        errors.append(abs(frame_cursor / fps - seconds_cursor))
    return rendered, errors


def text_words(text: str) -> list[str]:
    return re.findall(r"[\wÀ-ÿ]+(?:['’][\wÀ-ÿ]+)*|[^\w\s]", text, re.UNICODE)


def wrap_caption(text: str, width: int = 42) -> list[str]:
    words = text.split()
    lines: list[str] = []
    line = ''
    for word in words:
        if len(word) > width:
            pieces = textwrap.wrap(word, width=width, break_long_words=True, break_on_hyphens=False)
        else:
            pieces = [word]
        for piece in pieces:
            candidate = f'{line} {piece}'.strip()
            if len(candidate) > width and line:
                lines.append(line)
                line = piece
            else:
                line = candidate
    if line:
        lines.append(line)
    if len(lines) > 2:
        raise ValueError(f'Sous-titre dépasse deux lignes : {text!r}')
    return lines


def caption_ranges(editorial: str, words: list[dict], duration: float) -> list[tuple[float, float, str]]:
    """Split the approved editorial wording and anchor it to Whisper word timing."""
    source_words = re.findall(r"[\wÀ-ÿ]+(?:['’][\wÀ-ÿ]+)*", editorial, re.UNICODE)
    if not source_words:
        return []
    if not words:
        words = [{'start': 0.0, 'end': duration}]
    word_rows = []
    for row in words:
        token = re.findall(r"[\wÀ-ÿ]+(?:['’][\wÀ-ÿ]+)*", row.get('word', ''), re.UNICODE)
        word_rows.extend([row] * max(1, len(token)))
    # Whisper tokenization differs for numbers and contractions. Preserve the exact
    # editorial script, distributing its words over the measured aligned intervals.
    groups: list[tuple[int, int]] = []
    start = 0
    for i in range(len(source_words)):
        candidate = ' '.join(source_words[start:i + 1])
        if len(candidate) > 72 and i > start:
            groups.append((start, i))
            start = i
    if start < len(source_words):
        groups.append((start, len(source_words)))
    # Prefer sentence stops when a short sentence fits as one readable caption.
    captions: list[tuple[int, int, str]] = []
    matches = list(re.finditer(r"[\wÀ-ÿ]+(?:['’][\wÀ-ÿ]+)*", editorial, re.UNICODE))
    cursor = 0
    while cursor < len(source_words):
        end = cursor
        while end < len(source_words):
            candidate = ' '.join(source_words[cursor:end + 1])
            try:
                wrap_caption(candidate, width=34)
            except ValueError:
                break
            end += 1
            punctuation_end = len(editorial) if end == len(matches) else matches[end].start()
            punctuation = editorial[matches[end - 1].end():punctuation_end]
            if any(mark in punctuation for mark in '.?!…') and len(candidate) >= 18:
                break
        if end == cursor:
            end = cursor + 1
        # Reconstruct text with source punctuation from its character span.
        lo = matches[cursor].start()
        hi = matches[end - 1].end()
        if end == len(matches):
            hi = len(editorial.rstrip())
        else:
            punctuation = editorial[hi:matches[end].start()]
            if punctuation.strip() in ('.', ',', ';', ':', '?', '!', '…'):
                hi += len(punctuation)
        captions.append((cursor, end, editorial[lo:hi].strip()))
        cursor = end
    out = []
    n_words = len(source_words)
    n_aligned = len(word_rows)
    last_end = 0.0
    for lo, hi, caption in captions:
        a = min(n_aligned - 1, math.floor(lo * n_aligned / n_words))
        b = min(n_aligned - 1, max(a, math.ceil(hi * n_aligned / n_words) - 1))
        t0 = max(0.0, float(word_rows[a].get('start', 0)))
        t1 = min(duration, float(word_rows[b].get('end', duration)))
        if t1 <= t0:
            t0 = duration * lo / n_words
            t1 = duration * hi / n_words
        t0 = max(t0, last_end + (.02 if out else 0))
        t0 = min(t0, max(0.0, duration - .25))
        t1 = min(duration, max(t0 + .25, t1))
        out.append((t0, t1, caption))
        last_end = out[-1][1]
    return out


def validate(export: Path) -> tuple[list[dict], dict, dict]:
    manifest_path = export / 'manifest.json'
    metrics_path = export / 'metrics.json'
    rows = json.loads(manifest_path.read_text())
    metrics = json.loads(metrics_path.read_text())
    scenes = json.loads((export / 'scenes.json').read_text())
    editorial = export / 'documentaire.txt'
    if not metrics.get('complete') or not rows or len(rows) != metrics.get('expected_segments'):
        raise SystemExit('Le manifeste de narration complet est requis.')
    if any(row.get('qa', {}).get('alerts') for row in rows):
        raise SystemExit('Des alertes QA sont présentes dans le manifeste audio.')
    spoken = ' '.join(' '.join(row['editorial'].split()) for row in rows)
    if spoken != ' '.join(editorial.read_text().split()):
        raise SystemExit('Le manifeste audio ne correspond pas au conducteur éditorial complet.')
    if scenes.get('segments') != len(rows) or len(scenes.get('entries', [])) != len(rows):
        raise SystemExit('Le storyboard ne couvre pas tous les segments audio.')
    for row in rows:
        audio = export / row['audio']
        if not audio.is_file():
            raise SystemExit(f'Segment audio absent : {audio}')
    if not (export / 'narration.flac').is_file():
        raise SystemExit('Master FLAC de narration absent.')
    from artifact_integrity import verify_receipt
    verify_receipt(export, editorial)
    if abs(sum(float(row['duration']) for row in rows) - float(metrics['audio_seconds'])) > .1:
        raise SystemExit('Durée cumulée différente du reçu audio.')
    return rows, scenes, metrics


def background(chapter: int) -> Image.Image:
    palettes = [(13, 23, 35), (13, 22, 32), (12, 21, 33), (13, 23, 35),
                (11, 24, 37), (15, 23, 34), (11, 21, 32), (18, 22, 29),
                (11, 23, 33), (13, 21, 31), (17, 22, 29), (12, 20, 29)]
    base = palettes[chapter % len(palettes)]
    im = Image.new('RGB', (W, H), base).convert('RGBA')
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((760, -500, 2350, 1050), fill=(24, 46, 68, 80))
    glow = glow.filter(ImageFilter.GaussianBlur(130))
    im.alpha_composite(glow)
    d = ImageDraw.Draw(im, 'RGBA')
    for x in range(0, W, 64):
        d.line((x, 0, x, H), fill='#152330', width=1)
    for y in range(0, H, 64):
        d.line((0, y, W, y), fill='#152330', width=1)
    d.polygon([(0, 760), (730, 640), (930, 1080), (0, 1080)], fill=(2, 8, 14, 85))
    d.line((80, 152, 1840, 152), fill=(230, 161, 74, 175), width=2)
    return im


def draw_phone(d: ImageDraw.ImageDraw, x: int, y: int, chapter: int, cue: str, entry: dict) -> None:
    # A machined, dimensional device with clearly redrawn interface elements.
    layer = Image.new('RGBA', (560, 680), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    shadow = Image.new('RGBA', (560, 680), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle((47, 42, 512, 648), radius=52, fill=(0, 0, 0, 155))
    shadow = shadow.filter(ImageFilter.GaussianBlur(24))
    layer.alpha_composite(shadow)
    px, py = 40, 25
    ld.rounded_rectangle((px, py, px + 450, py + 625), radius=52, fill='#28384a', outline='#74869a', width=4)
    ld.rounded_rectangle((px + 17, py + 18, px + 433, py + 607), radius=38, fill='#0b131e', outline='#34485e', width=2)
    ld.rounded_rectangle((px + 155, py + 30, px + 295, py + 48), radius=9, fill='#526273')
    ld.text((px + 45, py + 84), 'RECONSTITUTION', font=font(18, True), fill=AMBER)
    ld.text((px + 45, py + 134), 'PORTAIL DE VOYAGE', font=font(20, True), fill=MUTED)
    ld.rounded_rectangle((px + 38, py + 186, px + 375, py + 312), radius=15, fill='#17283a', outline='#536d85', width=2)
    ld.text((px + 58, py + 209), 'SOLDE AFFICHÉ', font=font(17, True), fill=MUTED)
    ld.text((px + 58, py + 248), '13 507 $', font=font(38, True), fill=WHITE)
    ld.rounded_rectangle((px + 38, py + 342, px + 375, py + 405), radius=12, fill='#263444', outline='#a16f34', width=2)
    ld.text((px + 58, py + 361), 'CONDITION À VÉRIFIER', font=font(17, True), fill=AMBER)
    ld.text((px + 44, py + 445), 'Aucune preuve de paiement', font=font(17), fill=MUTED)
    ld.text((px + 44, py + 473), 'n’est déduite de l’écran.', font=font(17), fill=MUTED)
    ld.rounded_rectangle((px + 167, py + 568, px + 285, py + 578), radius=5, fill='#526273')
    layer = layer.resize((420, 510), Image.Resampling.LANCZOS)
    d._image.alpha_composite(layer, (x, y))


def visual_kind(chapter: int, text: str) -> str:
    cue = re.sub(r'^\s*\d+\s*[·.)-]\s*', '', text.casefold().replace("'", '’'))
    if any(word in cue for word in ('carte', 'repère géographique')) and any(word in cue for word in ('zimbabwe', 'russie')):
        return 'regional'
    if any(word in cue for word in ('téléphone', 'solde affiché', 'solde et cadenas')):
        return 'phone'
    if any(word in cue for word in ('application', 'permissions', 'interface', 'reconstitution')):
        return 'app'
    if any(word in cue for word in ('modèles de pages', 'captures publiées', 'fac-similés', 'comparaison de titres', 'faux articles')):
        return 'media'
    if any(word in cue for word in ('trois colonnes distinctes', 'évaluation anthropic', 'observations openai')):
        return 'sources'
    if any(word in cue for word in ('réponse de skala', 'démenti', 'réponse publiée')):
        return 'response'
    if any(word in cue for word in ('promesse au candidat', 'montants prévus', 'paiement confirmé', 'virement bancaire', 'flux financiers', 'prime', 'dernière colonne étiquetée', 'pas zéro')):
        return 'flows'
    if any(word in cue for word in ('chronologie', 'frise', 'dates', 'date d’enregistrement', 'date du reportage', 'échelle de temps', 'barre s’interrompt')):
        return 'timeline'
    if any(word in cue for word in ('funnel', 'pipeline', 'dossiers', 'passeports', 'contacts enregistrés', 'dénominateurs', 'cinq unités', 'installations séparés')):
        return 'funnel'
    if any(word in cue for word in ('canaux abstraits', 'convergent vers un registre')):
        return 'network'
    if any(word in cue for word in ('chaîne d’outils', 'modèle n’est jamais', 'crm, messagerie', 'tableur', 'intelligence artificielle')):
        return 'ai'
    if any(word in cue for word in ('inconnu', 'non établi', 'limite', 'réserve', 'aucune photographie', 'pas de photographie', 'pas de musique', 'sans musique', 'aucun visage')):
        return 'limits'
    if any(word in cue for word in ('documents', 'annonce', 'contrat', 'pièce', 'signature')):
        return 'documents'
    if any(word in cue for word in ('diagramme des acteurs', 'nœuds de graphe', 'graphe', 'liens sourcés', 'traits pleins', 'pointillés pour')):
        return 'network'
    if any(word in cue for word in ('relocare', 'oneclickvisa', 'fenêtres', 'interfaces', 'applications observées', 'publications')):
        return 'media'
    if any(word in cue for word in ('ressources d’aide', 'sources, dates', 'carton constant', 'dates et attributions', 'chiffres openai', 'chaque chiffre')):
        return 'sources'
    return {
        0: 'phone', 1: 'records', 2: 'regional', 3: 'recruitment', 4: 'app',
        5: 'timeline', 6: 'sources', 7: 'ai', 8: 'flows', 9: 'timeline',
        10: 'media', 11: 'limits',
    }.get(chapter, 'documents')


def draw_visual(d: ImageDraw.ImageDraw, chapter: int, kind: str, cue: str, text: str) -> None:
    left, top, right, bottom = 1060, 222, 1785, 815
    d.rounded_rectangle((left + 14, top + 18, right + 14, bottom + 18), radius=22, fill='#070b10')
    d.rounded_rectangle((left, top, right, bottom), radius=22, fill=PANEL, outline='#415970', width=2)
    d.text((left + 34, top + 24), 'OBJET D’ENQUÊTE  /  SCHÉMA ORIGINAL', font=font(18, True), fill=AMBER)
    d.line((left + 30, top + 65, right - 30, top + 65), fill='#42546a', width=2)
    if kind == 'regional':
        d.rounded_rectangle((left + 70, top + 112, right - 70, bottom - 82), radius=20,
                            fill='#142438', outline='#637d94', width=2)
        cx, cy = left + 224, top + 308
        d.ellipse((cx - 106, cy - 106, cx + 106, cy + 106), fill='#1d3043', outline=BLUE, width=3)
        for offset in (-66, 0, 66):
            d.ellipse((cx - 106 + offset, cy - 106, cx + 106 - offset, cy + 106), outline='#45627d', width=2)
        d.arc((cx - 106, cy - 106, cx + 106, cy + 106), 205, 335, fill='#45627d', width=2)
        d.text((left + 414, top + 224), 'ZIMBABWE', font=font(31, True), fill=WHITE)
        d.text((left + 414, top + 279), 'CONTEXTE NATIONAL', font=font(18, True), fill=AMBER)
        d.text((left + 414, top + 335), 'Aucun trajet individuel', font=font(17), fill=MUTED)
        d.text((left + 414, top + 366), 'ni lieu familial indiqué', font=font(17), fill=MUTED)
        d.text((left + 82, bottom - 50), 'REPÈRE GÉOGRAPHIQUE • SCHÉMA ORIGINAL, SANS LOCALISATION', font=font(14, True), fill=MUTED)
    elif kind == 'funnel':
        labels = ['DÉPENSES', 'CONTACTS', 'DOSSIERS', 'PASSEPORTS', 'INSTALLATIONS']
        x0, width, gap = left + 34, 119, 18
        for i, label in enumerate(labels):
            x = x0 + i * (width + gap)
            d.rounded_rectangle((x, top + 184, x + width, top + 365), radius=10,
                                fill='#192b3d', outline=AMBER if i == 0 else BLUE, width=2)
            d.text((x + width / 2, top + 241), 'MESURE', font=font(14, True), fill=AMBER if i == 0 else BLUE, anchor='mm')
            d.text((x + width / 2, top + 300), label, font=font(11, True), fill=WHITE, anchor='mm')
        d.text((left + 88, top + 434), 'UNITÉS DISTINCTES • SANS ORDRE NI TAUX COMMUN', font=font(15, True), fill=AMBER)
    elif kind == 'flows':
        labels = [('PROMESSE', 'Annonce ou interface'), ('PRÉVU', 'Documents rapportés'), ('CONFIRMÉ', 'Preuve de paiement')]
        for i, (label, detail) in enumerate(labels):
            x = left + 55 + i * 222
            color = BLUE if i == 0 else (AMBER if i == 1 else RED)
            d.rounded_rectangle((x, top + 180, x + 182, top + 386), radius=13,
                                fill='#1a2c3e', outline=color, width=3)
            d.text((x + 91, top + 224), label, font=font(18, True), fill=color, anchor='mm')
            d.multiline_text((x + 91, top + 288), '\n'.join(textwrap.wrap(detail, width=19)),
                             font=font(15, True), fill=WHITE, anchor='mm', align='center', spacing=5)
            if i == 2:
                d.text((x + 91, top + 348), 'NON ÉTABLI', font=font(15, True), fill=RED, anchor='mm')
        for x in (left + 245, left + 467):
            for dx in range(0, 38, 9):
                d.line((x + dx, top + 283, x + dx + 5, top + 283), fill=AMBER, width=3)
        d.text((left + 166, top + 444), 'FLÈCHES ATTRIBUÉES • AUCUN VIREMENT RECONSTITUÉ', font=font(15, True), fill=MUTED)
    elif kind == 'media':
        labels = ['SITE A', 'SITE B', 'SITE C']
        for i, label in enumerate(labels):
            x = left + 57 + i * 216
            d.rounded_rectangle((x, top + 142, x + 174, top + 381), radius=12,
                                fill='#152638', outline='#647d93', width=2)
            d.rounded_rectangle((x + 11, top + 153, x + 163, top + 188), radius=5,
                                fill='#22384d', outline=AMBER if i == 0 else BLUE, width=1)
            d.text((x + 87, top + 171), label, font=font(14, True), fill=WHITE, anchor='mm')
            for line, width in enumerate((119, 136, 103, 128, 84)):
                d.line((x + 18, top + 220 + line * 24, x + 18 + width, top + 220 + line * 24),
                       fill='#708397', width=2)
        d.text((left + 93, top + 418), 'SCHÉMA ORIGINAL • PAS DES CAPTURES AUTHENTIQUES', font=font(14, True), fill=AMBER)
        d.text((left + 117, top + 456), 'Liens attribués • audience réelle inconnue', font=font(16, True), fill=MUTED)
    elif kind == 'response':
        d.rounded_rectangle((left + 98, top + 132, right - 98, top + 417), radius=16,
                            fill='#17283a', outline='#7792aa', width=2)
        d.text((left + 363, top + 183), 'RÉPONSE PUBLIÉE', font=font(22, True), fill=BLUE, anchor='mm')
        d.line((left + 160, top + 222, right - 160, top + 222), fill='#61788f', width=2)
        d.text((left + 363, top + 276), 'Skala → Reuters', font=font(27, True), fill=WHITE, anchor='mm')
        d.text((left + 363, top + 330), 'Déclaration attribuée à Reuters', font=font(18), fill=MUTED, anchor='mm')
        d.text((left + 363, top + 372), 'Pas de réponse à notre rédaction', font=font(16, True), fill=AMBER, anchor='mm')
    elif kind == 'phone':
        draw_phone(d, left + 150, top + 74, chapter, cue, {})
    elif kind == 'app':
        d.rounded_rectangle((left + 92, top + 111, right - 92, top + 414), radius=16,
                            fill='#111a25', outline='#71879b', width=3)
        d.text((left + 362, top + 150), 'ÉMULATEUR • SCHÉMA ORIGINAL',
               font=font(18, True), fill=AMBER, anchor='mm')
        for i, label in enumerate(('AUTORISATION', 'VERSION OBSERVÉE', 'SOURCE ATTRIBUÉE')):
            y = top + 190 + i * 66
            d.rounded_rectangle((left + 130, y, right - 130, y + 48), radius=8,
                                fill='#192b3e', outline='#526d86', width=2)
            d.text((left + 151, y + 24), label, font=font(15, True), fill=WHITE, anchor='lm')
            d.ellipse((right - 177, y + 15, right - 153, y + 39),
                      fill=AMBER if i == 0 else '#48657e')
        d.text((left + 362, top + 447), 'DÉTAILS À L’ÉCRAN • AUCUNE DONNÉE PERSONNELLE',
               font=font(14, True), fill=MUTED, anchor='mm')
    elif kind in {'records', 'documents'}:
        labels = ['ANNONCE RAPPORTÉE', 'CONTRAT / PIÈCE', 'REGISTRE PUBLIC'] if kind == 'documents' else ['ENREGISTREMENT', 'DÉPART', 'SUITE DOCUMENTÉE']
        for i, label in enumerate(labels):
            x = left + 72 + i * 202
            y = top + 146 + (i % 2) * 27
            d.rounded_rectangle((x + 8, y + 8, x + 175, y + 361), radius=9, fill='#090f18')
            d.rounded_rectangle((x, y, x + 167, y + 352), radius=9, fill='#1b2a3a', outline='#60788d', width=2)
            d.text((x + 12, y + 20), label, font=font(12, True), fill=AMBER if i == 1 else BLUE)
            d.line((x + 14, y + 64, x + 150, y + 64), fill='#53687c', width=2)
            for line in range(7):
                width = 112 + ((line * 31 + i * 19) % 35)
                d.line((x + 14, y + 100 + line * 28, x + 14 + width, y + 100 + line * 28), fill='#8090a1', width=2)
        d.text((left + 54, bottom - 57), 'PIÈCES ET ILLUSTRATIONS DISTINCTES', font=font(17, True), fill=MUTED)
    elif kind == 'recruitment':
        cx, cy = left + 362, top + 235
        nodes = [(cx, cy, 'ANNONCE'), (cx - 220, cy - 142, 'CONTACT'), (cx + 218, cy - 138, 'DOSSIER'),
                 (cx - 220, cy + 144, 'PASSEPORT'), (cx + 218, cy + 142, 'VOYAGE')]
        for i, (nx, ny, label) in enumerate(nodes[1:], 1):
            d.line((cx, cy, nx, ny), fill='#6683a0', width=4)
            d.ellipse((nx - 51, ny - 51, nx + 51, ny + 51), fill='#203349', outline='#8aa8c3', width=3)
            d.text((nx, ny), label, font=font(11, True), fill=WHITE, anchor='mm')
        d.ellipse((cx - 56, cy - 56, cx + 56, cy + 56), fill='#573d25', outline=AMBER, width=4)
        d.text((cx, cy), 'ANNONCE', font=font(13, True), fill=AMBER, anchor='mm')
    elif kind in {'timeline', 'registry'}:
        yy = top + 330
        d.line((left + 80, yy, right - 68, yy), fill='#7092b3', width=5)
        labels = ['ANNONCE', 'DOSSIER', 'DÉPART', 'REGISTRE'] if kind == 'timeline' else ['ENTRÉE', 'MENTION', 'STATUT', 'LIMITE']
        xs = [left + 110, left + 290, left + 485, left + 660]
        for i, (x, label) in enumerate(zip(xs, labels)):
            d.ellipse((x - 15, yy - 15, x + 15, yy + 15), fill=AMBER if i == 2 else BLUE)
            d.rounded_rectangle((x - 73, yy - 127 if i % 2 == 0 else yy + 54,
                                 x + 100, yy - 51 if i % 2 == 0 else yy + 126), radius=10,
                                fill='#192b3e', outline='#627b94', width=2)
            d.text((x + 13, yy - 100 if i % 2 == 0 else yy + 78), label,
                   font=font(15, True), fill=WHITE, anchor='mm')
        d.text((left + 78, top + 506), 'CHRONOLOGIE VISUELLE • CHAQUE DATE RESTE ATTRIBUÉE', font=font(16, True), fill=MUTED)
    elif kind == 'sources':
        cards = [
            ('ÉVALUATION', 'ANTHROPIC', BLUE, 'Source concernée'),
            ('OBSERVATIONS', 'OPENAI', AMBER, 'Enquête partagée'),
            ('DÉMENTI', 'SKALA → REUTERS', RED, 'Réponse publiée'),
        ]
        for i, (heading, label, color, detail) in enumerate(cards):
            x = left + 44 + i * 218
            d.rounded_rectangle((x, top + 158, x + 197, top + 352), radius=13,
                                fill='#192b3e', outline=color, width=3)
            d.text((x + 98, top + 197), heading, font=font(14, True), fill=color, anchor='mm')
            d.multiline_text((x + 98, top + 256), '\n'.join(textwrap.wrap(label, 18)),
                             font=font(16, True), fill=WHITE, anchor='mm', align='center', spacing=5)
            d.multiline_text((x + 98, top + 316), '\n'.join(textwrap.wrap(detail, 21)),
                             font=font(12), fill=MUTED, anchor='mm', align='center', spacing=4)
        d.text((left + 86, top + 422), 'PÉRIMÈTRES DISTINCTS • DÉPENDANCES EXPLICITES', font=font(15, True), fill=AMBER)
    elif kind in {'network', 'ai'}:
        cx, cy = left + 362, top + 296
        nodes = [(cx, cy, 'RAPPORT'), (cx - 208, cy - 105, 'ACTEUR'), (cx + 210, cy - 105, 'PIÈCE'),
                 (cx - 208, cy + 105, 'PLATEFORME'), (cx + 210, cy + 105, 'RÉPONSE')]
        for i, (nx, ny, label) in enumerate(nodes):
            if i:
                d.line((cx, cy, nx, ny), fill='#526a81', width=3)
            radius = 52 if i == 0 else 39
            d.ellipse((nx - radius, ny - radius, nx + radius, ny + radius),
                      fill='#302a23' if i == 0 else '#1c3044', outline=AMBER if i == 0 else '#7894ad', width=3)
            d.text((nx, ny), label, font=font(12 if i else 14, True), fill=WHITE, anchor='mm')
        if kind == 'ai':
            d.text((left + 88, top + 485), 'USAGE OBSERVÉ ≠ ATTRIBUTION AUTOMATIQUE', font=font(16, True), fill=AMBER)
        else:
            d.text((left + 88, top + 485), 'LIENS SOURCÉS • NIVEAUX DE PREUVE SÉPARÉS', font=font(16, True), fill=MUTED)
    elif kind == 'limits':
        panels = [('ÉTABLI', BLUE), ('RAPPORTE', AMBER), ('INCONNU', RED)]
        for i, (label, color) in enumerate(panels):
            x = left + 60 + i * 222
            d.rounded_rectangle((x, top + 160, x + 188, top + 395), radius=12, fill='#1a2a3b', outline=color, width=3)
            d.text((x + 94, top + 196), label, font=font(17, True), fill=color, anchor='mm')
            d.line((x + 36, top + 252, x + 152, top + 252), fill='#7b8b9b', width=2)
            d.line((x + 36, top + 296, x + 127, top + 296), fill='#667789', width=2)
            d.line((x + 36, top + 340, x + 142, top + 340), fill='#667789', width=2)
        d.text((left + 68, top + 520), 'UNE ABSENCE DE PREUVE NE TRANCHE PAS LA QUESTION', font=font(14, True), fill=MUTED)
    else:
        d.text((left + 50, top + 180), cue[:70], font=font(25, True), fill=WHITE)
        for i in range(4):
            d.rounded_rectangle((left + 70 + i * 150, top + 300, left + 190 + i * 150, top + 510), radius=10,
                                fill=PANEL_2, outline='#647d93', width=2)


def scene(entry: dict, index: int, total: int, cues_by_chapter: dict) -> Image.Image:
    chapter = int(entry['chapter_number'])
    im = background(chapter).convert('RGBA')
    d = ImageDraw.Draw(im, 'RGBA')
    d.text((88, 52), 'LE PRIX D’UN DÉPART', font=font(24, True), fill=WHITE)
    d.text((91, 98), f"{chapter:02d}  /  {entry['chapter'].upper()}", font=font(20, True), fill=BLUE)
    d.text((1490, 65), 'FILM DE TRAVAIL  •  VOIX SYNTHÉTIQUE', font=font(17, True), fill=MUTED)
    cue = entry.get('visual_cue') or 'Schéma original ; consulter les réserves du chapitre.'
    kind = visual_kind(chapter, cue)
    draw_visual(d, chapter, kind, cue, entry.get('editorial', ''))
    d.rounded_rectangle((82, 226, 978, 812), radius=18, fill='#111b27', outline='#2f4358', width=2)
    d.text((124, 267), 'PLAN', font=font(17, True), fill=AMBER)
    wrapped = textwrap.wrap(cue, width=39)
    d.multiline_text((124, 316), '\n'.join(wrapped[:7]), font=font(37, True), fill=WHITE, spacing=14)
    d.text((124, 596), 'RÉFÉRENCES DE CHAPITRE', font=font(16, True), fill=MUTED)
    refs = entry.get('chapter_sources', [])
    short_labels = {
        'A': 'Anthropic', 'M': 'Meta (via A)', 'O': 'OpenAI', 'I': 'INPACT / AW',
        'Z': 'CITE Zimbabwe', 'D': 'audit local', 'Y': 'règle YARA', 'R': 'Reuters / Investing',
    }
    ref_text = '  •  '.join(f"{s['id']} {short_labels.get(s['id'], s['label'])}" for s in refs) or 'Voir le dossier de sources du chapitre'
    ref_lines = textwrap.wrap(ref_text, width=76)
    d.multiline_text((124, 630), '\n'.join(ref_lines[:3]), font=font(16), fill='#cad4df', spacing=8)
    reserve = entry.get('editorial_reserve', '')
    if reserve:
        d.rounded_rectangle((124, 718, 923, 775), radius=7, fill='#2a2119', outline='#9d6c36', width=1)
        reserve_line = textwrap.shorten(reserve, width=92, placeholder='…')
        d.text((142, 736), reserve_line, font=font(14, True), fill='#efc18b')
    if 'reconstitution' in cue.lower() or kind == 'phone':
        d.rounded_rectangle((1536, 185, 1768, 220), radius=7, fill='#48351f', outline=AMBER, width=1)
        d.text((1652, 202), 'RECONSTITUTION', font=font(15, True), fill='#ffd598', anchor='mm')
    d.rectangle((0, 855, W, H), fill='#070d15')
    d.rectangle((84, 844, 1836, 850), fill='#263747')
    elapsed_fraction = min(1.0, (index + 1) / max(total, 1))
    d.rectangle((84, 844, 84 + int(1752 * elapsed_fraction), 850), fill=AMBER)
    d.rounded_rectangle((112, 891, 1808, 1031), radius=14, fill='#0d1722', outline='#33465a', width=1)
    excerpt = textwrap.shorten(entry['editorial'], width=112, placeholder='…')
    d.text((150, 910), 'EXTRAIT DU CONDUCTEUR • SOUS-TITRES FRANÇAIS DANS LA PISTE', font=font(15, True), fill=MUTED)
    d.multiline_text((150, 941), '\n'.join(textwrap.wrap(excerpt, width=88)[:2]), font=font(24, True), fill=WHITE, spacing=8)
    return im.convert('RGB')


def credits_image(scenes: dict, kind: str) -> Image.Image:
    im = background(11)
    d = ImageDraw.Draw(im)
    d.text((92, 82), 'LE PRIX D’UN DÉPART', font=font(44, True), fill=WHITE)
    d.text((95, 166), 'GÉNÉRIQUE • DOCUMENTAIRE DE TRAVAIL', font=font(20, True), fill=AMBER)
    d.line((90, 201, 1825, 201), fill=AMBER, width=3)
    if kind == 'opening':
        d.text((100, 294), 'DU SOLDE AFFICHÉ', font=font(54, True), fill=WHITE)
        d.text((100, 372), 'À LA QUESTION DES PREUVES', font=font(54, True), fill=WHITE)
        d.text((100, 505), 'Ouverture  /  Mécanique  /  Attribution et limites', font=font(25), fill=MUTED)
        d.rounded_rectangle((1120, 280, 1710, 738), radius=28, fill=PANEL, outline='#68839d', width=3)
        d.text((1415, 369), 'RECONSTITUTION', font=font(21, True), fill=AMBER, anchor='mm')
        d.text((1415, 500), '13 507 $', font=font(65, True), fill=WHITE, anchor='mm')
        d.text((1415, 619), 'ÉCRAN ≠ PREUVE DE PAIEMENT', font=font(20, True), fill=MUTED, anchor='mm')
    else:
        d.text((98, 252), 'Une enquête documentaire fondée sur des sources publiques.', font=font(28, True), fill=WHITE)
        d.multiline_text((104, 330),
            'Graphiques originaux et schémas de travail.\nInterfaces et pièces simulées marquées « Reconstitution ».\nLa narration est une voix de synthèse ; écoute et revue éditoriale humaines en attente.\nAucun extrait audiovisuel original n’est représenté ici comme une pièce authentique.',
            font=font(22), fill=MUTED, spacing=18)
        d.text((102, 534), 'SOURCES PRINCIPALES', font=font(19, True), fill=AMBER)
        ids = []
        for entry in scenes['entries']:
            for source in entry.get('chapter_sources', []):
                if source['id'] not in [r['id'] for r in ids]:
                    ids.append(source)
        y = 580
        for source in ids[:9]:
            d.text((110, y), f"{source['id']}  {source['label']}", font=font(16), fill=WHITE)
            d.text((110, y + 26), textwrap.shorten(source['url'], width=126, placeholder='…'), font=font(13), fill=BLUE)
            y += 52
        d.rounded_rectangle((1020, 570, 1800, 742), radius=12, fill='#172331', outline='#596e82', width=2)
        d.multiline_text((1060, 600), 'Rapports et articles sont cités par chapitre.\nLes affirmations conservent leurs attributions précises\ndans le conducteur et les sous-titres.', font=font(18, True), fill=WHITE, spacing=14)
    return im


def prepare_title_and_credits(scenes: dict, use_3d_studio: bool,
                              opening: Path, credits: Path) -> None:
    """Create flat cards only for the 2D fallback; preserve Blender renders."""
    if use_3d_studio:
        return
    credits_image(scenes, 'opening').save(opening)
    credits_image(scenes, 'credits').save(credits)


def write_srt(rows: list[dict], offset: float, path: Path) -> int:
    result = []
    index = 1
    cursor = offset
    for row in rows:
        for start, end, caption in caption_ranges(row['editorial'], row.get('qa', {}).get('words', []), float(row['duration'])):
            result.extend([str(index), f'{stamp(cursor + start)} --> {stamp(cursor + end)}', '\n'.join(wrap_caption(caption)), ''])
            index += 1
        cursor += float(row['duration'])
    path.write_text('\n'.join(result), encoding='utf-8')
    return index - 1


def render(export: Path, fps: int, keep_frames: bool = True, use_3d_studio: bool = False) -> dict:
    rows, scenes, metrics = validate(export)
    ffmpeg = 'ffmpeg'
    ffprobe = 'ffprobe'
    frame_dir = export / 'visuals'
    frame_dir.mkdir(parents=True, exist_ok=True)
    studio_dir = export / 'visuals-3d'
    visual_dir = studio_dir if use_3d_studio else frame_dir
    title_image = studio_dir / 'title.png' if use_3d_studio else export / 'visuel-titre.png'
    credit_image = studio_dir / 'credits.png' if use_3d_studio else export / 'visuel-generique.png'
    if use_3d_studio:
        missing_3d = [p for p in [title_image, credit_image, *[studio_dir / f'scene-{i + 1:03}.png' for i in range(len(rows))]] if not p.is_file()]
        if missing_3d:
            raise SystemExit(f"Rendu Blender incomplet ; image 3D absente : {missing_3d[0].name}")
    version_path = export / 'visuals.version'
    scene_paths = [frame_dir / f"scene-{i + 1:03}.png" for i in range(len(rows))]
    reuse_scenes = version_path.is_file() and version_path.read_text().strip() == VISUAL_VERSION and all(p.is_file() for p in scene_paths)
    concat_path = export / 'visuals.concat.txt'
    srt_path = export / 'documentaire.srt'
    video_path = export / 'documentaire-complet.mp4'
    cue_map = {}
    sequence: list[tuple[str, float]] = []
    opening = title_image
    credits = credit_image
    # Blender already rendered these two images in the same 3D studio. Do not
    # replace them with flat editorial cards during the video assembly step.
    prepare_title_and_credits(scenes, use_3d_studio, opening, credits)
    sequence.append((str(opening), 5.0))
    quantized, cut_errors = quantized_durations([float(row['duration']) for row in rows], fps)
    for i, entry in enumerate(scenes['entries']):
        source = visual_dir / f'scene-{i + 1:03}.png' if use_3d_studio else scene_paths[i]
        if not use_3d_studio and not reuse_scenes:
            scene(entry, i, len(scenes['entries']), cue_map).save(source, optimize=True)
        sequence.append((str(source), quantized[i]))
    version_path.write_text(VISUAL_VERSION + '\n')
    sequence.append((str(credits), 8.0))
    # The final repeated still supplies a timestamp anchor to FFmpeg's concat
    # demuxer; cap the stream at the intended title + narration + credits time.
    concat_path.write_text(''.join(f"file '{p}'\nduration {d:.6f}\n" for p, d in sequence)
                           + f"file '{sequence[-1][0]}'\n", encoding='utf-8')
    subtitle_count = write_srt(rows, 5.0, srt_path)
    target_duration = 5.0 + float(metrics['audio_seconds']) + 8.0
    command = [ffmpeg, '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(concat_path),
         '-r', str(fps), '-fps_mode', 'cfr']
    if use_3d_studio:
        # Add a restrained, continuous camera drift across the still-backed 3D
        # studio sequence. This keeps the move smooth across narration cuts.
        command += ['-vf',
                    "fps=25,zoompan=z='min(1+on*0.0000006,1.035)':"
                    "x='iw/2-(iw/zoom/2)+4*sin(on/8000)':"
                    "y='ih/2-(ih/zoom/2)+3*sin(on/11000)':"
                    'd=1:s=1920x1080:fps=25']
    command += ['-c:v', 'libx264', '-preset', 'fast', '-crf', '22',
         '-pix_fmt', 'yuv420p', '-an', '-t', f'{target_duration:.6f}', str(export / 'documentaire-images.mp4')]
    run(command)
    images_video = export / 'documentaire-images.mp4'
    narration = export / 'narration.flac'
    run([ffmpeg, '-y', '-v', 'error', '-i', str(images_video), '-i', str(narration), '-i', str(srt_path),
         '-map', '0:v:0', '-map', '1:a:0', '-map', '2:s:0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
         '-af', 'loudnorm=I=-16:TP=-1.8:LRA=7',
         '-c:s', 'mov_text', '-metadata:s:s:0', 'language=fra', '-metadata', 'title=Le prix d’un départ',
         '-metadata', 'comment=Rendu de travail; narration synthétique; revues humaines en attente',
         '-movflags', '+faststart', str(video_path)])
    probe_text = run([ffprobe, '-v', 'error', '-show_format', '-show_streams', '-of', 'json', str(video_path)],
                     capture_output=True, text=True).stdout
    probe = json.loads(probe_text)
    video = next(s for s in probe['streams'] if s['codec_type'] == 'video')
    audio = next(s for s in probe['streams'] if s['codec_type'] == 'audio')
    subtitles = next((s for s in probe['streams'] if s['codec_type'] == 'subtitle'), None)
    duration = float(probe['format']['duration'])
    expected = 5.0 + float(metrics['audio_seconds']) + 8.0
    audio_meter = run([ffmpeg, '-hide_banner', '-i', str(video_path), '-map', '0:a:0', '-af',
                       'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True)
    meter_text = audio_meter.stderr
    integrated = re.search(r'Integrated loudness:\s*I:\s*([\-\d.]+)\s*LUFS', meter_text)
    true_peak = re.search(r'True peak:\s*Peak:\s*([\-\d.]+)\s*dBFS', meter_text)
    if not integrated or not true_peak:
        raise SystemExit('Mesure de sonie finale indisponible après encodage AAC.')
    lufs = float(integrated.group(1))
    peak_dbtp = float(true_peak.group(1))
    report = {
        'file': video_path.name,
        'duration_seconds': duration,
        'expected_duration_seconds': expected,
        'resolution': [video['width'], video['height']],
        'frame_rate': video['r_frame_rate'],
        'video_codec': video['codec_name'],
        'audio_codec': audio['codec_name'],
        'subtitle_codec': subtitles['codec_name'] if subtitles else None,
        'subtitle_language': subtitles.get('tags', {}).get('language') if subtitles else None,
        'subtitle_events': subtitle_count,
        'integrated_loudness_lufs': lufs,
        'true_peak_dbtp': peak_dbtp,
        'narration_seconds': float(metrics['audio_seconds']),
        'visual_scene_frames': len(rows),
        'visual_mode': 'Blender EEVEE dark 3D studio' if use_3d_studio else 'Original editorial graphics',
        'max_scene_cut_sync_error_seconds': max(cut_errors, default=0.0),
        'human_audio_review': 'pending',
        'human_visual_review': 'pending',
        'editorial_review': 'pending',
        'integrity': 'verified before render; final file hashed below',
    }
    if (video['width'], video['height'], video['r_frame_rate']) != (1920, 1080, f'{fps}/1'):
        raise SystemExit(f'Format vidéo inattendu : {video}')
    if not subtitles or subtitles.get('tags', {}).get('language') != 'fra':
        raise SystemExit('Piste de sous-titres français absente.')
    if abs(duration - expected) > 1.0:
        raise SystemExit(f'Durée vidéo incohérente : {duration} s (attendu {expected} s)')
    if not -17.0 <= lufs <= -15.0 or peak_dbtp > -1.5:
        raise SystemExit(f'Niveau final hors cible : {lufs:.2f} LUFS, {peak_dbtp:.2f} dBTP')
    if not keep_frames:
        for p, _ in sequence[1:-1]:
            Path(p).unlink(missing_ok=True)
    hasher = hashlib.sha256()
    with video_path.open('rb') as video_file:
        for block in iter(lambda: video_file.read(1024 * 1024), b''):
            hasher.update(block)
    digest = hasher.hexdigest()
    report['sha256'] = digest
    (export / 'render-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    (export / 'ffprobe-documentaire.json').write_text(json.dumps(probe, ensure_ascii=False, indent=2) + '\n')
    (export / 'documentaire-complet.sha256').write_text(f'{digest}  {video_path.name}\n')
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export-dir', type=Path, default=DEFAULT_EXPORT)
    parser.add_argument('--fps', type=int, default=FPS)
    parser.add_argument('--discard-frames', action='store_true')
    parser.add_argument('--3d-studio', dest='use_3d_studio', action='store_true',
                        help='Use frames rendered by render_documentary_3d.py.')
    args = parser.parse_args()
    if args.fps != FPS:
        raise SystemExit('Le master documentaire doit être rendu à 25 images par seconde.')
    report = render(args.export_dir, args.fps, not args.discard_frames, args.use_3d_studio)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
