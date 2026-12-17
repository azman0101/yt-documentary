# Pipeline local

Commandes depuis la racine du dépôt :

```sh
uv sync --locked
uv run python scripts/diagnose.py
uv run python scripts/check_metal.py
uv run python -m unittest discover -s tests -v
uv run python scripts/narration.py extract
HF_HUB_DISABLE_XET=1 uv run python scripts/narration.py generate --limit 2
HF_HUB_DISABLE_XET=1 uv run python scripts/narration.py generate
uv run python scripts/render_pilot.py
uv run python scripts/blind_listen.py exports/narration.wav
```

Le scénario complet utilise un répertoire séparé et ne remplace pas l'audio du pilote :

```sh
uv run python scripts/narration.py extract --full-documentary --mode paragraph
HF_HUB_DISABLE_XET=1 uv run python scripts/narration.py generate --full-documentary --mode paragraph --retries 1
uv run python scripts/build_documentary_storyboard.py
"/Applications/Blender.app/Contents/MacOS/Blender" --background --python scripts/render_documentary_3d.py -- --export-dir exports/documentaire-complet
uv run python scripts/render_documentary.py --3d-studio
```

Le texte généré, le manifeste, les contrôles, les maîtres audio et le rapport d'écoute sont placés sous `exports/documentaire-complet/`. Le manifeste indique aussi le chapitre de chaque segment. Une génération limitée conserve ses résultats partiels mais ne produit pas de master complet. La narration entière existe : 101 segments, 33 min 30,46 s, zéro alerte automatique générale, écoute humaine encore en attente. `build_documentary_storyboard.py` vérifie le reçu, les fichiers audio et les durées, puis crée `scenes.json` et `storyboard.html` dans le même dossier. Le storyboard reprend les cues et réserves écrits dans chacun des onze chapitres, ajoute les timecodes mesurés et ouvre chaque segment audio. Les sources listées sont des références de chapitre ; l'attribution précise reste portée par le texte et doit être conservée dans chaque plan.

Le rendu vidéo intégral produit un master local H.264/AAC 1920 × 1080 à 25 i/s avec sous-titres français, titre, générique et 101 images de studio Blender EEVEE. Le montage ajoute un très lent zoom et un panoramique numérique continu sur les scènes fixes. Ce mouvement n'est pas une animation 3D continue des objets. Vérifier les exports avec `ffprobe`, l'empreinte SHA-256, le rapport de sonie après compression et le rapport d'écoute. Les alertes automatiques, l'inspection de quelques images et le rendu technique ne remplacent ni l'écoute humaine ni la revue visuelle et éditoriale; celles-ci restent « en attente » jusqu'à validation effective.

Les poids sont fixés par révision dans `config/narration.json`. Qwen CustomVoice accepte le français et fournit des voix de catalogue ; Ryan est une voix de catalogue anglophone utilisée ici en français, pas une voix française dédiée. [Carte Qwen](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice), [conversion MLX 8 bit](https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-8bit) : Apache-2.0. MLX Audio 0.6.12 : MIT, selon les métadonnées installées.

Le cache FLAC par segment comprend texte normalisé, révision, voix, instruction, seed, température, plafond de tokens, versions moteur/MLX et traitement du signal. Aucun clonage ni empreinte de voix privée. Changer un titre du rapport n'invalide pas l'audio. Les originaux restent séparés des segments rognés et du montage normalisé. Les règles phonétiques proposées sont désactivées tant qu'elles n'ont pas été comparées à l'écoute.

Le modèle vocal est chargé une fois par invocation. Whisper small s'exécute sur CPU. WER, CER, répétitions, silences, saturation et durées déclenchent au maximum une nouvelle tentative par défaut. Les alertes persistantes bloquent l'assemblage. Les coupures phonétiques peuvent échapper à ces contrôles ; écoute humaine nécessaire, en particulier aux fins de phrase. Le rapport `exports/listen.html` permet de comparer texte éditorial et texte TTS, d'écouter chaque segment et d'exporter des validations associées aux empreintes. `scripts/export_validated.py validations.json` refuse l'export validé si un segment reste non approuvé.

Le montage du pilote est un travail, avec sous-titres découpés en unités de deux lignes au maximum, calés sur les bornes des segments. Ce ne sont pas des sous-titres alignés mot à mot. Les durées suivent le son ; quatre secondes de générique sont ajoutées. Aucun étirement temporel de la voix. Le rapport aveugle embarque les pistes ; sa clé est conservée à part. La narration complète a été générée sur le GPU Metal du Mac ; une transcription correcte ne remplace pas l'écoute humaine. Le pilote 3D exporté reste une prévisualisation Workbench stylisée.

Limites du socle : pas encore d'extraits audio ciblés sur les mots sensibles, de comparaison A/B phonétique, de batching/OOM ni d'ordonnancement CPU/GPU parallèle. La comparaison phrase/paragraphe est disponible via `--mode paragraph`, mais ne constitue pas un benchmark exécuté.


## Animation 3D continue du master complet

Le mode `--3d-studio` utilise les 101 cartes Blender fixes, puis un lent mouvement numérique. Pour produire une caméra et un premier plan 3D animés, l’étape Blender séparée ci-dessous échantillonne chaque scène à 2 i/s; FFmpeg interpole le mouvement à 5 i/s puis livre une cadence constante de 25 i/s. Les répétitions entre images interpolées ne sont pas des images réellement rendues par Blender. Le moniteur de studio reste dominant et les mouvements ne réalisent pas encore l’alternance complète entre macros, vues en coupe et plans systémiques de la direction artistique.

```sh
"/Applications/Blender.app/Contents/MacOS/Blender" --background --python scripts/render_documentary_animation.py -- --export-dir exports/documentaire-complet
uv run python scripts/render_documentary.py --3d-animation
ffprobe -v error -show_format -show_streams exports/documentaire-complet/documentaire-complet.mp4
shasum -a 256 exports/documentaire-complet/documentaire-complet.mp4
```

Le premier script vérifie la durée et les coupes du storyboard, génère `documentaire-motion.mp4` ainsi qu’un rapport. Le second assemble narration, sous-titres, crédits et sound design dans le master et remesure le son après AAC. Il écrit le rapport final, le ffprobe JSON et le SHA-256. Les fichiers d’export restent locaux et ignorés par Git. Une revue automatisée de fichiers ou quelques images ne vaut ni écoute ni visionnage humain; `human_audio_review`, `human_visual_review` et `editorial_review` restent en attente jusque-là.

Si le proxy animé complet existe déjà et que seul l’assemblage doit être repris, il est possible de le réutiliser après validation de sa durée, de sa résolution et de son nombre d’images :

```sh
"/Applications/Blender.app/Contents/MacOS/Blender" --background --python scripts/render_documentary_animation.py -- --export-dir exports/documentaire-complet --assemble-existing-proxy
uv run python scripts/render_documentary.py --3d-animation
```
