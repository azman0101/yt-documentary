"""Validate first-run behavior without any pre-existing media."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import render_pilot

class FirstRunTests(unittest.TestCase):
    def test_missing_narration_is_explained(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(render_pilot,'OUT',Path(tmp)/'exports'), patch.object(sys,'argv',['render_pilot.py']):
                with self.assertRaisesRegex(SystemExit,'Narration absente'):
                    render_pilot.main()
    def test_missing_audio_is_explained(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'exports';out.mkdir();(out/'manifest.json').write_text('[]')
            with patch.object(render_pilot,'OUT',out), patch.object(sys,'argv',['render_pilot.py']):
                with self.assertRaisesRegex(SystemExit,'narration.wav'):
                    render_pilot.main()
