# Fiche de revue audio humaine

État : **en attente**. Aucun passage du master complet n'est déclaré écouté ou approuvé par une personne.

Le fichier `exports/documentaire-complet/listen.html` permet d'écouter les segments avec leur texte. Les plages ci-dessous sont les timecodes du MP4, titre initial de cinq secondes inclus; les indices correspondent aux segments du manifeste. Comparer à l'original FLAC, sans se fier uniquement à Whisper. Les sorties de reconnaissance sont des signaux de contrôle, pas une transcription garantie ni un constat de mauvaise prononciation.

## Passages prioritaires

| Segment | Timecode MP4 | À contrôler à l'écoute | Signal Whisper small |
|---:|---|---|---|
| 2 | 00:00:12.08–00:00:18.44 | `OneClickVisa`, rythme de la phrase | « ou un clic Visa » |
| 6 | 00:00:55.92–00:01:06.92 | `Anthropic`, `Claude`, « transparence » | « Anthropique », majuscule à « Transparence » |
| 7 | 00:01:06.92–00:01:14.32 | `Skala`, `Reuters`, articulation de « nie » | « Scala »; mot de négation mal reconnu |
| 33 | 00:08:44.92–00:09:06.08 | `OneClickVisa`, fin de phrase | Nom rendu en trois mots; terminaison verbale incertaine |
| 44 | 00:13:24.96–00:13:33.40 | `Skala`, séparation des deux phrases | « Scala »; frontière de phrase perdue |
| 45 | 00:13:33.40–00:13:53.12 | `INPACT`, `OneClickVisa`, `Anthropic`, `Skala Technologies` | Plusieurs noms propres fortement altérés; WER 0,128 |
| 46 | 00:13:53.12–00:14:16.20 | `Skala Technologies LLC`, `Anthropic`, dates | « Scala Technologie LLLC », « Anthropique » |
| 48 | 00:14:44.88–00:15:06.04 | `Skala`, `Anthropic`, `INPACT`, phrase finale | « Scala », « Anthropique », « InPact »; dernier mot rendu « janviers » |
| 57 | 00:17:55.96–00:18:15.60 | `Skala`, `Reuters`, négation du démenti | « Scala », « Roters »; négation mal reconnue |
| 65 | 00:21:15.20–00:21:42.20 | `Anthropic`, termes de falsification et de refus | WER 0,127; transcription déformée malgré zéro alerte générale |
| 68 | 00:23:15.80–00:23:39.92 | `OpenAI`, 70 000 leads et environ 70 recrues | Prononciation du nom et clarté des unités/chiffres |
| 97 | 00:31:29.26–00:31:52.98 | `Anthropic`, `Meta`, mesure attribuée à chaque plateforme | « Anthropique », « Métard » |
| 99 | 00:32:19.58–00:32:45.06 | `Skala`, `Reuters`, `Anthropic`, `OpenAI`, `INPACT` | Plusieurs noms propres altérés; WER 0,170 |

## Contrôles automatiques déjà exécutés

- 101 segments; zéro alerte générale dans le manifeste.
- WER maximal 0,214, CER maximal 0,132; modèle `faster-whisper small`.
- Plus grand silence détecté dans un segment : 1,6 s.
- Master AAC : −16,4 LUFS et −1,7 dBTP après encodage.

Ces valeurs n'établissent ni la qualité prosodique, ni le naturel, ni l'articulation des noms. Ne modifier `config/pronunciation.json` et ne régénérer un segment que si l'écoute révèle un défaut; garder le nombre de tentatives borné et mettre à jour le manifeste, les contrôles, le master et son empreinte après correction.
