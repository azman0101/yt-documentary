# Rendu audiovisuel complet

Le storyboard complet est converti en un master vidéo local à partir des 101 segments narrés, du manifeste Whisper et des scènes éditoriales de chapitre. Le rendu crée des panneaux d'enquête originaux, un titre de cinq secondes, un générique de huit secondes, 572 sous-titres français et une piste de narration AAC. Les masters WAV et FLAC sans perte restent disponibles à côté de la vidéo.

Les compositions différencient téléphone, documents, réseau, chronologie et limites. Les interfaces simulées portent « Reconstitution » ; les autres infographies portent « Schéma original ». Les sources affichées dans un plan sont des références de chapitre, et les attributions précises restent dans le conducteur et les sous-titres. Aucun média n'est présenté comme une pièce authentique.

```sh
uv run python scripts/build_documentary_storyboard.py
"/Applications/Blender.app/Contents/MacOS/Blender" --background --python scripts/render_documentary_3d.py -- --export-dir exports/documentaire-complet
uv run python scripts/render_documentary.py --3d-studio
```

Le renderer Blender place les panneaux de preuve sur un moniteur physique dans un studio sombre, avec des objets d'enquête abstraits propres au chapitre et un léger déplacement d'axe entre les segments. L'assemblage préserve également les rendus Blender du titre et du générique, puis applique aux images fixes un très lent zoom et panoramique numérique continu. Ce mouvement ne constitue pas encore une animation 3D continue des objets. Pour un parcours sans GPU ou sans Blender, `uv run python scripts/render_documentary.py` génère les infographies originales en plein cadre.

Le mix comporte un stem `sound-design.wav` généré de manière déterministe par `scripts/sound_design.py` : nappe de studio très faible et effets synthétiques brefs seulement aux changements de mécanisme visuel. Ce sont des sons d'illustration originaux, pas des enregistrements de terrain ni des preuves. `sound-design.json` consigne les instants, les scènes, la provenance et le statut de revue humaine. Le stem reste disponible séparément; le FLAC de narration reste intact. Le mix AAC est remesuré après encodage et la revue d'écoute demeure `pending`.

Les sorties sont dans `exports/documentaire-complet/` : `documentaire-complet.mp4`, `documentaire.srt`, `render-report.json`, `ffprobe-documentaire.json`, `documentaire-complet.sha256`, `sound-design.wav`, `sound-design.json`, les 101 images infographiques sous `visuals/`, leurs rendus Blender sous `visuals-3d/` et `contact-sheet-chapters-3d.jpg`. Les exports sont locaux et ignorés par Git.

Le rendu vérifie le reçu d'intégrité de la narration, les 101 fichiers audio, la complétude du manifeste, la cohérence du conducteur, les dimensions 1920 × 1080, 25 i/s, les pistes H.264/AAC/mov_text, la durée, la sonie intégrée et le true peak AAC. La dernière mesure s'effectue après compression : la cible est −16 LUFS ±1 et au plus −1,5 dBTP.

Le rapport maintient l'écoute humaine, l'appréciation visuelle et la revue éditoriale en attente. Le rendu et les vérifications automatiques ne remplacent pas ces validations perceptuelles. Ce master de travail n'est pas publié.


### Rendu animé avec caméra 3D continue

Après le rendu des cartes 3D, `scripts/render_documentary_animation.py` génère un travelling continu depuis Blender. À 2 images d'échantillonnage par seconde, la caméra et le pivot des objets de premier plan suivent des courbes lentes en 3D. Les images échantillonnées sont maintenues jusqu'à la cadence de livraison constante de 25 i/s, sans interpolation optique : celle-ci dédoublait ponctuellement les textes et les détails de preuve. Le mouvement est subtil et doit encore être évalué en visionnage humain; la priorité est de conserver ces éléments lisibles. Les durées de chaque plan restent celles du manifeste et le nombre final d'images est quantifié à 25 i/s. Les images répétées entre échantillons ne remplacent pas une revue visuelle des mouvements et des textes fins.

```sh
"/Applications/Blender.app/Contents/MacOS/Blender" --background --python scripts/render_documentary_animation.py -- --export-dir exports/documentaire-complet
uv run python scripts/render_documentary.py --3d-animation
# Reuse a complete proxy without repeating Blender samples:
"/Applications/Blender.app/Contents/MacOS/Blender" --background --python scripts/render_documentary_animation.py -- --export-dir exports/documentaire-complet --assemble-existing-proxy
```

Le renderer conserve un proxy 2 i/s et un rapport d'animation. Le master animé maintient les images source jusqu'à 25 i/s pour éviter de déformer les textes. Vérifier les plans et les coupes, puis garder la revue visuelle humaine à `pending` jusqu'au visionnage réel. La variante `--3d-studio` reste disponible.


### Reprise à partir des échantillons présents

Après avoir rendu à nouveau toute scène dont la carte ou la durée a changé, le helper vérifie que chaque échantillon de mouvement requis existe, reconstruit le proxy avec les durées du manifeste, puis produit le master animé :

```sh
"/Applications/Blender.app/Contents/MacOS/Blender" --background --python scripts/render_documentary_animation.py -- --export-dir exports/documentaire-complet --assemble-existing-samples --keep-samples
uv run python scripts/render_documentary.py --3d-animation
```

Le proxy est encodé sans images B afin que la durée du conteneur corresponde à la chronologie vidéo. `--keep-samples` conserve les images sources si l’assemblage doit être repris.
