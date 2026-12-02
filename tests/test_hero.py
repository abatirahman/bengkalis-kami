"""tests/test_hero.py – Unit tests for Hero Carousel sharp vs blurred-backdrop & fallback."""
from __future__ import annotations
import os
import tempfile
import unittest
from types import SimpleNamespace

from PIL import Image

from app.config import HERO_MIN_SHARP_EDGE
from services.content_service import select_hero_items
from services.image_service import compose_hero_image


class TestHeroPipeline(unittest.TestCase):
    def test_sharp_branch_when_long_edge_meets_threshold(self) -> None:
        img = Image.new("RGB", (1600, 1200), (15, 61, 62))
        composed, mode = compose_hero_image(img, sharp_threshold=HERO_MIN_SHARP_EDGE)
        self.assertEqual(mode, "sharp")
        self.assertEqual(composed.size, (1920, 1080))
        self.assertEqual(composed.mode, "RGB")

    def test_blurred_backdrop_branch_when_long_edge_below_threshold(self) -> None:
        # Small 400x400 image -> blurred-backdrop, foreground capped at <=1.5x (600x600)
        img = Image.new("RGB", (400, 400), (217, 163, 52))
        composed, mode = compose_hero_image(img, sharp_threshold=HERO_MIN_SHARP_EDGE)
        self.assertEqual(mode, "blurred-backdrop")
        self.assertEqual(composed.size, (1920, 1080))
        self.assertEqual(composed.mode, "RGB")
        # Center pixel must retain foreground gold color, outer edge darkened blurred backdrop
        center_px = composed.getpixel((960, 540))
        edge_px = composed.getpixel((20, 20))
        self.assertGreater(center_px[0], 180)
        self.assertLess(edge_px[0], 160)

    def test_select_hero_items_diversity_and_summary_and_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            paths = {}
            specs = [
                ("sharp1", (1600, 900)),
                ("sharp2", (1200, 1600)),
                ("blur1", (800, 600)),
                ("blur2", (500, 500)),
                ("blur3", (640, 480)),
                ("blur4", (700, 500)),
                ("extra", (400, 300)),
            ]
            for name, sz in specs:
                p = os.path.join(tmp, f"{name}.jpg")
                Image.new("RGB", sz, (100, 120, 140)).save(p, "JPEG")
                paths[name] = p

            corrupt_path = os.path.join(tmp, "corrupt.jpg")
            with open(corrupt_path, "wb") as f:
                f.write(b"not-a-valid-jpeg")

            items = [
                SimpleNamespace(id=1, judul="A", kategori="sejarah", gambar=paths["sharp1"], hero_image=""),
                SimpleNamespace(id=2, judul="B", kategori="sejarah", gambar=paths["sharp2"], hero_image=""),
                SimpleNamespace(id=3, judul="C", kategori="tradisi", gambar=paths["blur1"], hero_image=""),
                SimpleNamespace(id=4, judul="D", kategori="kesenian", gambar=paths["blur2"], hero_image=""),
                SimpleNamespace(id=5, judul="E", kategori="makanan_khas", gambar=paths["blur3"], hero_image=""),
                SimpleNamespace(id=6, judul="F", kategori="pakaian_adat", gambar=paths["blur4"], hero_image=""),
                SimpleNamespace(id=7, judul="G", kategori="tradisi", gambar=paths["extra"], hero_image=""),
                SimpleNamespace(id=8, judul="Corrupt", kategori="sejarah", gambar=corrupt_path, hero_image=""),
            ]

            selected, summary = select_hero_items(items=items, max_items=6, precache=False)
            self.assertEqual(len(selected), 6)
            # All 5 categories represented + 2nd slot from sejarah (sharp2=1600px)
            self.assertEqual(
                summary,
                "hero: 6 used (2 sharp, 4 blurred-backdrop), 2 not featured",
            )

            # Empty selection fallback (max_items=0 forces empty primary selection)
            fb_selected, fb_summary = select_hero_items(items=items, max_items=0, precache=False)
            self.assertEqual(len(fb_selected), 5)
            self.assertTrue(fb_summary.endswith("(fallback)"))


if __name__ == "__main__":
    unittest.main()
