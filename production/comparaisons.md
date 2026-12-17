# Comparaisons de narration

Même texte : `editorial/pilote.txt`, empreinte jointe. Conserver les originaux ; normaliser les copies à −16 LUFS, plafond −1,5 dBTP. Comparer les moteurs avec des identifiants aveugles, puis révéler moteur et voix. La voix Ryan peut être utilisée sur les variantes Qwen MLX et CUDA ; Google utilise une autre voix, donc ce test ne mesure pas uniquement l'infrastructure.

## Google

`scripts/google_tts.py` fournit le nombre de caractères et l'estimation sans accès réseau par défaut. L'action manuelle `synthesize-google.yml` réutilise OIDC ; aucune clé JSON. Par défaut, budget nul et quota non vérifié : aucune synthèse. Au 17 décembre 2026, la page officielle indique 0 à 1 million de caractères Neural2 gratuits par mois, puis 16 USD par million; l'usage de Text-to-Speech exige tout de même que la facturation soit activée. [Tarification officielle](https://cloud.google.com/text-to-speech/pricing). L'estimation locale du texte de test pilote est 1 205 caractères, soit 0,01928 USD hors franchise. Le texte complet du documentaire représente environ 31 080 caractères, soit 0,49728 USD hors franchise; cette estimation n'est pas une facture et le nombre facturable dépend du texte réellement envoyé par requête. Le quota restant du projet et la facturation effective ne sont pas établis. Ne pas assimiler la franchise affichée à un crédit restant. L'action n'a pas été déclenchée et aucun appel API n'a été exécuté.

## Colab

La FAQ officielle précise que les GPU gratuits ne sont pas garantis, que disponibilité et limites varient, et que les notebooks gratuits peuvent fonctionner jusqu’à 12 h selon disponibilité et usage. Ces 12 h ne constituent donc ni une borne de facturation ni une promesse de session. [FAQ officielle Colab](https://research.google.com/colaboratory/faq.html).

CLI local 0.8.1 détecté. `colab run --timeout` mesure l'absence de sortie, pas la durée totale : ce n'est pas une borne de facturation. L'aide garantit la libération après exécution, mais pas la récupération automatique des fichiers ; ne pas lancer un simple `run` pour cet essai.

Protocole avant lancement : relever `colab usage` ; autoriser un budget d'unités ; créer une session nominative L4, avec T4 en repli seulement si l'échec est identifié comme une indisponibilité ; appliquer une borne de temps globale ; charger le modèle Qwen CustomVoice une fois ; envoyer le texte public ; récupérer FLAC et manifeste SHA-256 ; vérifier chaque empreinte localement ; arrêter cette seule session dans `finally`, puis relever la consommation. Un arrêt raté doit être signalé, jamais déclaré réussi. Les consommations concurrentes rendent le différentiel de compte non attribuable avec certitude.

Aucun runtime créé durant cette reprise. Le benchmark CUDA et l'orchestration complète restent à exécuter après autorisation de crédits. Ne pas publier de valeur RTF T4 issue d'un exemple comme mesure du projet.

## Matrice à compléter

| Moteur | Voix | Durée | Génération hors téléchargement | RTF | Coût réel | Validation auditive |
|---|---|---|---|---|---|---|
| Qwen MLX 1.7B 8 bit | Ryan | exports/metrics.json | exports/metrics.json | manifeste par segment | électricité non mesurée | en attente |
| Google Neural2 | fr-FR-Neural2-B | non exécuté | non exécuté | non mesuré | inconnu | en attente |
| Qwen CUDA | Ryan | non exécuté | non exécuté | non mesuré | crédits non autorisés | en attente |

Optimisations futures : baseline lot 1 d'abord, puis 2/4/8 sur textes de longueur comparable. Mesurer mémoire, RTF, WER et écoute. Le repli OOM et les lots parallèles ne sont pas encore implémentés. Ne pas mélanger de voix de secours dans une même narration.
