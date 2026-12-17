import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from build_documentary_storyboard import (  # noqa: E402
    SOURCE_INFO, build_entries, chapter_metadata, source_ids, timecode, visual_cues,
)


class StoryboardTests(unittest.TestCase):
    def test_source_ids_keep_only_known_codes_in_order(self):
        note = 'A, rapport principal ; D, audit local ; R, réponse rapportée ; E11.'
        self.assertEqual(source_ids(note), ['A', 'D', 'R'])

    def test_visual_cues_read_chapter_bullets_and_plan_table(self):
        bullets = visual_cues('## Images et son\n- Carte sobre, sans personnes.\n- Source et date visibles.\n\n## Réserves')
        table = visual_cues('## Plans à fabriquer\n| Plan | Image | Appui |\n|---|---|---|\n| 1 | Solde redessiné | A |\n\n## Raccord')
        self.assertEqual(bullets, ['Carte sobre, sans personnes.', 'Source et date visibles.'])
        self.assertEqual(table, ['1 · Solde redessiné · A'])

    def test_entries_use_measured_cumulative_times_and_pending_reviews(self):
        chapters = {
            0: {'title': 'Ouverture', 'source_note': '', 'source_ids': ['A'],
                'visual_cues': ['Reconstitution du téléphone'], 'reserve': 'Aucun paiement établi.'},
        }
        rows = [
            {'key': 'one', 'chapter': 'Ouverture', 'duration': 2.5, 'editorial': 'Premier passage.',
             'audio': 'segments/one.flac', 'qa': {'human_review': 'pending'}},
            {'key': 'two', 'chapter': 'Ouverture', 'duration': 3.0, 'editorial': 'Deuxième passage.',
             'audio': 'segments/two.flac', 'qa': {'human_review': 'pending'}},
        ]
        entries, total = build_entries(rows, chapters)
        self.assertEqual([entry['start'] for entry in entries], [0, 2.5])
        self.assertEqual(entries[1]['end'], 5.5)
        self.assertEqual(entries[1]['source_ids'], ['A'])
        self.assertEqual(entries[1]['audio_review'], 'pending')
        self.assertEqual(total, 5.5)

    def test_timecodes_are_video_friendly_and_millisecond_precise(self):
        self.assertEqual(timecode(0), '00:00:00.000')
        self.assertEqual(timecode(65.432), '00:01:05.432')
        self.assertEqual(timecode(2010.45725), '00:33:30.457')

    def test_repository_has_visual_and_source_notes_for_every_chapter(self):
        chapters = chapter_metadata()
        self.assertEqual(set(chapters), set(range(12)))
        self.assertTrue(all(chapters[number]['visual_cues'] for number in chapters))
        self.assertTrue(all(source in SOURCE_INFO for meta in chapters.values() for source in meta['source_ids']))


if __name__ == '__main__':
    unittest.main()
