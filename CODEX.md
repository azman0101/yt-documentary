# Mission de reprise locale

Tu travailles dans le clone local de yt-documentary sur macOS Apple Silicon. Exécute toi-même les étapes ci-dessous. L’utilisateur souhaite uniquement intervenir si un secret manque ou si une autorisation est réellement indispensable. Continue les étapes indépendantes en cas de blocage. Réponds en français.

## Démarrage

Inspecte git status, la branche, les changements et les consignes locales. Préserve les travaux existants. Synchronise main en avance rapide si possible. Lis README.md, research/, editorial/conducteur.md, pyproject.toml et .github/workflows/check-tts.yml. Utilise uv et FFmpeg. Tiens un journal local dans private/. Garde toute donnée sensible hors Git et hors journaux CI. Vérifie les fichiers suivis et le diff indexé avant chaque commit. Ne publie que code, méthode et textes publics relus, jamais les pièces brutes, identités, jetons, voix privées ou chemins personnels.

## Première livraison autonome

1. Exécute uv sync --locked puis uv run python scripts/check_metal.py dans ce clone. Vérifie que le Python du projet importe MLX. Inspecte les versions de FFmpeg et les encodeurs disponibles. Développe une commande de diagnostic reproductible.
2. Extrais uniquement le texte commun du pilote vers un fichier versionné. Ajoute des tests pour exclure titres et instructions. Conserve une empreinte du texte. Crée un adaptateur local Qwen3-TTS via MLX Audio. Vérifie les versions, la licence et le modèle français réellement disponibles avant installation. Isole les dépendances conflictuelles. Commence par deux phrases, puis produis le pilote complet avec une voix de catalogue, sans clonage.
3. Pour Google Cloud TTS, réutilise la fédération OIDC existante via une action manuelle séparée, permissions minimales. Le test existant ne lit que le catalogue. Utilise les variables GitHub existantes, sans clé JSON. Vérifie quota et coût avant synthèse. Ne lance aucune dépense non autorisée. Aucun accès aux secrets depuis une contribution externe.
4. Si le CLI Colab et les ADC dédiés sont disponibles localement, utilise une session T4 temporaire pour le même texte et la même voix Qwen si compatible. Vérifie le transfert effectif des fichiers audio avant libération, avec nettoyage garanti et délai maximal. Ne copie aucun jeton dans le dépôt. Si les crédits ne sont pas autorisés, prépare le test et poursuis en local.
5. Pour chaque piste, relever modèle, version, voix, durée audio, temps de génération hors téléchargement, mémoire si mesurable, coût connu et erreurs de prononciation à examiner. Conserver les originaux et des copies à niveau comparable. Ne pas inventer d’écoute ni de résultat. Produire un tableau comparatif et une page locale d’écoute à l’aveugle.
6. Monter un pilote d’environ 90 secondes en 1080p avec FFmpeg ou Remotion. Synchroniser les plans sur le son réel. Créer sous-titres SRT, cartouches de source, mentions de reconstitution et générique. Vérifier avec ffprobe, contrôler les images aux coupes et les niveaux sonores. Si la voix manque, réaliser une maquette muette explicitement identifiée. Conserver les rendus dans exports/.

## Enquête et suite du film

Reproduis l’audit du ZIP officiel selon research/sources.md. Travaille hors ligne sur les indicateurs, sans contacter les systèmes répertoriés. Vérifie les pistes E01 à E12 dans des sources publiques et conserve un registre des preuves, dates, contradictions, dépendances et droits. Ne jamais fabriquer de témoignage. Prépare les questions de droit de réponse sans les envoyer. Sépare les notes privées des synthèses publiques.

Développe ensuite le scénario complet, la liste des plans, les graphiques et le montage chapitre par chapitre. Ne publie pas la vidéo et ne contacte personne sans accord. Termine chaque session par les liens vers les livrables, les tests réellement exécutés, les blocages précis et le prochain travail autonome. Aucun secret en clair dans la conversation.
