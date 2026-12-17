# Le prix d’un départ

Documentaire d'investigation en français sur OneClickVisa, le recrutement militaire russe et la guerre en Ukraine. Titre provisoire. Dossier de travail du 17 décembre 2026.

**Que pouvait vérifier un candidat avant de partir ?** L’enquête part d’une somme affichée sur un téléphone, suit les documents qu’il fallait signer et cherche ce que les registres permettent de savoir après le voyage.

## Lire le dossier

- [Conducteur de 38 minutes et texte du pilote](editorial/conducteur.md)
- [Onze chapitres du film complet](editorial/)
- [Sources, périmètres et archives](research/sources.md)
- [Registre des affirmations et pistes contradictoires](research/enquete.md)
- [Résultat agrégé CSV / STIX](research/audit.json) et [script hors ligne](scripts/audit_indicators.py)
- [Mission pour Codex local](CODEX.md)

## État de production

Une narration Qwen française a été générée sur MLX pour le pilote : 19 segments, 97,24 secondes de voix. `exports/pilote.mp4` est un assemblage de travail de 101,24 secondes en 1080p25, avec sous-titres. Les contrôles automatisés ne signalent pas d'alerte ; l'écoute humaine et le choix de la voix restent en attente. Ces exports sont locaux et ignorés par Git.

Le texte complet extrait de l'ouverture et des onze chapitres compte 4 721 mots. `scripts/narration.py` peut le générer séparément sous `exports/documentaire-complet/`. Dans cet environnement, cette génération s'est arrêtée avant le premier segment : aucun périphérique Metal n'est accessible. Ne pas confondre l'extraction prête avec une narration complète produite. Aucun service de synthèse payant n'a été appelé.

Les sources consultables ne sont pas automatiquement libres de rediffusion. Le dossier public contient les méthodes et les conclusions agrégées. Conserver pièces sensibles, médias sans licence et coordonnées hors dépôt.

## Reprise de production

Voir le [protocole de test de voix](production/ab-voix.md), les [commandes du pipeline](production/README.md), le [protocole de comparaison](production/comparaisons.md), l'[état vérifié du pilote](production/session-2026-12-17.md) et la [reprise de production complète](production/reprise-2026-12-17.md). La [direction artistique](production/direction-artistique.md) décrit le rendu visé ; le MP4 existant reste un pilote de travail, pas une validation finale. Une maquette muette peut être produite avec `uv run python scripts/render_pilot.py --silent`.
