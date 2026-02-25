"""
PDF Image Converter ビルドスクリプト
PyInstallerで単一実行ファイルを生成する

使い方:
    python build.py
"""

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
        # PyMuPDFの動的ライブラリを含める
        "--collect-all=pymupdf",
        "--hidden-import=PIL",
        "--hidden-import=PIL.Image",
    ]

    # macOSの場合はアイコンなしで続行
    if sys.platform == "win32":
        # Windows用アイコンがあれば指定
        # args.append("--icon=icon.ico")
        pass

    print(f"ビルド開始: {APP_NAME}")
    PyInstaller.__main__.run(args)
    print(f"ビルド完了: dist/{APP_NAME}")


if __name__ == "__main__":
    build()
