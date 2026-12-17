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
        self.assertEqual(visual_kind(4, ''), 'timeline')
        self.assertEqual(visual_kind(6, ''), 'ai')
        self.assertEqual(visual_kind(10, ''), 'limits')

    def test_timestamp_uses_srt_milliseconds(self):
        self.assertEqual(stamp(65.432), '00:01:05,432')

    def test_video_cut_rounding_does_not_accumulate_drift(self):
        durations, errors = quantized_durations([.157, .163, 2.013, 1.997], 25)
        self.assertAlmostEqual(sum(durations), round(4.33 * 25) / 25)
        self.assertLessEqual(max(errors), .02)


if __name__ == '__main__':
    unittest.main()
