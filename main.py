import os
import threading
import yt_dlp
from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import AsyncImage, Image
from kivy.uix.label import Label
from kivy.uix.progressbar import ProgressBar
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.utils import platform

# Theme Palettes (Heavy Dark Glass & Clean Light)
THEMES = {
    "dark": {
        "bg": (0.04, 0.04, 0.06, 1),
        "card": (0.09, 0.09, 0.13, 1),
        "card_border": (0.20, 0.20, 0.28, 1),
        "input_bg": (0.13, 0.13, 0.18, 1),
        "text": (0.96, 0.96, 0.98, 1),
        "muted": (0.60, 0.62, 0.70, 1),
        "accent": (0.94, 0.22, 0.26, 1),
        "accent_soft": (0.94, 0.22, 0.26, 0.18),
        "pill_off": (0.14, 0.14, 0.20, 1),
        "ok": (0.16, 0.80, 0.44, 1),
        "err": (0.98, 0.38, 0.38, 1),
    },
    "light": {
        "bg": (0.95, 0.96, 0.98, 1),
        "card": (1, 1, 1, 1),
        "card_border": (0.85, 0.87, 0.91, 1),
        "input_bg": (0.93, 0.94, 0.96, 1),
        "text": (0.08, 0.09, 0.13, 1),
        "muted": (0.42, 0.45, 0.52, 1),
        "accent": (0.90, 0.18, 0.22, 1),
        "accent_soft": (0.90, 0.18, 0.22, 0.12),
        "pill_off": (0.91, 0.92, 0.95, 1),
        "ok": (0.10, 0.65, 0.32, 1),
        "err": (0.85, 0.18, 0.18, 1),
    },
}


class RoundedCard(BoxLayout):
    def __init__(self, bg_color, border_color=None, radius=dp(18), border_w=1.2, **kwargs):
        super().__init__(**kwargs)
        self.bg_color = bg_color
        self.border_color = border_color
        self.radius = radius
        self.border_w = border_w
        with self.canvas.before:
            self._c_bg = Color(*self.bg_color)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self.radius])
            if self.border_color:
                self._c_bd = Color(*self.border_color)
                self._line = Line(
                    rounded_rectangle=(self.x, self.y, self.width, self.height, self.radius),
                    width=self.border_w,
                )
            else:
                self._c_bd = None
                self._line = None
        self.bind(pos=self._update, size=self._update)

    def set_colors(self, bg_color, border_color=None):
        self._c_bg.rgba = bg_color
        if self._c_bd and border_color:
            self._c_bd.rgba = border_color

    def _update(self, *args):
        self._rect.pos = self.pos
        self._rect.size = self.size
        if self._line:
            self._line.rounded_rectangle = (self.x, self.y, self.width, self.height, self.radius)


class PillButton(Button):
    def __init__(self, bg_color, text_color, border_color=None, radius=dp(14), **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.color = text_color
        self.bold = True
        self.radius = radius
        with self.canvas.before:
            self._c_bg = Color(*bg_color)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self.radius])
            self._c_bd = Color(*(border_color or (0, 0, 0, 0)))
            self._line = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, self.radius),
                width=1.1,
            )
        self.bind(pos=self._update, size=self._update)

    def style(self, bg_color, text_color, border_color=None):
        self._c_bg.rgba = bg_color
        self.color = text_color
        self._c_bd.rgba = border_color or (0, 0, 0, 0)

    def _update(self, *args):
        self._rect.pos = self.pos
        self._rect.size = self.size
        self._line.rounded_rectangle = (self.x, self.y, self.width, self.height, self.radius)


class ShahidDownloaderApp(App):
    title = "Shahid Downloader"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.theme_name = "dark"
        self.selected_format = "mp4"
        self.selected_quality = "720"
        self.download_dir = self._get_download_dir()

    def _get_download_dir(self):
        if platform == "android":
            from android.storage import primary_external_storage_path
            d = os.path.join(primary_external_storage_path(), "Download")
        else:
            d = os.path.join(os.path.expanduser("~"), "Downloads")
        os.makedirs(d, exist_ok=True)
        return d

    def build(self):
        t = THEMES[self.theme_name]
        Window.clearcolor = t["bg"]

        scroll = ScrollView(do_scroll_x=False)
        root = BoxLayout(
            orientation="vertical",
            padding=[dp(16), dp(20), dp(16), dp(24)],
            spacing=dp(14),
            size_hint_y=None,
        )
        root.bind(minimum_height=root.setter("height"))
        self.root_box = root

        # ---- Header Bar (Logo + Title + Theme Toggle) ----
        header = BoxLayout(size_hint_y=None, height=dp(58), spacing=dp(12))
        logo_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo.png")
        if os.path.exists(logo_path):
            logo_widget = Image(source=logo_path, size_hint=(None, None), size=(dp(48), dp(48)))
        else:
            logo_widget = RoundedCard(
                t["accent"], radius=dp(14), size_hint=(None, None), size=(dp(48), dp(48))
            )
            logo_widget.add_widget(Label(text="SD", bold=True, font_size="18sp", color=(1, 1, 1, 1)))
        self.logo_widget = logo_widget

        title_col = BoxLayout(orientation="vertical", spacing=dp(2))
        self.lbl_title = Label(
            text="Shahid Downloader",
            bold=True,
            font_size="20sp",
            halign="left",
            valign="bottom",
            color=t["text"],
        )
        self.lbl_title.bind(size=self.lbl_title.setter("text_size"))
        self.lbl_sub = Label(
            text="Fast HD MP4 & Audio Studio",
            font_size="12sp",
            halign="left",
            valign="top",
            color=t["muted"],
        )
        self.lbl_sub.bind(size=self.lbl_sub.setter("text_size"))
        title_col.add_widget(self.lbl_title)
        title_col.add_widget(self.lbl_sub)

        self.btn_theme = PillButton(
            t["card"], t["text"], t["card_border"], radius=dp(12),
            text="Light", size_hint=(None, None), size=(dp(72), dp(38)), font_size="13sp",
        )
        self.btn_theme.bind(on_release=self.toggle_theme)

        header.add_widget(logo_widget)
        header.add_widget(title_col)
        header.add_widget(self.btn_theme)
        root.add_widget(header)

        # ---- URL Input Card ----
        self.url_card = RoundedCard(
            t["card"], t["card_border"], radius=dp(18),
            orientation="vertical", padding=dp(14), spacing=dp(10),
            size_hint_y=None, height=dp(156),
        )
        self.lbl_url = Label(
            text="YOUTUBE VIDEO LINK",
            bold=True, font_size="11sp", halign="left",
            color=t["muted"], size_hint_y=None, height=dp(18),
        )
        self.lbl_url.bind(size=self.lbl_url.setter("text_size"))

        self.url_input = TextInput(
            hint_text="Paste YouTube URL here...",
            multiline=False,
            font_size="14sp",
            padding=[dp(12), dp(12)],
            background_normal="",
            background_active="",
            background_color=t["input_bg"],
            foreground_color=t["text"],
            hint_text_color=t["muted"],
            cursor_color=t["accent"],
            size_hint_y=None,
            height=dp(46),
        )

        btn_row = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(42))
        self.btn_paste = PillButton(
            t["pill_off"], t["text"], t["card_border"], radius=dp(12),
            text="Paste Link", font_size="13sp",
        )
        self.btn_paste.bind(on_release=self.paste_link)
        self.btn_preview = PillButton(
            t["accent_soft"], t["accent"], t["accent"], radius=dp(12),
            text="Preview Video", font_size="13sp",
        )
        self.btn_preview.bind(on_release=self.fetch_preview)
        btn_row.add_widget(self.btn_paste)
        btn_row.add_widget(self.btn_preview)

        self.url_card.add_widget(self.lbl_url)
        self.url_card.add_widget(self.url_input)
        self.url_card.add_widget(btn_row)
        root.add_widget(self.url_card)

        # ---- Preview Card (Hidden until fetched) ----
        self.preview_card = RoundedCard(
            t["card"], t["card_border"], radius=dp(18),
            orientation="horizontal", padding=dp(10), spacing=dp(12),
            size_hint_y=None, height=dp(0), opacity=0,
        )
        self.thumb = AsyncImage(size_hint=(None, None), size=(dp(124), dp(72)), allow_stretch=True, keep_ratio=True)
        meta_col = BoxLayout(orientation="vertical", spacing=dp(4))
        self.lbl_vtitle = Label(
            text="", bold=True, font_size="13sp", halign="left", valign="middle",
            color=t["text"], shorten=True, shorten_from="right",
        )
        self.lbl_vtitle.bind(size=self.lbl_vtitle.setter("text_size"))
        self.lbl_vdur = Label(
            text="", font_size="12sp", halign="left", valign="top", color=t["muted"],
        )
        self.lbl_vdur.bind(size=self.lbl_vdur.setter("text_size"))
        meta_col.add_widget(self.lbl_vtitle)
        meta_col.add_widget(self.lbl_vdur)
        self.preview_card.add_widget(self.thumb)
        self.preview_card.add_widget(meta_col)
        root.add_widget(self.preview_card)

        # ---- Format & Quality Selector Card ----
        self.opt_card = RoundedCard(
            t["card"], t["card_border"], radius=dp(18),
            orientation="vertical", padding=dp(14), spacing=dp(12),
            size_hint_y=None, height=dp(194),
        )
        self.lbl_fmt = Label(
            text="FORMAT", bold=True, font_size="11sp", halign="left",
            color=t["muted"], size_hint_y=None, height=dp(18),
        )
        self.lbl_fmt.bind(size=self.lbl_fmt.setter("text_size"))

        fmt_row = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(42))
        self.fmt_buttons = {}
        for key, label in [("mp4", "MP4 Video (H.264)"), ("m4a", "Audio (M4A)")]:
            b = PillButton(t["pill_off"], t["text"], t["card_border"], radius=dp(12), text=label, font_size="13sp")
            b.bind(on_release=lambda btn, k=key: self.select_format(k))
            self.fmt_buttons[key] = b
            fmt_row.add_widget(b)

        self.lbl_q = Label(
            text="QUALITY", bold=True, font_size="11sp", halign="left",
            color=t["muted"], size_hint_y=None, height=dp(18),
        )
        self.lbl_q.bind(size=self.lbl_q.setter("text_size"))

        q_grid = GridLayout(cols=4, spacing=dp(8), size_hint_y=None, height=dp(42))
        self.q_buttons = {}
        for q in ["best", "1080", "720", "480"]:
            b = PillButton(
                t["pill_off"], t["text"], t["card_border"], radius=dp(12),
                text="Best" if q == "best" else f"{q}p", font_size="13sp",
            )
            b.bind(on_release=lambda btn, val=q: self.select_quality(val))
            self.q_buttons[q] = b
            q_grid.add_widget(b)

        self.opt_card.add_widget(self.lbl_fmt)
        self.opt_card.add_widget(fmt_row)
        self.opt_card.add_widget(self.lbl_q)
        self.opt_card.add_widget(q_grid)
        root.add_widget(self.opt_card)

        # ---- Main Download CTA Button ----
        self.btn_download = PillButton(
            t["accent"], (1, 1, 1, 1), radius=dp(16),
            text="DOWNLOAD NOW", font_size="16sp",
            size_hint_y=None, height=dp(56),
        )
        self.btn_download.bind(on_release=self.start_download)
        root.add_widget(self.btn_download)

        # ---- Progress & Status Card ----
        self.status_card = RoundedCard(
            t["card"], t["card_border"], radius=dp(18),
            orientation="vertical", padding=dp(14), spacing=dp(10),
            size_hint_y=None, height=dp(96),
        )
        self.progress = ProgressBar(max=100, value=0, size_hint_y=None, height=dp(14))
        status_row = BoxLayout(size_hint_y=None, height=dp(36))
        self.lbl_status = Label(
            text="Ready to download.", font_size="13sp", halign="left", valign="middle", color=t["muted"]
        )
        self.lbl_status.bind(size=self.lbl_status.setter("text_size"))
        self.lbl_speed = Label(
            text="", font_size="12sp", bold=True, halign="right", valign="middle",
            color=t["accent"], size_hint_x=None, width=dp(96),
        )
        self.lbl_speed.bind(size=self.lbl_speed.setter("text_size"))
        status_row.add_widget(self.lbl_status)
        status_row.add_widget(self.lbl_speed)
        self.status_card.add_widget(self.progress)
        self.status_card.add_widget(status_row)
        root.add_widget(self.status_card)

        self._refresh_pills()
        scroll.add_widget(root)
        return scroll

    def _refresh_pills(self):
        t = THEMES[self.theme_name]
        for k, b in self.fmt_buttons.items():
            if k == self.selected_format:
                b.style(t["accent"], (1, 1, 1, 1), t["accent"])
            else:
                b.style(t["pill_off"], t["text"], t["card_border"])
        for q, b in self.q_buttons.items():
            b.disabled = self.selected_format != "mp4"
            if self.selected_format != "mp4":
                b.style(t["pill_off"], t["muted"], t["card_border"])
            elif q == self.selected_quality:
                b.style(t["accent"], (1, 1, 1, 1), t["accent"])
            else:
                b.style(t["pill_off"], t["text"], t["card_border"])

    def select_format(self, fmt):
        self.selected_format = fmt
        self._refresh_pills()

    def select_quality(self, q):
        self.selected_quality = q
        self._refresh_pills()

    def toggle_theme(self, *args):
        self.theme_name = "light" if self.theme_name == "dark" else "dark"
        t = THEMES[self.theme_name]
        Window.clearcolor = t["bg"]
        self.btn_theme.text = "Dark" if self.theme_name == "light" else "Light"
        self.btn_theme.style(t["card"], t["text"], t["card_border"])
        self.lbl_title.color = t["text"]
        self.lbl_sub.color = t["muted"]
        for card in (self.url_card, self.preview_card, self.opt_card, self.status_card):
            card.set_colors(t["card"], t["card_border"])
        for lbl in (self.lbl_url, self.lbl_fmt, self.lbl_q, self.lbl_vdur, self.lbl_status):
            lbl.color = t["muted"]
        self.lbl_vtitle.color = t["text"]
        self.lbl_speed.color = t["accent"]
        self.url_input.background_color = t["input_bg"]
        self.url_input.foreground_color = t["text"]
        self.url_input.hint_text_color = t["muted"]
        self.btn_paste.style(t["pill_off"], t["text"], t["card_border"])
        self.btn_preview.style(t["accent_soft"], t["accent"], t["accent"])
        self.btn_download.style(t["accent"], (1, 1, 1, 1))
        self._refresh_pills()

    def paste_link(self, *args):
        txt = (Clipboard.paste() or "").strip()
        if txt:
            self.url_input.text = txt
            self._set_status("Link pasted!", "", "muted")

    def _set_status(self, msg, speed="", color_key="muted", pct=None):
        def _apply(dt):
            t = THEMES[self.theme_name]
            self.lbl_status.text = msg
            self.lbl_status.color = t.get(color_key, t["muted"])
            self.lbl_speed.text = speed
            if pct is not None:
                self.progress.value = pct
        Clock.schedule_once(_apply)

    def fetch_preview(self, *args):
        url = self.url_input.text.strip()
        if not url:
            self._set_status("Pehle YouTube link paste karein.", "", "err")
            return
        self.btn_preview.disabled = True
        self._set_status("Loading preview...", "", "muted")

        def _worker():
            try:
                with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "noplaylist": True}) as ydl:
                    info = ydl.extract_info(url, download=False)
                title = info.get("title", "Untitled")
                thumb = info.get("thumbnail", "")
                dur = info.get("duration") or 0
                dur_str = f"Duration: {dur // 60}:{dur % 60:02d}" if dur else ""

                def _show(dt):
                    self.thumb.source = thumb
                    self.lbl_vtitle.text = title
                    self.lbl_vdur.text = dur_str
                    self.preview_card.height = dp(94)
                    self.preview_card.opacity = 1
                    self.btn_preview.disabled = False
                Clock.schedule_once(_show)
                self._set_status("Preview ready.", "", "ok")
            except Exception as e:
                Clock.schedule_once(lambda dt: setattr(self.btn_preview, "disabled", False))
                self._set_status(f"Error: {str(e)[:60]}", "", "err")

        threading.Thread(target=_worker, daemon=True).start()

    def start_download(self, *args):
        url = self.url_input.text.strip()
        if not url:
            self._set_status("Pehle YouTube link paste karein.", "", "err")
            return
        self.btn_download.disabled = True
        self._set_status("Connecting...", "", "muted", 0)
        fmt = self.selected_format
        quality = self.selected_quality

        def _hook(d):
            if d["status"] == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
                done = d.get("downloaded_bytes", 0)
                speed = (d.get("speed") or 0) / (1024 * 1024)
                pct = (done / total * 100) if total > 0 else 0
                self._set_status(f"Downloading... {pct:.1f}%", f"{speed:.2f} MB/s" if speed else "", "muted", pct)
            elif d["status"] == "finished":
                self._set_status("Saving file...", "", "muted", 100)

        def _worker():
            out_tmpl = os.path.join(self.download_dir, "%(title)s.%(ext)s")
            opts = {
                "outtmpl": out_tmpl,
                "progress_hooks": [_hook],
                "noplaylist": True,
                "quiet": True,
                "no_warnings": True,
            }
            if fmt == "m4a":
                opts["format"] = "bestaudio[ext=m4a]/bestaudio/best"
            else:
                if quality == "best":
                    opts["format"] = "best[ext=mp4][vcodec^=avc1]/best[ext=mp4]/best"
                else:
                    opts["format"] = (
                        f"best[ext=mp4][vcodec^=avc1][height<={quality}]/"
                        f"best[ext=mp4][height<={quality}]/best[ext=mp4]/best"
                    )
            try:
                with yt_dlp.YoutubeDL(opts) as ydl:
                    info = ydl.extract_info(url, download=True)
                    title = info.get("title", "video")
                self._set_status(f"Saved: {title[:38]}", "Done", "ok", 100)
            except Exception as e:
                self._set_status(f"Error: {str(e)[:60]}", "", "err", 0)
            finally:
                Clock.schedule_once(lambda dt: setattr(self.btn_download, "disabled", False))

        threading.Thread(target=_worker, daemon=True).start()


if __name__ == "__main__":
    ShahidDownloaderApp().run()
