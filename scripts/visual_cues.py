"""Map storyboard cues to neutral, source-aware visual compositions."""
from __future__ import annotations

import re


FALLBACK_KIND = {
    0: 'phone', 1: 'records', 2: 'regional', 3: 'recruitment', 4: 'app',
    5: 'timeline', 6: 'sources', 7: 'ai', 8: 'flows', 9: 'timeline',
    10: 'media', 11: 'limits',
}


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
    return FALLBACK_KIND.get(chapter, 'documents')
