# Le prix d’un départ

Documentaire d’investigation en français sur OneClickVisa, le recrutement militaire russe et la guerre en Ukraine. Titre provisoire. Dossier de travail du 16 décembre 2026.

**Que pouvait vérifier un candidat avant de partir ?** L’enquête part d’une somme affichée sur un téléphone, suit les documents qu’il fallait signer et cherche ce que les registres permettent de savoir après le voyage.

## Lire le dossier

- [Conducteur de 38 minutes et texte du pilote](editorial/conducteur.md)
- [Sources, périmètres et archives](research/sources.md)
- [Registre des affirmations et pistes contradictoires](research/enquete.md)
- [Résultat agrégé CSV / STIX](research/audit.json) et [script hors ligne](scripts/audit_indicators.py)
- [Mission pour Codex local](CODEX.md)

## État de production

La vérification Metal a réussi sur un Mac Apple Silicon dans un environnement isolé. Le projet uv contient désormais MLX pour macOS ARM64. Le [test Google](https://github.com/azman0101/yt-documentary/actions/runs/49793330603) a validé OIDC et la lecture du catalogue français. Une session Colab T4 a confirmé CUDA depuis un poste local. Aucune synthèse de narration ni comparaison audio n’est encore validée. Le film reste à produire.

Les sources consultables ne sont pas automatiquement libres de rediffusion. Le dossier public contient les méthodes et les conclusions agrégées. Conserver pièces sensibles, médias sans licence et coordonnées hors dépôt.

## Reprise de production

Voir le [protocole de test de voix](production/ab-voix.md), le [bilan de session](production/session-2026-12-16.md), les [commandes du pipeline](production/README.md) et le [protocole de comparaison](production/comparaisons.md). Une narration Qwen et un prototype sonore ont été produits sur le texte antérieur ; le nouveau texte et le choix de voix restent à valider. Voir [l’état vérifié](production/session-2026-12-17.md) et la [direction artistique](production/direction-artistique.md). Une maquette muette peut être produite avec `uv run python scripts/render_pilot.py --silent`. Les rendus et journaux restent hors Git.
