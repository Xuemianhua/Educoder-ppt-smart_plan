"""头歌课件下载器 - 程序入口。

运行：python main.py
"""
import sys


def _enable_dpi_awareness():
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:  # noqa: BLE001
            pass


def main():
    _enable_dpi_awareness()
    from app.ui import main as ui_main

    ui_main()


if __name__ == "__main__":
    main()
