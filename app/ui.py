"""图形界面：粘贴网址 + 请求头，一键提取课件（PPTX / PDF）。"""
import json
import os
import queue
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .converter import convert_pptx_to_pdf
from .core import EduCoderClient
from .parser import headers_to_credentials, parse_classroom_url, parse_headers_text

APP_TITLE = "头歌课件下载器"

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CONFIG_FILE = os.path.join(BASE_DIR, "config.json")


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.q = queue.Queue()
        self.busy = False

        root.title(APP_TITLE)
        root.geometry("980x900")
        root.minsize(880, 760)

        self.out_var = tk.StringVar(value=os.path.join(BASE_DIR, "out"))
        self.url_var = tk.StringVar()
        self.pdf_var = tk.BooleanVar(value=True)
        self.remember_var = tk.BooleanVar(value=True)

        self._build()
        self._load_config()
        root.after(100, self._poll)

    # ---------------- UI ----------------
    def _build(self):
        f = ttk.Frame(self.root, padding=14)
        f.pack(fill="both", expand=True)

        # ① 网址
        ttk.Label(f, text="① 课件页网址（复制浏览器地址栏里那一整条）").pack(anchor="w")
        row = ttk.Frame(f)
        row.pack(fill="x", pady=(4, 12))
        ttk.Entry(row, textvariable=self.url_var).pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="粘贴网址", width=10, command=self._paste_url).pack(side="left", padx=(6, 0))

        # ② 请求头
        ttk.Label(
            f,
            text="② 请求头（F12 → 网络 → 点开 data.educoder.net 的请求 → 请求标头，整段复制）",
        ).pack(anchor="w")
        box = ttk.Frame(f)
        box.pack(fill="both", expand=True, pady=(4, 4))
        self.headers_text = tk.Text(box, height=8, wrap="none", font=("Consolas", 9), undo=True)
        sb = ttk.Scrollbar(box, orient="vertical", command=self.headers_text.yview)
        self.headers_text.configure(yscrollcommand=sb.set)
        self.headers_text.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        row2 = ttk.Frame(f)
        row2.pack(fill="x", pady=(0, 12))
        ttk.Button(row2, text="粘贴请求头", width=12, command=self._paste_headers).pack(side="left")
        ttk.Button(row2, text="清空", width=8, command=lambda: self.headers_text.delete("1.0", "end")).pack(
            side="left", padx=(6, 0)
        )
        ttk.Label(row2, text="也可右键请求 → 复制 → 以 cURL 格式复制").pack(side="left", padx=(10, 0))

        # ③ 输出目录
        ttk.Label(f, text="③ 输出目录").pack(anchor="w")
        row3 = ttk.Frame(f)
        row3.pack(fill="x", pady=(4, 12))
        ttk.Entry(row3, textvariable=self.out_var).pack(side="left", fill="x", expand=True)
        ttk.Button(row3, text="浏览…", width=8, command=self._browse).pack(side="left", padx=(6, 0))
        ttk.Button(row3, text="打开目录", width=9, command=self._open_outdir).pack(side="left", padx=(6, 0))

        # 选项
        opt = ttk.Frame(f)
        opt.pack(fill="x", pady=(0, 10))
        ttk.Checkbutton(
            opt, text="下载后自动转成 PDF（需要本机装有 PowerPoint 或 LibreOffice）", variable=self.pdf_var
        ).pack(anchor="w")
        ttk.Checkbutton(
            opt, text="记住填写内容（存本机 config.json，含登录态，不要上传到 GitHub）", variable=self.remember_var
        ).pack(anchor="w")

        # 开始按钮
        self.start_btn = ttk.Button(f, text="开始提取", command=self._start)
        self.start_btn.pack(fill="x", ipady=6, pady=(0, 10))

        # 日志
        ttk.Label(f, text="运行日志").pack(anchor="w")
        logbox = ttk.Frame(f)
        logbox.pack(fill="both", expand=True, pady=(4, 0))
        self.log_text = tk.Text(logbox, height=8, wrap="word", font=("Consolas", 9), state="disabled")
        lsb = ttk.Scrollbar(logbox, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=lsb.set)
        self.log_text.pack(side="left", fill="both", expand=True)
        lsb.pack(side="right", fill="y")

    # ---------------- helpers ----------------
    def _clipboard(self) -> str:
        try:
            return self.root.clipboard_get()
        except tk.TclError:
            return ""

    def _paste_url(self):
        text = self._clipboard().strip()
        if text:
            self.url_var.set(text)

    def _paste_headers(self):
        text = self._clipboard()
        if text:
            self.headers_text.delete("1.0", "end")
            self.headers_text.insert("1.0", text)

    def _browse(self):
        d = filedialog.askdirectory(initialdir=self.out_var.get() or BASE_DIR)
        if d:
            self.out_var.set(d)

    def _open_outdir(self):
        d = self.out_var.get().strip() or os.path.join(BASE_DIR, "out")
        os.makedirs(d, exist_ok=True)
        try:
            if sys.platform == "win32":
                os.startfile(d)  # noqa: S606
            elif sys.platform == "darwin":
                os.system(f'open "{d}"')
            else:
                os.system(f'xdg-open "{d}"')
        except Exception as e:  # noqa: BLE001
            messagebox.showerror(APP_TITLE, f"无法打开目录：{e}")

    def _log(self, msg: str):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _clear_log(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    # ---------------- config ----------------
    def _load_config(self):
        if not os.path.exists(CONFIG_FILE):
            return
        try:
            with open(CONFIG_FILE, encoding="utf-8") as fh:
                cfg = json.load(fh)
            self.url_var.set(cfg.get("url", ""))
            self.headers_text.insert("1.0", cfg.get("headers", ""))
            if cfg.get("outdir"):
                self.out_var.set(cfg["outdir"])
            self.remember_var.set(bool(cfg.get("remember", True)))
        except Exception:  # noqa: BLE001
            pass

    def _save_config(self, url: str, headers: str):
        if not self.remember_var.get():
            if os.path.exists(CONFIG_FILE):
                os.remove(CONFIG_FILE)
            return
        cfg = {
            "url": url,
            "headers": headers,
            "outdir": self.out_var.get().strip(),
            "remember": True,
        }
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as fh:
                json.dump(cfg, fh, ensure_ascii=False, indent=2)
        except OSError as e:
            self._log(f"保存配置失败（不影响下载）：{e}")

    # ---------------- 主流程 ----------------
    def _start(self):
        if self.busy:
            return
        url = self.url_var.get().strip()
        htext = self.headers_text.get("1.0", "end").strip()
        try:
            course_id, plan_id = parse_classroom_url(url)
            headers = parse_headers_text(htext)
            cred = headers_to_credentials(headers)
        except ValueError as e:
            messagebox.showwarning(APP_TITLE, str(e))
            return

        outdir = self.out_var.get().strip() or os.path.join(BASE_DIR, "out")
        auto_pdf = bool(self.pdf_var.get())
        self._save_config(url, htext)

        self.busy = True
        self.start_btn.configure(state="disabled", text="正在提取，请稍候…")
        self._clear_log()
        self._log(f"课程 ID：{course_id}    计划 ID：{plan_id}")
        self._log(f"输出目录：{outdir}")
        threading.Thread(
            target=self._worker, args=(course_id, plan_id, cred, outdir, auto_pdf), daemon=True
        ).start()

    def _worker(self, course_id, plan_id, cred, outdir, auto_pdf):
        try:
            client = EduCoderClient(course_id, plan_id, cred)
            self.q.put(("log", "正在获取课件信息…"))
            path = client.download(outdir, progress=lambda m: self.q.put(("log", m)))
            if auto_pdf:
                convert_pptx_to_pdf(path, log=lambda m: self.q.put(("log", m)))
            self.q.put(("done", path))
        except Exception as e:  # noqa: BLE001
            self.q.put(("error", str(e)))

    def _poll(self):
        try:
            while True:
                kind, msg = self.q.get_nowait()
                if kind == "log":
                    self._log(msg)
                elif kind == "done":
                    self._finish(True, msg)
                elif kind == "error":
                    self._log("失败：" + msg)
                    self._finish(False, msg)
        except queue.Empty:
            pass
        self.root.after(100, self._poll)

    def _finish(self, ok: bool, msg: str):
        self.busy = False
        self.start_btn.configure(state="normal", text="开始提取")
        if ok:
            self._log("完成 ✔")
            messagebox.showinfo(APP_TITLE, f"提取完成：\n{msg}")
        else:
            messagebox.showerror(APP_TITLE, msg)


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()
