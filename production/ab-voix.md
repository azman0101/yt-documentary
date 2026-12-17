# Test de voix A/B/C • protocole

Objectif : choisir la voix du film avant d'industrialiser quoi que ce soit. Le test mesure ce qui a échoué dans le premier essai : prosodie, accent, termes sensibles, ton de documentaire. Il ne mesure pas le coût de production ni la vitesse.

## Candidats

| Moteur | Rôle | Voix à essayer | Prérequis |
|---|---|---|---|
| Qwen3-TTS (MLX, Ryan, 8 bit) | Témoin : c'est la voix déjà jugée mauvaise | Ryan ; en option un autre modèle ou un autre préréglage via `--model`, `--voice` | Mac Apple Silicon, `uv sync --locked` |
| Google Chirp 3 HD | Voix cloud, déjà accessible par OIDC | Deux voix fr-FR dont le nom contient `Chirp3-HD`, choisies dans le catalogue | Jeton d'accès, projet, tarif vérifié par vous |
| ElevenLabs | Voix cloud de référence en français | Deux voix de la bibliothèque, identifiants à choisir à l'écoute des aperçus | Clé dans `ELEVENLABS_API_KEY` |

Six pistes au plus : au-delà, la fatigue d'écoute fausse le classement. Ajouter un moteur revient à déposer un fichier `moteur__voix.ext` dans `exports/ab/raw/`.

## Texte

`python scripts/ab_test.py text` écrit `editorial/ab-extrait.txt` : les paragraphes 2, 3 et 5 du pilote, environ 520 caractères. Il contient OneClickVisa, Anthropic, « quinze mille dollars », une question et une longue phrase causale. Chaque moteur reçoit ce texte d'un seul bloc, sans découpe phrase par phrase.

## Commandes

```sh
cd scripts
python ab_test.py text
python ab_test.py synth qwen --execute                      # Mac ; ajouter --voice NOM pour d'autres préréglages
TOKEN=$(gcloud auth print-access-token) PROJECT=<projet> \
  GOOGLE_RATE_USD_PER_M=<tarif vérifié> MAX_COST_USD=<budget> \
  python ab_test.py synth google --voice fr-FR-Chirp3-HD-<nom> --voice fr-FR-Chirp3-HD-<nom> --execute
ELEVENLABS_API_KEY=... python ab_test.py synth elevenlabs --voice <id>:<nom> --voice <id>:<nom> --execute
python ab_test.py prepare
```

Sans `--execute`, la commande Google n'affiche que l'estimation. Aucun tarif n'est codé dans le dépôt. Ne rien écrire de la clé ou du jeton dans un fichier ou un journal.

`prepare` coupe seulement les silences aux extrémités, normalise chaque piste en deux passes à −16 LUFS et −1,5 dBTP, supprime les métadonnées, ajoute 0,3 s de silence de chaque côté, puis mélange l'ordre. Il produit `exports/ab/blind.html` (pistes embarquées) et `exports/ab/blind.key.json` (correspondance et mesures, à ne pas ouvrir avant l'écoute).

## Écoute

Au casque, deux passages, ordre différent. Notes de 1 à 5 sur le naturel, la prosodie, l'absence d'accent, les termes sensibles et le ton documentaire, puis classement. Un moteur qui bute sur « OneClickVisa » ou « Anthropic » peut être rattrapé par le dictionnaire de prononciation ; un accent ou une prosodie plate ne se rattrapent pas.

Exporter `ab-results.json`, puis `python ab_test.py score ab-results.json`. Le tableau rapproche notes, rang et mesures objectives (nombre et durée des pauses, débit en caractères par seconde parlée). Les mesures expliquent un jugement, elles ne le remplacent pas.

## Règle de décision

1. Écarter toute piste classée dernière pour accent ou coupures.
2. Parmi les autres, prendre la meilleure moyenne sur prosodie et naturel, pas sur le total.
3. Refaire un second essai de la voix retenue sur la fin du pilote (paragraphes 6 à 8) avant de lancer la narration complète de 33 min 30 s.
4. Coût et durée de génération ne départagent que deux pistes à égalité.

## État

Le script, la page aveugle et le calcul des scores sont testés sur des signaux synthétiques (trois sinusoïdes de niveaux différents : normalisation à −16 LUFS à 0,7 dB près, détection d'une pause intérieure). Aucun moteur n'a été appelé pour produire les pistes A/B/C et aucune voix n'a été écoutée dans ce protocole. La synthèse Qwen3-TTS du pilote et du texte complet est documentée séparément ; l'accès à Google ou ElevenLabs n'a pas été utilisé.
