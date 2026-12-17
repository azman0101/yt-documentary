import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from narration import extract, extract_voiceover, extract_documentary, normalize, segments, digest, scores, subtitle_units, generate_tts
from unittest.mock import Mock

class NarrationTests(unittest.TestCase):
    def test_voice_design_config_uses_voice_design_api_without_speaker(self):
        model=Mock()
        expected=[object()]
        model.generate_voice_design.return_value=iter(expected)
        cfg={'mode':'voice_design','model':'mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit',
             'language':'French','instruct':'Narrateur documentaire','temperature':0.7}
        result=generate_tts(model,'Une phrase.',cfg,180)
        self.assertEqual(result,expected)
        model.generate_voice_design.assert_called_once_with(text='Une phrase.',language='French',
            instruct='Narrateur documentaire',temperature=0.7,max_tokens=180)
        model.generate_custom_voice.assert_not_called()

    def test_extract_excludes_instructions(self):
        self.assertEqual(extract('# Titre\n## Pilote • texte\n\nBonjour.\n\n## Montage\nNe pas lire.'),'Bonjour.\n')
        with self.assertRaises(ValueError): extract('Aucun pilote')
        with self.assertRaises(ValueError): extract('## Pilote\n| Instruction |')
    def test_extract_chapter_voiceover_excludes_montage_notes(self):
        source='## Après le pilote : voix off proposée\n\nUn chiffre peut être une promesse.\n\n## Plans à fabriquer\nNe pas lire.'
        self.assertEqual(extract_voiceover(source),'Un chiffre peut être une promesse.')
        with self.assertRaises(ValueError): extract_voiceover('## Images et son\nPas de voix off.')
    def test_boundaries_and_context(self):
        rules=[{'term':'Scaler','replacement':'Scaleur','context':'GPU'}]
        self.assertEqual(normalize('GPU Autoscaler Scaler',rules)[0],'GPU Autoscaler Scaleur')
        self.assertEqual(normalize('Scaler',rules)[0],'Scaler')
    def test_cache_is_local(self):
        old=[digest({'text':x,'seed':42}) for x in segments('Bonjour. Au revoir.')]
        new=[digest({'text':x,'seed':42}) for x in segments('Salut. Au revoir.')]
        self.assertNotEqual(old[0],new[0]); self.assertEqual(old[1],new[1])
    def test_long_sentences_split_into_subtitle_sized_units(self):
        text='Cette phrase longue dépasse la limite de lecture, puis la suite reste distincte et lisible sur deux lignes.'
        parts=segments(text)
        self.assertGreater(len(parts),1)
        self.assertTrue(all(len(subtitle_units(part))==1 for part in parts))
        self.assertEqual(' '.join(parts),text)
    def test_qa_detects_omission(self):
        self.assertEqual(scores('Un mot.','un mot')['wer'],0)
        self.assertEqual(scores('un deux trois','un trois')['wer'],1/3)

if __name__=='__main__': unittest.main()

class IntegrationTests(unittest.TestCase):
    def test_committed_script_is_exact(self):
        root=Path(__file__).resolve().parents[1]
        text=(root/'editorial/pilote.txt').read_text()
        self.assertEqual(text,extract((root/'editorial/conducteur.md').read_text()))
        self.assertNotIn('##',text)
        self.assertNotIn('Montage',text)
    def test_full_documentary_includes_opening_and_all_chapters(self):
        sections=extract_documentary()
        self.assertEqual(len(sections),12)
        self.assertEqual(sections[0][0],'Ouverture')
        self.assertTrue(sections[1][0].startswith('Chapitre 1'))
        self.assertTrue(sections[-1][0].startswith('Chapitre 11'))
        self.assertTrue(all(body.strip() and '##' not in body for _,body in sections))
    def test_seed_and_revision_change_signal_key(self):
        base={'text':'Bonjour','revision':'abc','seed':42}
        self.assertNotEqual(digest(base),digest({**base,'seed':43}))
        self.assertNotEqual(digest(base),digest({**base,'revision':'def'}))
    def test_disabled_hypothesis_preserves_text(self):
        self.assertEqual(normalize('INPACT',[{'term':'INPACT','replacement':'Impact','enabled':False}]),('INPACT',[]))

class NumberNormalizationTests(unittest.TestCase):
    def test_equivalent_numbers(self):
        self.assertEqual(scores('treize mille cinq cent sept dollars','13.507 dollars')['wer'],0)
        self.assertEqual(scores('treize mille cinq cent sept dollars','13 507 dollars')['wer'],0)
        self.assertEqual(scores('deux mille vingt-six','2026')['wer'],0)
    def test_changed_amount_remains_an_error(self):
        self.assertGreater(scores('treize mille cinq cent sept dollars','13 508 dollars')['wer'],0)

    def test_brand_spacing_without_hiding_lexical_changes(self):
        self.assertEqual(scores('OneClickVisa','One Click Visa')['wer'],0)
        self.assertGreater(scores('OneClickVisa','One Click Pizza')['wer'],0)
