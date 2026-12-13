import json
import os
import urllib.parse
import urllib.request
from threading import Thread

from kivy.app import App
from kivy.clock import Clock
from kivy.uix.widget import Widget
from kivy.utils import platform

if platform == "android":
    from android.permissions import Permission, request_permissions
    from android.runnable import run_on_ui_thread
    from jnius import JavaClass, PythonJavaClass, autoclass

    PythonActivity = autoclass("org.kivy.android.PythonActivity")
    WebView = autoclass("android.webkit.WebView")
    WebViewClient = autoclass("android.webkit.WebViewClient")
    JavascriptInterface = autoclass("android.webkit.JavascriptInterface")
    Environment = autoclass("android.os.Environment")
    MediaScannerConnection = autoclass("android.media.MediaScannerConnection")
    ClipboardManager = autoclass("android.content.ClipboardManager")
    Context = autoclass("android.content.Context")

    class JsBridge(PythonJavaClass):
        __javainterfaces__ = ["java/lang/Object"]
        __javacontext__ = "app"

        def __init__(self, app_ref):
            super().__init__()
            self.app_ref = app_ref

        @JavaClass
        def postMessage(self, msg):
            pass


def download_tiktok_file(url, on_status, on_done):
    on_status("API bağlantısı kuruluyor...", 25)
    try:
        api_url = f"https://www.tikwm.com/api/?url={urllib.parse.quote(url)}"
        req = urllib.request.Request(
            api_url,
            headers={"User-Agent": "Mozilla/5.0 (Linux; Android 11)"}
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            payload = json.loads(resp.read().decode("utf-8"))

        if payload.get("code") != 0:
            on_done(False, "Video bulunamadı veya link geçersiz.")
            return

        data = payload.get("data", {})
        video_url = data.get("play")
        video_id = data.get("id", "tiktok_video")

        if not video_url:
            on_done(False, "Filigransız video bağlantısı alınamadı.")
            return

        on_status("Video indiriliyor...", 60)

        if platform == "android":
            base_dl = Environment.getExternalStoragePublicDirectory(
                Environment.DIRECTORY_DOWNLOADS
            ).getAbsolutePath()
            out_dir = os.path.join(base_dl, "VideoDownLion")
        else:
            out_dir = os.path.join(os.path.expanduser("~"), "Downloads", "VideoDownLion")

        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, f"VideoDownLion_{video_id}.mp4")

        v_req = urllib.request.Request(
            video_url,
            headers={"User-Agent": "Mozilla/5.0 (Linux; Android 11)"}
        )
        with urllib.request.urlopen(v_req, timeout=30) as v_resp, open(out_path, "wb") as f:
            f.write(v_resp.read())

        if platform == "android":
            on_status("Galeriye ekleniyor...", 85)
            MediaScannerConnection.scanFile(
                PythonActivity.mActivity,
                [out_path],
                ["video/mp4"],
                None
            )

        on_done(True, f"Galeri / İndirilenler'e kaydedildi: {out_path}")
    except Exception as e:
        on_done(False, f"Hata: {e}")


class VideoDownLionApp(App):
    def build(self):
        self.title = "VideoDownLion"
        if platform == "android":
            request_permissions([
                Permission.INTERNET,
                Permission.READ_EXTERNAL_STORAGE,
                Permission.WRITE_EXTERNAL_STORAGE,
            ])
            self._init_android_webview()
            return Widget()
        return Widget()

    @run_on_ui_thread
    def _init_android_webview(self):
        activity = PythonActivity.mActivity
        self.webview = WebView(activity)
        settings = self.webview.getSettings()
        settings.setJavaScriptEnabled(True)
        settings.setDomStorageEnabled(True)
        settings.setAllowFileAccess(True)
        self.webview.setWebViewClient(WebViewClient())

        html_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")
        self.webview.loadUrl("file://" + html_path)
        activity.setContentView(self.webview)

    @run_on_ui_thread
    def eval_js(self, script):
        if hasattr(self, "webview") and self.webview:
            self.webview.evaluateJavascript(script, None)

    def handle_bridge_message(self, raw_json):
        try:
            msg = json.loads(raw_json)
            action = msg.get("action")
            if action == "download":
                url = msg.get("url", "").strip()
                Thread(
                    target=download_tiktok_file,
                    args=(
                        url,
                        lambda t, p: Clock.schedule_once(lambda dt: self.eval_js(f"updateStatus({json.dumps(t)}, {int(p)});")),
                        lambda ok, m: Clock.schedule_once(lambda dt: self.eval_js(f"downloadFinished({str(ok).lower()}, {json.dumps(m)});")),
                    ),
                    daemon=True,
                ).start()
            elif action == "get_clipboard" and platform == "android":
                def read_clip():
                    cm = PythonActivity.mActivity.getSystemService(Context.CLIPBOARD_SERVICE)
                    if cm and cm.hasPrimaryClip():
                        item = cm.getPrimaryClip().getItemAt(0)
                        txt = item.coerceToText(PythonActivity.mActivity).toString()
                        Clock.schedule_once(lambda dt: self.eval_js(f"setInputValue({json.dumps(txt)});"))
                run_on_ui_thread(read_clip)()
        except Exception as e:
            Clock.schedule_once(lambda dt: self.eval_js(f"downloadFinished(false, {json.dumps(str(e))});"))


if __name__ == "__main__":
    VideoDownLionApp().run()