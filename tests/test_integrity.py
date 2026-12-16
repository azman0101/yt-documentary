import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from artifact_integrity import write_receipt,verify_receipt

class IntegrityTests(unittest.TestCase):
    def test_stale_manifest_or_audio_cannot_pass(self):
        for changed in ['manifest.json','narration.wav','narration.flac','editorial.txt']:
            with self.subTest(changed=changed), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)
                for name in ['manifest.json','narration.wav','narration.flac','editorial.txt']:
                    (root/name).write_bytes(b'original')
                write_receipt(root,root/'editorial.txt')
                verify_receipt(root,root/'editorial.txt')
                (root/changed).write_bytes(b'changed')
                with self.assertRaisesRegex(SystemExit,'périmé'):
                    verify_receipt(root,root/'editorial.txt')
    def test_missing_receipt_is_not_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SystemExit):
                verify_receipt(Path(tmp),Path(tmp)/'editorial.txt')
