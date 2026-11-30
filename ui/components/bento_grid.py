"""ui/components/bento_grid.py – Asymmetric Bento Grid proporsional (2x2, 1x2, 2x1, 1x1).

Memenuhi TASK 5.4:
- Minimal 6 kartu dengan variasi ukuran nyata: 2x2 (featured besar), 1x2 (vertikal tinggi),
  2x1 (horizontal lebar), dan 1x1 (standar).
- Tinggi kartu proporsional berdasarkan rasio aspek lebar kolom (4:3 unit dasar).
- Tidak pernah ada sel kosong atau celah ganjil di setiap baris.
- Responsif mengikuti breakpoint lebar layar (4 kolom >= 1100px, 3 kolom >= 800px, 2 kolom < 800px).
"""
from __future__ import annotations
import flet as ft
from ui.components.photo_card import PhotoCard


def columns_for(inner_width: int) -> int:
    """Jumlah kolom grid berdasarkan lebar area konten."""
    if inner_width >= 1100:
        return 4
    if inner_width >= 800:
        return 3
    return 2


class BentoGrid(ft.Column):
    """Grid asimetris Bento bergaya galeri museum tanpa sel kosong."""

    GAP = 14

    def __init__(self, items: list, on_item_click=None, win_width: int = 1184):
        self._items = list(items or [])
        self._on_click = on_item_click
        self._win_width = max(640, int(win_width))
        rows = self._build_rows()
        super().__init__(
            rows,
            spacing=self.GAP,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def _unit_heights(self, cols: int) -> tuple[int, int]:
        """Hitung tinggi 1 baris (unit_h) dan 2 baris (tall_h) proporsional dari aspect ratio 4:3."""
        col_w = (self._win_width - (cols - 1) * self.GAP) / cols
        unit_h = max(210, min(280, int(col_w * 0.76)))
        tall_h = unit_h * 2 + self.GAP
        return unit_h, tall_h

    def _card(
        self,
        item,
        height: int,
        expand: int | None = 1,
        featured: bool = False,
    ) -> PhotoCard:
        return PhotoCard(
            title=item.judul,
            kategori=item.kategori,
            image_path=getattr(item, "gambar", ""),
            on_click=lambda _, i=item: (self._on_click(i) if self._on_click else None),
            height=height,
            expand=expand,
            subtitle=item.deskripsi or "",
            featured=featured,
        )

    def _build_rows(self) -> list[ft.Control]:
        items = self._items
        if not items:
            return []
        cols = columns_for(self._win_width)
        if cols == 4:
            return self._layout_4col(items)
        if cols == 3:
            return self._layout_3col(items)
        return self._layout_2col(items)

    def _layout_4col(self, items: list) -> list[ft.Control]:
        """Susun Bento 4 kolom dengan variasi kartu 2x2, 1x2, 2x1, dan 1x1 tanpa sel kosong."""
        rows: list[ft.Control] = []
        gap = self.GAP
        unit_h, tall_h = self._unit_heights(4)
        idx = 0
        n = len(items)

        # Blok Utama Bento (memakai 4 item pertama untuk 2x2 + 1x2 + dua kartu 1x1 bertumpuk)
        if n >= 4:
            c_2x2 = self._card(items[0], height=tall_h, expand=2, featured=True)
            c_1x2 = self._card(items[1], height=tall_h, expand=1, featured=True)
            c_1x1_top = self._card(items[2], height=unit_h, expand=None)
            c_1x1_bot = self._card(items[3], height=unit_h, expand=None)
            right_stack = ft.Column(
                [c_1x1_top, c_1x1_bot],
                spacing=gap,
                expand=1,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            )
            rows.append(
                ft.Row(
                    [c_2x2, c_1x2, right_stack],
                    spacing=gap,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                )
            )
            idx = 4

        # Baris-baris berikutnya: kombinasikan 2x1 dan 1x1 agar setiap baris selalu penuh 4 kolom
        pattern_step = 0
        while idx < n:
            rem = n - idx
            if rem == 1:
                rows.append(
                    ft.Row(
                        [self._card(items[idx], height=unit_h, expand=4, featured=True)],
                        spacing=gap,
                    )
                )
                idx += 1
            elif rem == 2:
                # Dua kartu 2x1 mengisi penuh 4 kolom
                rows.append(
                    ft.Row(
                        [
                            self._card(items[idx], height=unit_h, expand=2, featured=True),
                            self._card(items[idx + 1], height=unit_h, expand=2, featured=True),
                        ],
                        spacing=gap,
                    )
                )
                idx += 2
            elif rem == 4:
                # Empat kartu 1x1 mengisi penuh 4 kolom
                rows.append(
                    ft.Row(
                        [self._card(items[idx + k], height=unit_h, expand=1) for k in range(4)],
                        spacing=gap,
                    )
                )
                idx += 4
            else:
                # Ambil 3 item dengan variasi posisi kartu 2x1 dan dua kartu 1x1 (total 4 kolom)
                c0, c1, c2 = items[idx], items[idx + 1], items[idx + 2]
                variant = pattern_step % 3
                if variant == 0:
                    # [2x1 | 1x1 | 1x1]
                    row_cards = [
                        self._card(c0, height=unit_h, expand=2, featured=True),
                        self._card(c1, height=unit_h, expand=1),
                        self._card(c2, height=unit_h, expand=1),
                    ]
                elif variant == 1:
                    # [1x1 | 2x1 | 1x1]
                    row_cards = [
                        self._card(c0, height=unit_h, expand=1),
                        self._card(c1, height=unit_h, expand=2, featured=True),
                        self._card(c2, height=unit_h, expand=1),
                    ]
                else:
                    # [1x1 | 1x1 | 2x1]
                    row_cards = [
                        self._card(c0, height=unit_h, expand=1),
                        self._card(c1, height=unit_h, expand=1),
                        self._card(c2, height=unit_h, expand=2, featured=True),
                    ]
                rows.append(ft.Row(row_cards, spacing=gap))
                idx += 3
                pattern_step += 1

        return rows

    def _layout_3col(self, items: list) -> list[ft.Control]:
        """Susun Bento 3 kolom dengan variasi 2x2, 1x2, 2x1, dan 1x1 tanpa sel kosong."""
        rows: list[ft.Control] = []
        gap = self.GAP
        unit_h, tall_h = self._unit_heights(3)
        idx = 0
        n = len(items)

        if n >= 3:
            c_2x2 = self._card(items[0], height=tall_h, expand=2, featured=True)
            right_stack = ft.Column(
                [
                    self._card(items[1], height=unit_h, expand=None),
                    self._card(items[2], height=unit_h, expand=None),
                ],
                spacing=gap,
                expand=1,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            )
            rows.append(ft.Row([c_2x2, right_stack], spacing=gap))
            idx = 3

        step = 0
        while idx < n:
            rem = n - idx
            if rem == 1:
                rows.append(ft.Row([self._card(items[idx], height=unit_h, expand=3, featured=True)], spacing=gap))
                idx += 1
            elif rem == 2 or step % 2 == 0 and rem >= 2:
                if step % 2 == 0:
                    rows.append(
                        ft.Row(
                            [
                                self._card(items[idx], height=unit_h, expand=2, featured=True),
                                self._card(items[idx + 1], height=unit_h, expand=1),
                            ],
                            spacing=gap,
                        )
                    )
                else:
                    rows.append(
                        ft.Row(
                            [
                                self._card(items[idx], height=unit_h, expand=1),
                                self._card(items[idx + 1], height=unit_h, expand=2, featured=True),
                            ],
                            spacing=gap,
                        )
                    )
                idx += 2
                step += 1
            else:
                rows.append(
                    ft.Row(
                        [self._card(items[idx + k], height=unit_h, expand=1) for k in range(3)],
                        spacing=gap,
                    )
                )
                idx += 3
                step += 1

        return rows

    def _layout_2col(self, items: list) -> list[ft.Control]:
        """Susun Bento 2 kolom tanpa sel kosong."""
        rows: list[ft.Control] = []
        gap = self.GAP
        unit_h, tall_h = self._unit_heights(2)
        idx = 0
        n = len(items)

        if n >= 3:
            rows.append(
                ft.Row(
                    [
                        self._card(items[0], height=tall_h, expand=1, featured=True),
                        ft.Column(
                            [
                                self._card(items[1], height=unit_h, expand=None),
                                self._card(items[2], height=unit_h, expand=None),
                            ],
                            spacing=gap,
                            expand=1,
                            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                        ),
                    ],
                    spacing=gap,
                )
            )
            idx = 3

        while idx < n:
            rem = n - idx
            if rem == 1:
                rows.append(ft.Row([self._card(items[idx], height=unit_h, expand=2, featured=True)], spacing=gap))
                idx += 1
            else:
                rows.append(
                    ft.Row(
                        [
                            self._card(items[idx], height=unit_h, expand=1),
                            self._card(items[idx + 1], height=unit_h, expand=1),
                        ],
                        spacing=gap,
                    )
                )
                idx += 2
        return rows

    def rebuild(self, items: list, win_width: int) -> None:
        self._items = list(items or [])
        self._win_width = max(640, int(win_width))
        self.controls = self._build_rows()
        if self.page:
            self.page.update()
