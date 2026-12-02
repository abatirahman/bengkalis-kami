"""ui/pages/admin_login.py – Dialog / overlay login admin wajib (tersembunyi)."""
from __future__ import annotations
import logging
import flet as ft
from app.config import get_logo_path
from services.content_service import login_admin
from ui.components.tumpal import CornerOrnament, tumpal_divider
from ui.theme.colors import (
    ACCENT_GOLD,
    ACCENT_MAROON,
    PRIMARY_TEAL,
    PRIMARY_TEAL_DK,
    TEXT_ON_GOLD,
    WHITE,
    with_alpha,
)

log = logging.getLogger("bengkalis")


class AdminLoginOverlay:
    """Overlay login admin wajib (username + password).

    Muncul melalui long-press pada logo di top bar atau pintasan Ctrl+Shift+A.
    Saat dialog terbuka, idle timer kiosk dijeda agar tidak tertutup otomatis.
    """

    def __init__(
        self,
        page: ft.Page,
        on_success=None,
        on_cancel=None,
        idle_guard=None,
    ):
        self.page = page
        self._on_success = on_success
        self._on_cancel = on_cancel
        self._idle_guard = idle_guard
        self._overlay: ft.Control | None = None

    def set_idle_guard(self, guard) -> None:
        self._idle_guard = guard

    @property
    def is_open(self) -> bool:
        return self._overlay is not None

    def show(self) -> None:
        self.close(resume_idle=False)
        if self._idle_guard:
            self._idle_guard.stop()

        user_field = ft.TextField(
            label="Username",
            label_style=ft.TextStyle(
                color=with_alpha(ACCENT_GOLD, "DD"),
                font_family="PlusJakartaSans",
            ),
            text_style=ft.TextStyle(
                color=WHITE,
                font_family="PlusJakartaSans",
                size=18,
            ),
            prefix_icon=ft.Icons.PERSON_OUTLINE_ROUNDED,
            bgcolor="#18FFFFFF",
            border_color=with_alpha(ACCENT_GOLD, "55"),
            focused_border_color=ACCENT_GOLD,
            border_radius=10,
            content_padding=ft.Padding(left=20, top=16, right=20, bottom=16),
            autofocus=True,
        )
        pass_field = ft.TextField(
            label="Password",
            label_style=ft.TextStyle(
                color=with_alpha(ACCENT_GOLD, "DD"),
                font_family="PlusJakartaSans",
            ),
            text_style=ft.TextStyle(
                color=WHITE,
                font_family="PlusJakartaSans",
                size=18,
            ),
            prefix_icon=ft.Icons.LOCK_OUTLINE_ROUNDED,
            password=True,
            can_reveal_password=True,
            bgcolor="#18FFFFFF",
            border_color=with_alpha(ACCENT_GOLD, "55"),
            focused_border_color=ACCENT_GOLD,
            border_radius=10,
            content_padding=ft.Padding(left=20, top=16, right=20, bottom=16),
        )
        error_banner = ft.Container(visible=False)

        def set_error(msg: str) -> None:
            if not msg:
                error_banner.visible = False
                error_banner.content = None
            else:
                error_banner.visible = True
                error_banner.content = ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.ERROR_OUTLINE_ROUNDED, color=ACCENT_GOLD, size=20),
                            ft.Text(
                                msg,
                                color=WHITE,
                                font_family="PlusJakartaSans",
                                size=14,
                                weight=ft.FontWeight.W_600,
                                expand=True,
                            ),
                        ],
                        spacing=8,
                    ),
                    bgcolor=ACCENT_MAROON,
                    border_radius=8,
                    padding=ft.Padding(left=12, top=10, right=12, bottom=10),
                )

        def do_login(_=None) -> None:
            user_field.error = None
            pass_field.error = None
            set_error("")

            u = (user_field.value or "").strip()
            p = pass_field.value or ""
            if not u:
                user_field.error = "Username wajib diisi."
            if not p:
                pass_field.error = "Password wajib diisi."
            if not u or not p:
                set_error("Username dan password wajib diisi.")
                self.page.update()
                return

            try:
                admin, err = login_admin(u, p)
            except Exception as e:
                log.exception("Login admin gagal")
                admin, err = None, f"Terjadi kesalahan: {e}"

            if admin:
                self.close(resume_idle=False)
                if self._on_success:
                    self._on_success(admin)
            else:
                set_error(err or "Username atau password salah.")
                self.page.update()

        def do_cancel(_=None) -> None:
            self.close(resume_idle=True)
            if self._on_cancel:
                self._on_cancel()

        user_field.on_submit = lambda _: do_login()
        pass_field.on_submit = do_login

        login_logo_path = get_logo_path()
        header_left_controls: list[ft.Control] = []
        if login_logo_path:
            header_left_controls.append(
                ft.Container(
                    content=ft.Image(
                        src=login_logo_path,
                        width=44,
                        height=44,
                        fit=ft.BoxFit.COVER,
                    ),
                    width=44,
                    height=44,
                    bgcolor=PRIMARY_TEAL_DK,
                    border=ft.Border.all(1.5, ACCENT_GOLD),
                    border_radius=22,
                    clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                )
            )
        header_left_controls.append(
            ft.Column(
                [
                    ft.Text(
                        "Login Pengurus / Admin",
                        font_family="PlayfairDisplay",
                        size=28,
                        weight=ft.FontWeight.BOLD,
                        color=WHITE,
                    ),
                    ft.Text(
                        "Galeri Budaya Digital — Bengkalis Kami",
                        font_family="PlusJakartaSans",
                        size=14,
                        color=ACCENT_GOLD,
                    ),
                ],
                spacing=2,
                expand=True,
            )
        )

        inner_col = ft.Column(
            [
                ft.Row(
                    [
                        ft.Row(
                            header_left_controls,
                            spacing=12,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            expand=True,
                        ),
                        ft.IconButton(
                            ft.Icons.CLOSE_ROUNDED,
                            icon_color=WHITE,
                            icon_size=24,
                            tooltip="Tutup",
                            on_click=do_cancel,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                ),
                tumpal_divider(width=384, height=18),
                user_field,
                pass_field,
                error_banner,
                ft.Row(
                    [
                        ft.OutlinedButton(
                            "Batal",
                            on_click=do_cancel,
                            height=52,
                            expand=1,
                            style=ft.ButtonStyle(
                                side=ft.BorderSide(1.5, with_alpha(ACCENT_GOLD, "80")),
                                color=WHITE,
                                shape=ft.RoundedRectangleBorder(radius=10),
                            ),
                        ),
                        ft.FilledButton(
                            "Masuk Panel Admin",
                            on_click=do_login,
                            bgcolor=ACCENT_GOLD,
                            color=TEXT_ON_GOLD,
                            height=52,
                            expand=2,
                            style=ft.ButtonStyle(
                                shape=ft.RoundedRectangleBorder(radius=10),
                                text_style=ft.TextStyle(
                                    font_family="PlusJakartaSans",
                                    size=16,
                                    weight=ft.FontWeight.BOLD,
                                ),
                            ),
                        ),
                    ],
                    spacing=12,
                ),
            ],
            spacing=16,
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

        box = ft.Container(
            content=ft.Stack(
                [
                    ft.Container(content=inner_col, padding=32),
                    CornerOrnament(size=26, corner="top_left", left=8, top=8),
                    CornerOrnament(size=26, corner="top_right", right=8, top=8),
                    CornerOrnament(size=26, corner="bottom_left", left=8, bottom=8),
                    CornerOrnament(size=26, corner="bottom_right", right=8, bottom=8),
                ]
            ),
            bgcolor=PRIMARY_TEAL_DK,
            border=ft.Border.all(1.5, ACCENT_GOLD),
            border_radius=18,
            width=460,
            shadow=[
                ft.BoxShadow(
                    blur_radius=48,
                    spread_radius=0,
                    color="#A0000000",
                    offset=ft.Offset(0, 16),
                )
            ],
        )

        pw = int(self.page.window.width or self.page.width or 1280)
        ph = int(self.page.window.height or self.page.height or 720)
        backdrop = ft.GestureDetector(
            content=ft.Container(bgcolor=with_alpha(PRIMARY_TEAL_DK, "DF")),
            on_tap=do_cancel,
            left=0,
            top=0,
            right=0,
            bottom=0,
        )
        centered = ft.Container(
            content=box,
            alignment=ft.Alignment.CENTER,
            left=0,
            top=0,
            right=0,
            bottom=0,
        )
        self._overlay = ft.Stack([backdrop, centered], width=pw, height=ph)
        host = getattr(self.page, "_screenshot_overlay_host", None)
        if host is not None:
            host.append(self._overlay)
        else:
            self.page.overlay.append(self._overlay)
        self.page.update()

    def close(self, resume_idle: bool = True) -> None:
        if self._overlay is None:
            return
        host = getattr(self.page, "_screenshot_overlay_host", None)
        target_list = host if host is not None else self.page.overlay
        try:
            target_list.remove(self._overlay)
        except ValueError:
            pass
        self._overlay = None
        if resume_idle and self._idle_guard:
            self._idle_guard.start()
        try:
            self.page.update()
        except Exception:
            log.exception("Gagal menutup overlay login")
