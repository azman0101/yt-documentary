# Le prix d’un départ

Documentaire d'investigation en français sur OneClickVisa, le recrutement militaire russe et la guerre en Ukraine. Titre provisoire. Dossier de travail du 17 décembre 2026.

**Que pouvait vérifier un candidat avant de partir ?** L’enquête part d’une somme affichée sur un téléphone, suit les documents qu’il fallait signer et cherche ce que les registres permettent de savoir après le voyage.

## Lire le dossier

- [Conducteur mesuré à 33 min 34 s et texte du pilote](editorial/conducteur.md)
- [Onze chapitres du film complet](editorial/)
- [Sources, périmètres et archives](research/sources.md)
- [Registre des affirmations et pistes contradictoires](research/enquete.md)
- [Résultat agrégé CSV / STIX](research/audit.json) et [script hors ligne](scripts/audit_indicators.py)
- [Mission pour Codex local](CODEX.md)

## État de production

Une narration française Qwen3-TTS sur MLX a été générée pour le pilote : 23 segments et 102,44 secondes de voix. `exports/pilote-3d.mp4` est le rendu 3D stylisé de travail, long de 106,44 secondes générique compris, en 1920 × 1080 à 25 i/s avec H.264, AAC et sous-titres français de deux lignes au maximum. Whisper transcrit « Skala » comme « Scala » et « Reuters » comme « Roytez » ; les alertes automatiques générales restent à zéro, mais ces noms et la voix restent à contrôler à l'écoute. Ces exports locaux sont ignorés par Git.

La narration complète de l'ouverture et des onze chapitres existe sous `exports/documentaire-complet/` : 101 segments, 4 756 mots (comptage par espaces) et 33 min 30,46 s de voix. Le facteur temps réel cumulé est 0,272 ; la génération retenue a demandé 547,03 s au total, avec un pic mémoire MLX de 9,37 Go. Le rendu de vérification a réutilisé 100 segments en cache et resynthétisé le paragraphe d'ouverture modifié. Aucun service de synthèse payant n'a été appelé. Un master de travail audiovisuel local a été monté en 1080p25, H.264/AAC, avec 570 sous-titres français, 101 scènes 3D et un lent mouvement numérique continu. Son empreinte actuelle est `5cf713810c2bf8e0dfb41cd285cc6097476cc6179eb1f99b126fc318d9d9ad6b`. Les exports sont ignorés par Git. Les contrôles Whisper ne montrent aucune alerte générale, mais signalent des noms propres et des segments à écouter ; les revues humaines audio, visuelle et éditoriale restent en attente.

Les sources consultables ne sont pas automatiquement libres de rediffusion. Le dossier public contient les méthodes et les conclusions agrégées. Conserver pièces sensibles, médias sans licence et coordonnées hors dépôt.

## Reprise de production

Voir le [protocole de test de voix](production/ab-voix.md), les [commandes du pipeline](production/README.md), le [protocole de comparaison](production/comparaisons.md), l'[état vérifié du pilote](production/session-2026-12-17.md), le [rendu complet](production/rendu-documentaire-complet.md) et la [reprise de production complète](production/reprise-2026-12-17.md). La [direction artistique](production/direction-artistique.md) décrit la cible. Le pilote et le master complet sont des travaux en cours; l'écoute, l'appréciation visuelle et la revue éditoriale du film complet restent en attente.
