import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import ab_test

class AbTests(unittest.TestCase):
    def test_excerpt_is_taken_from_pilot_and_contains_sensitive_terms(self):
        text=ab_test.excerpt_text()
        for term in ('OneClickVisa','Anthropic','quinze mille'):
            self.assertIn(term,text)
        self.assertNotIn('#',text)
    def test_pause_parsing_ignores_short_pauses(self):
        log='silence_duration: 0.10\nsilence_duration: 0.40\nsilence_duration: 1.25'
        self.assertEqual(ab_test.pauses(log),{'count':2,'longest':1.25,'total':1.65})
    def test_blind_page_hides_engine_names(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'x.flac';f.write_bytes(b'fLaC')
            html=ab_test.page([('A',f),('B',f)],'Bonjour')
            self.assertNotIn('google',html.lower());self.assertIn('Piste B',html)
