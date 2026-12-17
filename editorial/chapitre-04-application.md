# Chapitre 4 — L'application et les permissions

Brouillon de fabrication. Les observations d'INPACT sur émulateur et l'analyse statique d'Anthropic sont distinctes. Ni l'une ni l'autre ne montre ce qui s'est passé sur chaque téléphone.

## Voix off proposée

L'étape suivante quitte le réseau social pour le téléphone. OneClickVisa distribuait son application Android en dehors de Google Play.

INPACT a installé l'application sur un émulateur, un téléphone virtuel. Les journalistes décrivent une douzaine d'accords autour des visas, de l'assurance, du préfinancement et des comptes bancaires, qui désignaient la société indonésienne PT Perdagangan Terbaik Indonesia comme contrepartie. Les pièces bancaires étaient illisibles. Selon INPACT, la personne jointe au numéro indiqué ignorait OneClickVisa, disait que sa société n'existait plus et évoquait une usurpation. Nous n'avons authentifié ni les accords ni ce récit. INPACT n'a pas transmis de photo de passeport pour franchir l'étape de vérification d'identité et n'a pas identifié le service bancaire derrière le portefeuille.

Le tableau de bord affichait un solde verrouillé, une carte virtuelle et un portefeuille en cryptomonnaie. L'image d'un solde ne permet pas de savoir qui a déposé les fonds ni si cette somme était disponible sur un compte. Dans son rapport, Anthropic dit ne pas avoir déterminé l'origine initiale de l'argent.

INPACT a aussi analysé la version 1.2.98 du logiciel. L'équipe rapporte que l'application pouvait lire des messages, des journaux d'appels et des contacts, activer le microphone ou les caméras, prendre des captures d'écran et transmettre la position. Anthropic dit avoir examiné une copie du fichier d'installation et décrit des capacités de suivi et d'accès à certaines données du téléphone.

Dans son analyse, INPACT décrit une couche visible de portail de voyage et un système distant capable de recevoir des commandes. L'équipe indique que l'application enregistrait la position à intervalles réguliers, environ toutes les deux minutes, dans la version examinée. Les journalistes rapportent aussi des fonctions destinées à empêcher certaines tentatives de désinstallation.

De son côté, Anthropic dit avoir analysé statiquement une copie de l'application. Son rapport compte trente-cinq commandes déclenchant vingt-six actions, parmi lesquelles consulter la position, les journaux d'appels et les SMS, voir les applications installées, prendre des photos et des captures d'écran, ou enregistrer du son. Le rapport décrit des capacités du programme ; il ne fournit pas un journal montrant lesquelles ont été appelées sur chaque appareil.

Les deux équipes ont donc observé des pièces du même logiciel par des méthodes différentes. INPACT a installé une version sur un émulateur et a analysé son fonctionnement. Anthropic a examiné le code d'un fichier d'installation. Leurs rapports se recoupent sur plusieurs capacités, mais ils ne constituent pas une observation continue de chaque candidat.

Lors de son installation de test, INPACT rapporte que Play Protect a bloqué l'application en invoquant l'accès à des données sensibles. Ce résultat décrit cette tentative sur l'émulateur ; il ne signifie pas que tous les téléphones l'auraient bloquée. La politique de confidentialité disait que les données ne seraient pas revendues, tout en prévoyant des partages avec des prestataires d'hébergement, de paiement, de communication, des centres de visa et des « organisations partenaires ». Ces partenaires n'étaient pas nommés et aucune limite géographique n'était précisée.

Une politique décrit ce que l'éditeur dit pouvoir faire ; elle ne prouve pas qu'un transfert précis a eu lieu. De même, une permission affichée, une capacité repérée dans le code et une commande effectivement exécutée sur un appareil sont trois niveaux de preuve différents. Notre séquence doit les garder visibles au lieu de les fondre dans une seule animation de téléphone espionné.

Une capacité dans le code n'est pas la preuve que chaque fonction a été activée contre chaque personne. Nous n'avons aucun téléphone de candidat à examiner. La démonstration montrera les permissions et les commandes documentées, avec les versions et les sources à l'écran ; elle ne simulera pas l'espionnage d'un utilisateur réel.

L'application rassemble donc deux promesses : faciliter un voyage et gérer des démarches. Les analyses publiées décrivent aussi des capacités de collecte qui dépassent ce qu'un candidat pouvait comprendre à partir d'une simple offre d'emploi.

## Images et son

- Téléphone virtuel neutre, étiqueté « émulateur INPACT » ; aucune donnée personnelle réelle.
- Permissions qui s'allument une à une, chacune avec attribution à la version et à la source.
- Séparer l'écran d'un solde affiché du diagramme conceptuel d'un compte bancaire ; ne dessiner aucun transfert réel.
- Documents illisibles représentés par des blocs neutres, jamais par de fausses clauses ou signatures.
- Carton constant « reconstitution » pour les interfaces créées pour le film.

## Réserves de montage

INPACT a testé une version et indique ce qu'elle a observé sur émulateur ; son analyse statique décrit des possibilités du code. Anthropic rapporte une analyse distincte de l'application. Ne pas conclure que toutes les permissions ont servi, que des données d'une personne ont été consultées, ou que les fonds du solde ont été déposés. L'origine de l'argent et son versement restent inconnus dans les éléments publiés.

**Sources :** I, sections « Joining the Russian Army? » et « Stalking you to death », version 1.2.98 ; A, « The OneClickVisa app » et « Payment flows ».
