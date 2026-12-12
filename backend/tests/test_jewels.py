import unittest
from app.tryon_design import _charms_for, _paint_nail
from app.jewels import CHARMS, jewel


class JewelTest(unittest.TestCase):
    def test_saved_layers(self):
        self.assertEqual(len(CHARMS), 80)
        self.assertEqual(len({jewel(k).tobytes() for k in CHARMS}), 80)
        items = [dict(kind=k, x=40, y=40, size=33, angle=30, flip=True, tone='gold') for k in CHARMS]
        charms = _charms_for({'ornaments': items})
        self.assertEqual(charms, items[:12])
        def render(parts):
            return _paint_nail('#551122','gloss','none','none',parts,'').tobytes()
        self.assertNotEqual(render(charms), render(charms[:-1]))
