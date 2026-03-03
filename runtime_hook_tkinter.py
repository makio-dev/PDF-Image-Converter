"""
PyInstaller ランタイムフック: tkinter (TCL/TK) パス設定
--onefile モードで TCL/TK が見つからない問題を解決する
"""
import os
import sys

if getattr(sys, 'frozen', False):
    # PyInstaller の一時展開ディレクトリ
    base = sys._MEIPASS

    # TCL/TK データディレクトリのパスを環境変数で設定
    # PyInstaller が展開した先にある tcl/tk ディレクトリを探す
    for name in os.listdir(base):
        path = os.path.join(base, name)
        if os.path.isdir(path):
            if name.startswith("tcl"):
                os.environ["TCL_LIBRARY"] = path
            elif name.startswith("tk"):
                os.environ["TK_LIBRARY"] = path
