"""Audit offline du ZIP Anthropic. Aucune valeur individuelle en sortie."""
import csv
import hashlib
import io
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path

data = Path(sys.argv[1]).read_bytes()
if hashlib.sha256(data).hexdigest() != "ef3524b2caf8991a2fe29af6d43d7dc7db77703daff8232084681f41dd958699":
    sys.exit("Archive différente de l'édition étudiée. Vérifier la provenance.")
with zipfile.ZipFile(io.BytesIO(data)) as archive:
    prefix = "gtg23003_deceptive_russian_recruiting_"
    rows = list(csv.DictReader(io.StringIO(archive.read(prefix + "indicators.csv").decode("utf-8-sig"))))
    objects = json.loads(archive.read(prefix + "stix2.json"))["objects"]

ids = [o["id"] for o in objects if o["type"] == "indicator"]
csv_ids = {row["id"] for row in rows}
common = csv_ids.intersection(ids)
only = [row for row in rows if row["id"] not in common]
print(json.dumps({
    "csv_rows": len(rows), "csv_unique": len(csv_ids),
    "stix_indicators": len(ids), "stix_unique": len(set(ids)),
    "common": len(common), "stix_only": len(set(ids) - csv_ids),
    "csv_only_types": Counter(r["type"] for r in only),
    "csv_only_handling": Counter(r["handling"] for r in only),
    "common_handling": Counter(r["handling"] for r in rows if r["id"] in common),
}, sort_keys=True, indent=2))
