"""tests/test_hero.py – Unit tests for Framed Photo Split Hero pipeline."""
from __future__ import annotations
import os
import tempfile
import unittest
from types import SimpleNamespace

from PIL import Image

from services.content_service import select_hero_items, select_hero_slides
from services.image_service import compute_hero_frame_size
from ui.components.hero_carousel import HeroCarousel


class TestHeroPipeline(unittest.TestCase):
    def test_frame_sizing_preserves_aspect_ratio_and_caps_upscale(self) -> None:
        # Portrait 399x501 in 1280x720 right column (540x340) -> tall & narrow
        pw, ph = compute_hero_frame_size(399, 501, avail_w=540, avail_h=340, max_upscale=1.5)
        self.assertEqual(ph, 340)
        self.assertAlmostEqual(pw / ph, 399 / 501, delta=0.02)
        self.assertLessEqual(pw, int(399 * 1.5) + 1)

        # Tiny square 400x400 in large 4K space -> capped at 1.5x (600x600)
        sw, sh = compute_hero_frame_size(400, 400, avail_w=1600, avail_h=800, max_upscale=1.5)
        self.assertEqual((sw, sh), (600, 600))

        # Landscape 1071x594 in 1280x720 right column (540x340)
        lw, lh = compute_hero_frame_size(1071, 594, avail_w=540, avail_h=340, max_upscale=1.5)
        self.assertEqual(lw, 540)
        self.assertAlmostEqual(lw / lh, 1071 / 594, delta=0.02)

    def test_select_hero_slides_category_variety_and_no_resolution_skip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            paths = {}
            specs = [
                ("tiny", (400, 400)),
                ("portrait", (399, 501)),
                ("landscape", (1071, 594)),
            ]
            for name, sz in specs:
                p = os.path.join(tmp, f"{name}.jpg")
                Image.new("RGB", sz, (100, 120, 140)).save(p, "JPEG")
                paths[name] = p

            items = [
                SimpleNamespace(id=1, judul="A1", kategori="sejarah", gambar=paths["tiny"], hero_image=""),
                SimpleNamespace(id=2, judul="A2", kategori="sejarah", gambar=paths["landscape"], hero_image=""),
                SimpleNamespace(id=3, judul="B1", kategori="tradisi", gambar=paths["portrait"], hero_image=""),
                SimpleNamespace(id=4, judul="C1", kategori="kesenian", gambar=paths["landscape"], hero_image=""),
                SimpleNamespace(id=5, judul="D1", kategori="makanan_khas", gambar=paths["tiny"], hero_image=""),
                SimpleNamespace(id=6, judul="E1", kategori="pakaian_adat", gambar=paths["portrait"], hero_image=""),
            ]

            slides, summary = select_hero_slides(items=items, max_items=6, precache=False)
            self.assertEqual(len(slides), 6)
            cats = {it.kategori for it, _ in slides}
            self.assertEqual(len(cats), 5)
            # 400x400 tiny image is NOT skipped
            self.assertIn(1, [it.id for it, _ in slides])
            self.assertIn("5 categories", summary)

    def test_legacy_media_prefix_resolves_after_media_dir_removed(self) -> None:
        """Reproduce post-cleanup regression: DB has 'media/foo.jpg', media/ is gone, file is in assets/images/."""
        from services import image_service

        with tempfile.TemporaryDirectory() as tmp:
            kat_dir = os.path.join(tmp, "sejarah")
            up_dir = os.path.join(tmp, "uploads")
            hero_dir = os.path.join(tmp, "hero")
            os.makedirs(kat_dir, exist_ok=True)
            os.makedirs(up_dir, exist_ok=True)
            os.makedirs(hero_dir, exist_ok=True)

            kat_img = os.path.join(kat_dir, "legacy_sejarah.jpg")
            up_img = os.path.join(up_dir, "legacy_upload.jpg")
            Image.new("RGB", (1400, 900), (20, 60, 60)).save(kat_img, "JPEG")
            Image.new("RGB", (400, 400), (140, 40, 40)).save(up_img, "JPEG")

            orig_images_dir = image_service._IMAGES_DIR
            orig_hero_dir = image_service._HERO_DIR
            try:
                image_service._IMAGES_DIR = tmp
                image_service._HERO_DIR = hero_dir

                self.assertEqual(image_service.resolve_path("media/legacy_sejarah.jpg"), os.path.abspath(kat_img))
                self.assertEqual(image_service.resolve_path("media/legacy_upload.jpg"), os.path.abspath(up_img))

                items = [
                    SimpleNamespace(id=1, judul="Legacy Sejarah", kategori="sejarah", gambar="media/legacy_sejarah.jpg", hero_image=""),
                    SimpleNamespace(id=2, judul="Legacy Upload", kategori="tradisi", gambar="media/legacy_upload.jpg", hero_image=""),
                ]
                selected, _summary = select_hero_items(items=items, max_items=6, precache=False)
                self.assertEqual(len(selected), 2)
            finally:
                image_service._IMAGES_DIR = orig_images_dir
                image_service._HERO_DIR = orig_hero_dir

    def test_hero_folder_overrides_main_image(self) -> None:
        """assets/images/hero/{id}.<ext> (case-insensitive) takes priority over item.gambar, while hero_image still wins."""
        from services import image_service

        with tempfile.TemporaryDirectory() as tmp:
            kat_dir = os.path.join(tmp, "sejarah")
            hero_dir = os.path.join(tmp, "hero")
            os.makedirs(kat_dir, exist_ok=True)
            os.makedirs(hero_dir, exist_ok=True)

            main_img = os.path.join(kat_dir, "main.jpg")
            hero_folder_img = os.path.join(hero_dir, "99.JPG")
            explicit_hero_img = os.path.join(hero_dir, "custom_99.jpg")
            Image.new("RGB", (800, 600), (10, 20, 30)).save(main_img, "JPEG")
            Image.new("RGB", (1071, 594), (40, 50, 60)).save(hero_folder_img, "JPEG")
            Image.new("RGB", (1920, 1080), (70, 80, 90)).save(explicit_hero_img, "JPEG")

            orig_images_dir = image_service._IMAGES_DIR
            orig_hero_dir = image_service._HERO_DIR
            try:
                image_service._IMAGES_DIR = tmp
                image_service._HERO_DIR = hero_dir

                item_folder = SimpleNamespace(id=99, gambar=main_img, hero_image="")
                hero = image_service.resolve_hero_image(item_folder)
                self.assertIsNotNone(hero)
                self.assertEqual(hero.path, os.path.abspath(hero_folder_img))
                self.assertEqual(hero.mode, "framed")
                self.assertIn(str(int(hero.mtime * 1000)), hero.src)

                item_explicit = SimpleNamespace(id=99, gambar=main_img, hero_image=explicit_hero_img)
                self.assertEqual(image_service.resolve_hero_source(item_explicit), explicit_hero_img)
            finally:
                image_service._IMAGES_DIR = orig_images_dir
                image_service._HERO_DIR = orig_hero_dir

    def test_hero_carousel_responsive_breakpoints(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "portrait.jpg")
            Image.new("RGB", (399, 501), (15, 61, 62)).save(p, "JPEG")
            items = [
                SimpleNamespace(id=10, judul="Laksamana", kategori="sejarah", deskripsi="Deskripsi singkat.", gambar=p, hero_image="")
            ]
            for w, h, expected_stacked in [(900, 720, True), (1280, 720, False), (1920, 1080, False), (3840, 2160, False)]:
                hc = HeroCarousel(items=items, height=int(h * 0.65), win_width=w)
                self.assertEqual(hc._stacked, expected_stacked)


if __name__ == "__main__":
    unittest.main()
