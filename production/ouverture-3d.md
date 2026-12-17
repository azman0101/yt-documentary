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
