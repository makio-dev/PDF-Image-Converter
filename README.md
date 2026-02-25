# PDF Image Converter

PDFファイルをページ単位で画像（PNG/JPEG）に変換するGUIツールです。

変換された画像はLLM（大規模言語モデル）への入力用途を想定しており、文字が鮮明に読み取れる高解像度出力に対応しています。

## 機能

- **全ページ一括変換**: PDFの全ページを一括で画像に変換
- **指定ページ変換**: ページ番号やページ範囲を指定して変換（例: `1,3,5-10`）
- **解像度（DPI）設定**: 72〜600 DPI（LLM用途には300 DPI推奨）
- **出力形式選択**: PNG / JPEG
- **プログレス表示**: 変換の進捗をリアルタイムで確認
- **キャンセル機能**: 変換処理を途中で中断可能
- **ログ出力**: 変換状況をログに表示
- **exe化対応**: PyInstallerによる単一実行ファイル生成

## 動作要件

- Python 3.10 以上
- Windows 10 / 11（macOS、Linuxでも動作可能）

## セットアップ

### 1. リポジトリのクローン

```bash
git clone <リポジトリURL>
cd PDF-Image-Converter
```

### 2. 仮想環境の作成（推奨）

```bash
python -m venv venv
venv\Scripts\activate
```

### 3. 依存パッケージのインストール

```bash
pip install -r requirements.txt
```

## 使用方法

### 起動

```bash
python main.py
```

### 操作手順

1. **PDFファイルを選択** — 「参照...」ボタンからPDFファイルを選択
2. **出力先ディレクトリを選択** — 画像の保存先を指定（デフォルトはツールフォルダ配下の `output_images`）
3. **変換設定**
   - 解像度（DPI）を設定（デフォルト: 300）
   - 出力形式を選択（PNG / JPEG）
4. **変換モードを選択**
   - 「全ページを一括変換」: すべてのページを変換
   - 「指定ページを変換」: ページ番号を入力（例: `1,3,5-10`）
5. **「変換開始」ボタンをクリック**

### 出力フォルダ構成

変換実行時に日付時間形式のサブフォルダが自動作成されます。

```
output_images/
├── 20260225_143000/
│   ├── sample_page_0001.png
│   ├── sample_page_0002.png
│   └── ...
├── 20260225_150030/
│   ├── sample_page_0003.png
│   └── ...
```

## 実行ファイル（exe）の作成

Python環境がない端末向けに、単一実行ファイルを生成できます。

```bash
pip install pyinstaller
python build.py
```

生成物は `dist/` フォルダに出力されます。

| OS | 生成物 |
|----|--------|
| Windows | `dist/PDFImageConverter.exe` |
| macOS | `dist/PDFImageConverter.app` |

> **注意**: ビルドは実行するOSと同じプラットフォーム向けのバイナリが生成されます。Windows用exeを作成するにはWindows上でビルドしてください。

## 使用ライブラリ

| ライブラリ | 用途 | ライセンス |
|-----------|------|-----------|
| [PyMuPDF](https://pymupdf.readthedocs.io/) | PDF読み込み・画像変換 | AGPL-3.0 |
| [Pillow](https://pillow.readthedocs.io/) | 画像処理（JPEG保存） | HPND |
| Tkinter | GUI（Python標準ライブラリ） | PSF |

## LLMでの活用について

出力された画像をLLMに読み込ませる際の推奨設定:

- **解像度**: 300 DPI（文字が鮮明に読み取れる最低限の解像度）
- **形式**: PNG（非圧縮のため文字の劣化が少ない）

## ライセンス

MIT License
