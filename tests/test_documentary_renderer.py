import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from render_documentary import (  # noqa: E402
    caption_ranges, prepare_title_and_credits, quantized_durations, stamp, visual_kind, wrap_caption,
)


class DocumentaryRendererTests(unittest.TestCase):
    def test_3d_title_and_credits_are_not_replaced_by_flat_cards(self):
        with tempfile.TemporaryDirectory() as directory:
            opening = Path(directory) / 'title.png'
            credits = Path(directory) / 'credits.png'
            opening.write_bytes(b'blender title')
            credits.write_bytes(b'blender credits')
            prepare_title_and_credits({}, True, opening, credits)
            self.assertEqual(opening.read_bytes(), b'blender title')
            self.assertEqual(credits.read_bytes(), b'blender credits')

    def test_subtitles_keep_editorial_wording_and_follow_measured_intervals(self):
        editorial = "Sur cet écran, la somme s'affiche. Le paiement reste inconnu."
        words = [
            {'word': token, 'start': index * .3, 'end': (index + 1) * .3}
            for index, token in enumerate("Sur cet écran la somme s'affiche Le paiement reste inconnu".split())
        ]
        cues = caption_ranges(editorial, words, 3.5)
        self.assertEqual([cue[2] for cue in cues], ["Sur cet écran, la somme s'affiche.", 'Le paiement reste inconnu.'])
        self.assertGreaterEqual(cues[0][0], 0)
        self.assertLessEqual(cues[-1][1], 3.5)
        self.assertLessEqual(cues[0][1], cues[1][0])

    def test_caption_lines_stay_at_two_lines_maximum(self):
        self.assertLessEqual(len(wrap_caption('Un solde affiché ne prouve pas qu’un paiement a été effectué.')), 2)

    def test_chapter_visuals_have_distinct_evidence_compositions(self):
        self.assertEqual(visual_kind(0, ''), 'phone')
        self.assertEqual(visual_kind(2, ''), 'regional')
        self.assertEqual(visual_kind(4, ''), 'app')
        self.assertEqual(visual_kind(6, ''), 'sources')
        self.assertEqual(visual_kind(10, ''), 'media')

    def test_storyboard_cues_select_the_matching_evidence_composition(self):
        examples = [
            (0, 'Plan stable sur la réponse de Skala rapportée par Reuters ; sans effet accusatoire.', 'response'),
            (2, 'Date du reportage CITE à l’écran ; nombres associés à « selon les autorités ».', 'timeline'),
            (3, 'Afficher séparément les cinq unités : dépenses / contacts / dossiers / passeports / installations.', 'funnel'),
            (6, 'Trois colonnes distinctes : évaluation Anthropic / observations OpenAI / réponse de Skala à Reuters.', 'sources'),
            (7, 'Une chaîne d’outils où chaque nœud est nommé et attribué : CRM, messagerie, tableur, modèle.', 'ai'),
            (8, 'Promesse au candidat / montants prévus / paiement confirmé par preuve bancaire.', 'flows'),
            (8, 'Dernière colonne étiquetée « non établi dans les sources publiées », pas zéro.', 'flows'),
            (9, 'Frise à quatre étapes avec dénominateurs et qualificatifs.', 'timeline'),
            (10, 'Comparaison de titres, dates de création de domaines et modèles de pages.', 'media'),
            (4, 'Carton constant « reconstitution » pour les interfaces créées pour le film.', 'app'),
            (11, "Retour à l'application reconstituée, puis retrait progressif des couches d'attribution.", 'app'),
            (11, 'Ressources d’aide seulement si elles sont vérifiées par pays et version datée.', 'sources'),
            (2, 'Pas de photographie de victime sans vérification de contexte.', 'limits'),
            (4, '2 · Permissions qui s’allument une à une, chacune avec attribution.', 'app'),
            (1, '1 · Solde et cadenas redessinés ; reconstitution permanente.', 'phone'),
        ]
        for chapter, cue, expected in examples:
            with self.subTest(chapter=chapter, cue=cue):
                self.assertEqual(visual_kind(chapter, cue), expected)

    def test_timestamp_uses_srt_milliseconds(self):
        self.assertEqual(stamp(65.432), '00:01:05,432')

    def test_video_cut_rounding_does_not_accumulate_drift(self):
        durations, errors = quantized_durations([.157, .163, 2.013, 1.997], 25)
        self.assertAlmostEqual(sum(durations), round(4.33 * 25) / 25)
        self.assertLessEqual(max(errors), .02)


if __name__ == '__main__':
    unittest.main()
