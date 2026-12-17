# Carnet des sources • 16 décembre 2026

Les identifiants ci-dessous relient chaque séquence à une source. Les rapports des plateformes sont des déclarations de parties prenantes. Les pièces internes citées par ces entreprises ne sont pas toutes publiques.

## Sources consultées

- **A** · [Anthropic, 15 décembre](https://www.anthropic.com/news/disrupting-deceptive-recruitment-russia). Sections Recruitment pipeline and tactics, The OneClickVisa app, The operation’s payment flows et Contact with the FSB. Accès aux observations publiées et aux illustrations, pas aux journaux privés originaux.
- **M** · Déclaration de Meta reproduite dans A, section How Meta platforms were used. [Page distincte](https://transparency.meta.com/recent-updates/reporting-deceptive-recruitment-network-across-tech-platforms) inaccessible lors de notre consultation. Ne pas compter les deux publications comme deux confirmations.
- **O** · [OpenAI, décembre](https://oai.link/disrupting-deceptive-war-recruitment-russia). Key takeaways et Target’s view. Comparer les périmètres avant de compter les pays ou les personnes. Un témoignage publicitaire reproduit dans le rapport reste un objet d’enquête.
- **I** · [INPACT / All Eyes on Wagner, 15 décembre](https://alleyesonwagner.org/2026/12/15/stalking-you-to-death/). L’équipe décrit un contact en février, une inscription sur émulateur et l’étude de la version 1.2.98. Anthropic lui a transmis des éléments. Distinguer leurs observations propres des pièces partagées.
- **Z** · [CITE Zimbabwe, reportage sur les familles et les rapatriements](https://cite.org.zw/zim-arrests-russia-recruiters-struggles-to-repatriate-deceased/). Contexte local. Aucun rattachement individuel à la cohorte de septembre établi ici.
- **J** · [Commission d'enquête indépendante de l'ONU sur l'Ukraine, rapport A/81/440](https://digitallibrary.un.org/record/4132541/files/A_81_440-EN.pdf). Constate des recrutements d'hommes étrangers par de fausses promesses d'emploi et de rémunération, dans plusieurs pays; contexte général distinct de l'opération OneClickVisa. Ne pas attribuer les cas du rapport à Skala.

## Pièces techniques téléchargées

- **D** · [CSV et STIX](https://assets.claude.com/75a49f7dab893ae591e509fb1603a791255d61ea.zip) · SHA-256 du ZIP `ef3524b2caf8991a2fe29af6d43d7dc7db77703daff8232084681f41dd958699`.
- **Y** · [Règle YARA](https://assets.claude.com/a7e20869b15c9d21dbed8dc5ab20224257df0d39.zip) · SHA-256 du ZIP `fbfce65714231398fb2a1ee8957cf116a850430ea22ae33b9b0b7b4c27fec706`. Inventaire uniquement. Aucun test de détection effectué.

Pour reproduire le rapprochement, enregistrer D hors du dépôt et exécuter `python3 scripts/audit_indicators.py /chemin/vers/archive.zip`. Le script vérifie l’empreinte de cette édition et compare les identifiants, sans ouvrir de connexion ni extraire les fichiers sur disque. Comparer à [audit.json](audit.json). Les empreintes identifient les copies étudiées. Elles ne constituent pas une signature de l’éditeur.

## Lectures à vérifier avant citation

[INPACT en février](https://alleyesonwagner.org/2026/02/11/the-business-of-despair/) · [The Insider](https://theins.press/en/inv/289429) · [Amnesty International](https://www.amnesty.org/en/latest/news/2026/09/russia-recruitment-foreign-nationals-human-trafficking/). Contrôler les sources originales, la traduction et le lien éventuel avec Skala. Éviter de transposer une qualification juridique ou un témoignage d’une autre affaire.

## Complément de reprise

Le [rapport O est accessible directement](https://disrupting-deceptive-war-recruitment-russia.openai.chatgpt.site/). Une [réponse de Skala rapportée par Reuters](https://www.investing.com/news/stock-market-news/russian-firm-used-ai-to-lure-foreign-men-to-fight-in-ukraine-ai-companies-say-5088020) complète le dossier contradictoire. Voir [la note de périmètres et de contradiction](contradiction-et-perimetres.md) avant montage d'E06/E07/E09.
