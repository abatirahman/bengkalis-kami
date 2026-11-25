"""ui/pages/admin_login.py – Login admin (overlay tersembunyi)."""
from __future__ import annotations
import flet as ft
from ui.theme.colors import PRIMARY_TEAL, PRIMARY_TEAL_DK, ACCENT_GOLD, WHITE, TEXT_SECONDARY
from services.content_service import login_admin


class AdminLoginOverlay:
    """
    Overlay login admin yang muncul setelah long-press logo.
    Diakses lewat TopBar._on_logo_long_press().
    """

    def __init__(self, page: ft.Page, on_success=None, on_cancel=None):
        self.page       = page
        self._on_success = on_success
        self._on_cancel  = on_cancel
        self._overlay: ft.Container | None = None

    def show(self) -> None:
        self.close()

        user_field = ft.TextField(
            label="Username",
            label_style=ft.TextStyle(color=ACCENT_GOLD + "CC",
                                     font_family="PlusJakartaSans"),
            text_style=ft.TextStyle(color=WHITE, font_family="PlusJakartaSans",
                                    size=18),
            bgcolor="#FFFFFF14",
            border_color="#FFFFFF30",
            focused_border_color=ACCENT_GOLD,
            border_radius=10,
            height=60,
            content_padding=ft.Padding(left=20, top=16, right=20, bottom=16),
            autofocus=True,
        )
        pass_field = ft.TextField(
            label="Password",
            label_style=ft.TextStyle(color=ACCENT_GOLD + "CC",
                                     font_family="PlusJakartaSans"),
            text_style=ft.TextStyle(color=WHITE, font_family="PlusJakartaSans",
                                    size=18),
            password=True,
            can_reveal_password=True,
            bgcolor="#FFFFFF14",
            border_color="#FFFFFF30",
            focused_border_color=ACCENT_GOLD,
            border_radius=10,
            height=60,
            content_padding=ft.Padding(left=20, top=16, right=20, bottom=16),
        )
        error_txt = ft.Text("", color="#FF6B6B", font_family="PlusJakartaSans",
                            size=15)

        def do_login(_=None):
            admin, err = login_admin(user_field.value.strip(), pass_field.value)
            if admin:
                self.close()
                if self._on_success:
                    self._on_success(admin)
            else:
                error_txt.value = err
                self.page.update()

        pass_field.on_submit = do_login

        box = ft.Container(
            content=ft.Column([
                ft.Row([
                    ft.Text("Login Admin",
                            font_family="PlayfairDisplay",
                            size=28, weight=ft.FontWeight.BOLD, color=WHITE),
                    ft.IconButton(ft.Icons.CLOSE_ROUNDED,
                                  icon_color=WHITE, icon_size=24,
                                  on_click=lambda _: self.close()),
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ft.Container(
                    content=ft.Text("Area admin — Lembaga Adat Melayu Riau",
                                    font_family="PlusJakartaSans",
                                    size=16, color=ACCENT_GOLD),
                ),
                ft.Divider(color="#FFFFFF20", thickness=1),
                user_field,
                pass_field,
                error_txt,
                ft.FilledButton(
                    "Masuk",
                    on_click=do_login,
                    bgcolor=ACCENT_GOLD,
                    color="#14201F",
                    height=56,
                    expand=True,
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=10),
                        text_style=ft.TextStyle(
                            font_family="PlusJakartaSans",
                            size=18, weight=ft.FontWeight.BOLD),
                    ),
                ),
            ], spacing=16),
            bgcolor=PRIMARY_TEAL_DK,
            border_radius=20,
            padding=36,
            width=440,
            shadow=[ft.BoxShadow(blur_radius=48, spread_radius=0,
                                 color="#000000A0", offset=ft.Offset(0, 16))],
        )

        self._overlay = ft.Container(
            content=ft.Stack([
                ft.GestureDetector(
                    content=ft.Container(bgcolor="#0A2526D8", expand=True),
                    on_tap=lambda _: self.close(),
                    expand=True,
                ),
                ft.Container(content=box, alignment=ft.Alignment.CENTER, expand=True),
            ]),
            expand=True,
        )
        self.page.overlay.append(self._overlay)
        self.page.update()

    def close(self) -> None:
        if self._overlay:
            try:
                self.page.overlay.remove(self._overlay)
                self.page.update()
            except Exception:
                pass
            self._overlay = None
