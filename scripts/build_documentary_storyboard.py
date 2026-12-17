"""Build a timed, source-aware storyboard from the complete narration manifest."""
import argparse
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXPORT = ROOT / 'exports' / 'documentaire-complet'

SOURCE_INFO = {
    'A': ('Anthropic, rapport du 15 décembre 2026', 'https://www.anthropic.com/news/disrupting-deceptive-recruitment-russia'),
    'M': ('Meta, déclaration reproduite dans le rapport Anthropic', 'https://transparency.meta.com/recent-updates/reporting-deceptive-recruitment-network-across-tech-platforms'),
    'O': ('OpenAI, rapport de décembre 2026', 'https://disrupting-deceptive-war-recruitment-russia.openai.chatgpt.site/'),
    'I': ('INPACT / All Eyes on Wagner, rapport du 15 décembre 2026', 'https://alleyesonwagner.org/2026/12/15/stalking-you-to-death/'),
    'Z': ('CITE Zimbabwe, reportage du 3 août 2026', 'https://cite.org.zw/zim-arrests-russia-recruiters-struggles-to-repatriate-deceased/'),
    'D': ('Audit local de la copie CSV / STIX publiée par Anthropic', '../../research/audit.json'),
    'Y': ('Règle YARA publiée avec les éléments techniques', 'https://assets.claude.com/a7e20869b15c9d21dbed8dc5ab20224257df0d39.zip'),
    'R': ('Réponse de Skala rapportée par Reuters, reprise par Investing.com', 'https://www.investing.com/news/stock-market-news/russian-firm-used-ai-to-lure-foreign-men-to-fight-in-ukraine-ai-companies-say-5088020'),
}

OPENING_CUES = [
    'Téléphone et solde affiché, marqués « Reconstitution » ; distinguer promesse, compte et paiement.',
    'Application de voyage et condition de déblocage ; ne pas représenter de virement réel.',
    'Schéma des étapes publicitaires, avec dépenses, contacts, dossiers, passeports et installations séparés.',
    'Annonce et documents rapportés ; séparer poste promis, prime et engagement décrit.',
    'Diagramme des acteurs et des sources ; Anthropic est à la fois source et partie concernée.',
    'Plan stable sur la réponse de Skala rapportée par Reuters ; sans effet accusatoire.',
    'Retour au téléphone et à la question ouverte du conducteur.',
]
OPENING_SOURCE_IDS = ['A', 'I', 'O', 'R']
SOURCE_IDS = tuple(SOURCE_INFO)


def chapter_number(name):
    match = re.match(r'Chapitre\s+(\d+)', name or '')
    return int(match.group(1)) if match else 0


def source_ids(source_note):
    found = []
    for token in re.findall(r'(?<!\w)([A-Z])(?!\w)', source_note or ''):
        if token in SOURCE_INFO and token not in found:
            found.append(token)
    return found


def timecode(seconds):
    milliseconds = round(float(seconds) * 1000)
    hours, remainder = divmod(milliseconds, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    whole_seconds, milliseconds = divmod(remainder, 1000)
    return f'{hours:02}:{minutes:02}:{whole_seconds:02}.{milliseconds:03}'


def section_lines(markdown, heading_names):
    lines = markdown.splitlines()
    start = None
    for index, line in enumerate(lines):
        if line.startswith('## ') and line[3:].strip().lower() in heading_names:
            start = index + 1
            break
    if start is None:
        return []
    selected = []
    for line in lines[start:]:
        if line.startswith('## '):
            break
        selected.append(line)
    return selected


def visual_cues(markdown):
    lines = section_lines(markdown, {'images et son', 'plans à fabriquer'})
    cues = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith('- '):
            cues.append(stripped[2:].strip())
        elif stripped.startswith('|') and not re.match(r'^\|\s*[-:| ]+\|?\s*$', stripped):
            cells = [cell.strip() for cell in stripped.strip('|').split('|')]
            if cells and cells[0].lower() not in {'plan', 'image originale'}:
                cues.append(' · '.join(cell for cell in cells if cell))
    return cues


def source_note(markdown):
    match = re.search(r'^\*\*Sources?\s*:\*\*\s*(.+)$', markdown, re.M | re.I)
    if match:
        return match.group(1).strip()
    first_paragraphs = '\n'.join(markdown.splitlines()[:5])
    match = re.search(r'Sources?\s+([^\.]+\.)', first_paragraphs, re.I)
    return match.group(0).strip() if match else ''


def chapter_metadata():
    result = {0: {
        'title': 'Ouverture',
        'source_note': 'Sources d’ouverture ; les attributions sont prononcées dans la narration.',
        'source_ids': OPENING_SOURCE_IDS,
        'visual_cues': OPENING_CUES,
        'reserve': 'Les interfaces sont des reconstitutions. Le solde affiché ne prouve ni dépôt ni paiement. La cohorte CITE n’est pas reliée aux personnes suivies en septembre.',
    }}
    for path in sorted((ROOT / 'editorial').glob('chapitre-*.md')):
        markdown = path.read_text()
        title_match = re.search(r'^#\s+(Chapitre\s+\d+\s+—\s+.+)$', markdown, re.M)
        if not title_match:
            continue
        number = chapter_number(title_match.group(1))
        note = source_note(markdown)
        cues = visual_cues(markdown)
        reserve_lines = section_lines(markdown, {'réserves de montage'})
        reserve = ' '.join(line.strip() for line in reserve_lines if line.strip() and not line.startswith('**Sources'))
        result[number] = {
            'title': title_match.group(1).strip(),
            'source_note': note,
            'source_ids': source_ids(note),
            'visual_cues': cues or ['Lire les plans et limites de ce chapitre avant de fabriquer le visuel.'],
            'reserve': reserve,
        }
    expected = set(range(12))
    if set(result) != expected:
        raise ValueError(f'Chapitres manquants dans le conducteur : {sorted(expected - set(result))}')
    return result


def build_entries(rows, chapters):
    entries = []
    elapsed = 0.0
    chapter_counts = {}
    for index, row in enumerate(rows):
        number = chapter_number(row.get('chapter', ''))
        if row.get('chapter') == 'Ouverture':
            number = 0
        if number not in chapters:
            raise ValueError(f"Chapitre inconnu au segment {index + 1}: {row.get('chapter')!r}")
        meta = chapters[number]
        local_index = chapter_counts.get(number, 0)
        chapter_counts[number] = local_index + 1
        duration = float(row['duration'])
        cues = meta['visual_cues']
        ids = meta['source_ids']
        entries.append({
            'index': index,
            'key': row['key'],
            'chapter_number': number,
            'chapter': meta['title'],
            'chapter_segment': local_index + 1,
            'start': round(elapsed, 3),
            'end': round(elapsed + duration, 3),
            'duration': duration,
            'editorial': row['editorial'],
            'audio': row['audio'],
            'source_ids': ids,
            'chapter_sources': [
                {'id': source_id, 'label': SOURCE_INFO[source_id][0], 'url': SOURCE_INFO[source_id][1]}
                for source_id in ids
            ],
            'source_note': meta['source_note'],
            'attribution_instruction': 'Références du chapitre ; conserver dans l’image et la narration l’attribution précise de chaque affirmation.',
            'visual_cue': cues[local_index % len(cues)],
            'visual_cue_index': local_index % len(cues),
            'visual_cue_count': len(cues),
            'editorial_reserve': meta['reserve'],
            'illustration_label': 'À confirmer selon le plan : « Reconstitution » pour interface/document simulé ; « Schéma original » pour infographie.',
            'audio_review': row.get('qa', {}).get('human_review', 'pending'),
            'editorial_review': 'pending',
        })
        elapsed += duration
    return entries, elapsed


def render_html(entries, total_seconds):
    cards = []
    for entry in entries:
        sources = ''.join(
            f'<li><a href="{html.escape(s["url"], quote=True)}">{html.escape(s["label"])}</a></li>'
            for s in entry['chapter_sources']
        ) or '<li>Aucune référence reconnue automatiquement ; vérifier le chapitre.</li>'
        cards.append(f'''<article>
<header><span>{timecode(entry['start'])}–{timecode(entry['end'])}</span><h2>{html.escape(entry['chapter'])}</h2><small>Segment {entry['chapter_segment']} · {entry['duration']:.2f} s</small></header>
<audio controls preload="none" src="{html.escape(entry['audio'], quote=True)}"></audio>
<blockquote>{html.escape(entry['editorial'])}</blockquote>
<h3>Plan à fabriquer</h3><p>{html.escape(entry['visual_cue'])}</p>
<p class="label">{html.escape(entry['illustration_label'])}</p>
<h3>Références de chapitre</h3><ul>{sources}</ul><details><summary>Note source et réserve de montage</summary><p>{html.escape(entry['source_note'])}</p><p>{html.escape(entry['editorial_reserve'])}</p></details>
<footer>Revue éditoriale : en attente · Écoute humaine : {html.escape(entry['audio_review'])}</footer>
</article>''')
    return f'''<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Le prix d’un départ — storyboard complet</title>
<style>body{{background:#101820;color:#edf0f3;font:17px/1.5 system-ui;max-width:1100px;margin:32px auto;padding:20px}}h1{{font-size:2.2rem}}article{{border-top:1px solid #536474;padding:24px 0}}header{{display:flex;align-items:baseline;gap:18px;flex-wrap:wrap}}header span,.label{{color:#f1a64a}}header h2{{margin:0}}audio{{width:100%;margin:12px 0}}blockquote{{border-left:3px solid #7392ad;margin:12px 0;padding:8px 18px;font-size:1.15rem}}a{{color:#93c9ef}}small,footer{{color:#aab8c5}}details{{background:#172331;padding:12px}}summary{{cursor:pointer}}.intro{{background:#172331;padding:16px;border-left:4px solid #f1a64a}}</style>
<h1>Le prix d’un départ — storyboard complet</h1>
<p class="intro">Durée audio mesurée : {total_seconds / 60:.2f} min. Les visuels sont des consignes de fabrication, pas des plans rendus. Les sources listées sont celles du chapitre ; chaque affirmation doit garder son attribution précise. Aucun jugement d’écoute humaine n’est enregistré.</p>
{''.join(cards)}</html>'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export-dir', type=Path, default=DEFAULT_EXPORT)
    args = parser.parse_args()
    out = args.export_dir
    editorial = out / 'documentaire.txt'
    rows = json.loads((out / 'manifest.json').read_text())
    metrics = json.loads((out / 'metrics.json').read_text())
    if not metrics.get('complete') or len(rows) != metrics.get('expected_segments'):
        raise SystemExit('Narration complète absente : le storyboard refuse un manifeste partiel.')
    if any(row.get('qa', {}).get('alerts') for row in rows):
        raise SystemExit('Alertes QA présentes : corriger la narration avant de préparer le storyboard.')
    from artifact_integrity import verify_receipt
    verify_receipt(out, editorial)
    if ' '.join(' '.join(row['editorial'].split()) for row in rows) != ' '.join(editorial.read_text().split()):
        raise SystemExit('Le texte du manifeste ne correspond pas au conducteur complet.')
    missing = [row['audio'] for row in rows if not (out / row['audio']).is_file()]
    if missing:
        raise SystemExit(f'Audio segment absent : {missing[0]}')
    entries, total_seconds = build_entries(rows, chapter_metadata())
    if abs(total_seconds - float(metrics['audio_seconds'])) > .1:
        raise SystemExit('Les durées du manifeste ne correspondent pas au reçu de synthèse.')
    (out / 'scenes.json').write_text(json.dumps({
        'title': 'Le prix d’un départ',
        'duration_seconds': round(total_seconds, 3),
        'segments': len(entries),
        'chapters': 12,
        'human_audio_review': 'pending',
        'entries': entries,
    }, ensure_ascii=False, indent=2) + '\n')
    (out / 'storyboard.html').write_text(render_html(entries, total_seconds))
    print(f"Storyboard prêt : {len(entries)} segments, 12 parties, {total_seconds / 60:.2f} min")


if __name__ == '__main__':
    main()
