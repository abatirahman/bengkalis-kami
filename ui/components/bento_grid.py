"""ui/components/bento_grid.py – Asymmetric bento grid untuk konten foto."""
from __future__ import annotations
import flet as ft
from ui.components.photo_card import PhotoCard


class BentoGrid(ft.Column):
    """
    Grid asimetris bergaya majalah museum.
    Setiap Row berisi kartu dengan expand=1 agar mengisi lebar penuh.
    Layout adaptif: 4 col >= 1280, 3 col >= 960, 2 col < 960.
    """

    GAP = 8

    def __init__(self, items: list, on_item_click=None, win_width: int = 1280):
        self._items       = items
        self._on_click    = on_item_click
        self._win_width   = win_width
        rows = self._build_rows()
        super().__init__(rows, spacing=self.GAP,
                         horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

    def _card(self, item, height: int, expand: int = 1) -> PhotoCard:
        return PhotoCard(
            title=item.judul,
            kategori=item.kategori,
            image_path=getattr(item, "gambar", ""),
            on_click=lambda _, i=item: (
                self._on_click(i) if self._on_click else None),
            height=height,
            expand=expand,
            subtitle=(item.deskripsi or "")[:60],
        )

    def _build_rows(self) -> list[ft.Row]:
        items = self._items
        w     = self._win_width
        gap   = self.GAP

        if w >= 1280:
            return self._layout_4col(items, gap)
        elif w >= 960:
            return self._layout_3col(items, gap)
        else:
            return self._layout_2col(items, gap)

    def _make_row(self, cards: list, gap: int) -> ft.Row:
        """Row dengan expand agar mengisi lebar penuh."""
        return ft.Row(cards, spacing=gap, expand=False)

    def _layout_4col(self, items: list, gap: int) -> list[ft.Row]:
        rows, idx, n = [], 0, len(items)
        if not items:
            return rows

        # Row 1: [besar 2x | sedang 1x | sedang 1x]  h=400
        chunk = items[idx:idx+3]
        if len(chunk) >= 3:
            rows.append(self._make_row([
                self._card(chunk[0], 400, expand=2),
                self._card(chunk[1], 400, expand=1),
                self._card(chunk[2], 400, expand=1),
            ], gap))
            idx += 3
        elif chunk:
            rows.append(self._make_row(
                [self._card(it, 400, expand=1) for it in chunk], gap))
            idx += len(chunk)

        # Row 2: [kecil 1x | lebar 2x | kecil 1x]  h=240
        chunk = items[idx:idx+3]
        if len(chunk) >= 3:
            rows.append(self._make_row([
                self._card(chunk[0], 240, expand=1),
                self._card(chunk[1], 240, expand=2),
                self._card(chunk[2], 240, expand=1),
            ], gap))
            idx += 3
        elif chunk:
            rows.append(self._make_row(
                [self._card(it, 240, expand=1) for it in chunk], gap))
            idx += len(chunk)

        # Row berikutnya: grid 4 seragam
        while idx < n:
            chunk = items[idx:idx+4]
            rows.append(self._make_row(
                [self._card(it, 240, expand=1) for it in chunk], gap))
            idx += len(chunk)

        return rows

    def _layout_3col(self, items: list, gap: int) -> list[ft.Row]:
        rows, idx, n = [], 0, len(items)
        if not items:
            return rows

        chunk = items[idx:idx+2]
        if len(chunk) >= 2:
            rows.append(self._make_row([
                self._card(chunk[0], 360, expand=2),
                self._card(chunk[1], 360, expand=1),
            ], gap))
            idx += 2
        elif chunk:
            rows.append(self._make_row(
                [self._card(it, 360, expand=1) for it in chunk], gap))
            idx += len(chunk)

        while idx < n:
            chunk = items[idx:idx+3]
            rows.append(self._make_row(
                [self._card(it, 240, expand=1) for it in chunk], gap))
            idx += len(chunk)
        return rows

    def _layout_2col(self, items: list, gap: int) -> list[ft.Row]:
        rows, idx, n = [], 0, len(items)
        if not items:
            return rows
        while idx < n:
            chunk = items[idx:idx+2]
            h = 300 if idx == 0 else 220
            rows.append(self._make_row(
                [self._card(it, h, expand=1) for it in chunk], gap))
            idx += len(chunk)
        return rows

    def rebuild(self, items: list, win_width: int) -> None:
        self._items     = items
        self._win_width = win_width
        self.controls   = self._build_rows()
        if self.page:
            self.page.update()
