import subprocess
import sys
import unittest
from pathlib import Path
from app.schemas import LookCreateRequest, LookSnapshotSchema


class CatalogTest(unittest.TestCase):
    def test_generation(self):
        subprocess.run([sys.executable, str(Path(__file__).resolve().parents[2]/"design-catalog/generate.py"), "--check"], check=True)

    def test_legacy_and_bounds(self):
        old = {"left":[{"decor":"pearl","legacy":"old"}]}
        self.assertEqual(LookCreateRequest(name="old", nails=old).nails, old)
        item = dict(kind="gem",x=8,y=92,size=12,angle=-180)
        for nail in [{"ornaments":[item]*13},{"ornaments":[dict(item,x=7)]},
                     {"magnet":{"width":9}},{"finish":"fake"},{"magnet":{"x":float("nan")}}]:
            with self.assertRaises(ValueError):
                LookSnapshotSchema.model_validate({"nails":{"right":[nail]}})
        for data in [{"left":[{}]*6},{"studio_layout":{"right":{"5":{}}}}]:
            with self.assertRaises(ValueError):
                LookCreateRequest(name="bad",nails=data)
