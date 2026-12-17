# Concept d'ouverture 3D

`scripts/render_opening_3d.py` construit le téléphone reconstitué, le solde de 13 507 $, le cadenas et une annotation sourcée INPACT. Le mouvement est un lent travelling avant sur cinq secondes. Les objets et matériaux sont originaux ; l'écran est explicitement présenté comme une reconstitution.

## Rendu local observé

- Blender 4.5.3 LTS, moteur Workbench, 1920 × 1080, 25 images/s, 125 images, H.264, durée ffprobe 5,0 s.
- Workbench a été retenu parce que Cycles prenait 29 s pour la première image à 32 échantillons ; Eevee faisait planter la sélection du backend Metal sur cette installation. Le rendu obtenu est une prévisualisation 3D stylisée, pas encore la finition réaliste de référence.
- Une image centrale a été inspectée : le texte et les objets sont lisibles, sans chevauchement manifeste. Le plan est muet ; il doit être monté sous la nouvelle narration et recevoir les sous-titres appropriés.
- Le MP4, le fichier `.blend` et les voix de comparaison restent dans `exports/`, ignorés par Git.

Commande depuis la racine du dépôt :

```sh
OPENING_PREVIEW=0 /Applications/Blender.app/Contents/MacOS/Blender \
  --background --factory-startup --threads 4 --python scripts/render_opening_3d.py
```

Sans `OPENING_PREVIEW=0`, le script rend une image de contrôle à `exports/opening-3d/preview.png`.

## Extension 3D synchronisée sur tout le pilote

`scripts/render_pilot_3d.py` reprend chaque infographie et sa durée depuis `exports/manifest.json`, la place sur un écran matériel dans un studio sombre, puis anime un travelling très lent. Le rendu révisé suit les 23 segments du pilote et le générique de quatre secondes : 2 661 images à 25 i/s, soit 106,44 secondes.

La première image est construite comme un écran d'enquête, avec dossiers physiques latéraux, socle, matériaux anthracite, liserés bleu froid et accents ambre. Les illustrations dessinées pour l'enquête restent présentées comme reconstitutions. Ce traitement apporte une scène 3D cohérente au pilote, mais les informations détaillées demeurent sur un écran plat et le rendu Workbench reste stylisé : ce n'est pas encore une animation 3D photoréaliste avec des objets indépendants pour chaque preuve.

Commande de rendu avec Blender 4.5 :

```sh
/Applications/Blender.app/Contents/MacOS/Blender \
  --background --factory-startup --threads 4 \
  --debug-gpu-force-workarounds --python scripts/render_pilot_3d.py
```

Le contournement GPU est requis sur l'installation macOS testée. Blender peut émettre des avertissements Metal ; rediriger la sortie vers un journal local si nécessaire. Pour muxer les éléments validés :

```sh
ffmpeg -i exports/pilot-3d-full.mp4 -i exports/narration.wav \
  -i exports/pilote.srt -map 0:v -map 1:a -map 2:s \
  -af 'volume=-0.5dB,apad=pad_dur=4' -t 106.44 \
  -c:v copy -c:a aac -b:a 192k -c:s mov_text \
  -metadata:s:s:0 language=fra -movflags +faststart exports/pilote-3d.mp4
```

Le rendu local `exports/pilote-3d.mp4` est en 1920 × 1080, 25 i/s, 106,44 s avec H.264, AAC et sous-titres mov_text. Mesure après encodage : −16,76 LUFS, −1,72 dBTP, LRA 4,10 LU. Les alertes automatiques générales sont nulles ; Whisper rend « Skala » comme « Scala » et « Reuters » comme « Roytez » dans les transcriptions de segments. Cela ne permet pas de trancher la prononciation. Le carton de fin liste Anthropic, OpenAI, INPACT et Reuters. Aucune écoute humaine ni validation esthétique n'est revendiquée.
