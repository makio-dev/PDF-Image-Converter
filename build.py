"""
PDF Image Converter ビルドスクリプト
PyInstallerで単一実行ファイルを生成する

使い方:
    python build.py
"""

import os
import PyInstaller.__main__
import sys

APP_NAME = "PDFImageConverter"


def build():
    args = [
        "main.py",
        "--onefile",
        "--windowed",
        f"--name={APP_NAME}",
        "--noconfirm",
        "--clean",
        # PyMuPDF (import fitz) の動的ライブラリを含める
        "--collect-all=pymupdf",
        "--collect-all=fitz",
        "--hidden-import=fitz",
        "--hidden-import=pymupdf",
        # Pillow (PIL) を含める
        "--collect-all=PIL",
        "--hidden-import=PIL",
        "--hidden-import=PIL.Image",
        # tkinterのTCL/TKライブラリを含める
        "--hidden-import=_tkinter",
        "--collect-all=tkinter",
        # TCL/TKパスを設定するランタイムフック
        "--runtime-hook=runtime_hook_tkinter.py",
    ]

    # Windows: TCL/TKデータディレクトリを明示的にバンドル
    if sys.platform == "win32":
        import tkinter
        tk_dir = os.path.dirname(tkinter.__file__)
        tcl_root = os.path.join(sys.base_prefix, "tcl")
        if os.path.isdir(tcl_root):
            for name in os.listdir(tcl_root):
                full_path = os.path.join(tcl_root, name)
                if os.path.isdir(full_path):
                    args.append(f"--add-data={full_path};{name}")

    print(f"ビルド開始: {APP_NAME}")
    PyInstaller.__main__.run(args)
    print(f"ビルド完了: dist/{APP_NAME}")


if __name__ == "__main__":
    build()
