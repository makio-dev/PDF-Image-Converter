"""
PDF Image Converter
PDFファイルをページ単位で画像に変換するGUIツール
"""

import logging
import os
import subprocess
import sys
import traceback
import threading
from datetime import datetime
from pathlib import Path


def _get_app_dir() -> str:
    """アプリケーションの実行ディレクトリを取得する（exe対応）"""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


# exe実行時: tkinter importより前にエラーログを設定する
# --windowed モードではコンソールがないため、ここで設定しないとエラーが見えない
if getattr(sys, 'frozen', False):
    _log_path = os.path.join(_get_app_dir(), "error.log")
    logging.basicConfig(filename=_log_path, level=logging.DEBUG,
                        format="%(asctime)s %(levelname)s %(message)s")
    logging.info("アプリケーション起動開始")

try:
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
except Exception as e:
    logging.exception("tkinter のインポートに失敗しました")
    raise

try:
    import fitz  # PyMuPDF
except ImportError:
    msg = "PyMuPDFがインストールされていません"
    if getattr(sys, 'frozen', False):
        logging.error(msg)
    else:
        print(msg + "。以下のコマンドでインストールしてください:")
        print("  pip install PyMuPDF")
    sys.exit(1)

try:
    from PIL import Image
except ImportError:
    msg = "Pillowがインストールされていません"
    if getattr(sys, 'frozen', False):
        logging.error(msg)
    else:
        print(msg + "。以下のコマンドでインストールしてください:")
        print("  pip install Pillow")
    sys.exit(1)


APP_TITLE = "PDF Image Converter"
APP_VERSION = "1.0.0"
DEFAULT_DPI = 300
DEFAULT_FORMAT = "PNG"
SUPPORTED_FORMATS = ["PNG", "JPEG"]
MIN_DPI = 72
MAX_DPI = 600


class PDFConverter:
    """PDFを画像に変換するコアロジック"""

    def __init__(self, pdf_path: str):
        self.pdf_path = pdf_path
        self.doc = fitz.open(pdf_path)

    @property
    def page_count(self) -> int:
        return len(self.doc)

    def convert_page(self, page_num: int, output_dir: str, dpi: int = DEFAULT_DPI,
                     fmt: str = DEFAULT_FORMAT) -> str:
        """指定ページを画像に変換する

        Args:
            page_num: ページ番号（0始まり）
            output_dir: 出力ディレクトリ
            dpi: 解像度（DPI）
            fmt: 出力フォーマット（PNG/JPEG）

        Returns:
            出力ファイルパス
        """
        page = self.doc[page_num]
        zoom = dpi / 72.0
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat)

        ext = "png" if fmt == "PNG" else "jpg"
        pdf_name = Path(self.pdf_path).stem
        filename = f"{pdf_name}_page_{page_num + 1:04d}.{ext}"
        output_path = os.path.join(output_dir, filename)

        if fmt == "JPEG":
            # PyMuPDFのPixmapからPIL Imageに変換してJPEG保存
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            img.save(output_path, "JPEG", quality=95)
            del img
        else:
            pix.save(output_path)

        del pix
        return output_path

    def close(self):
        if self.doc:
            self.doc.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def parse_page_range(page_range_str: str, total_pages: int) -> list[int]:
    """ページ範囲文字列をページ番号リストに変換する（0始まり）

    入力例: "1,3,5-10" -> [0, 2, 4, 5, 6, 7, 8, 9]

    Args:
        page_range_str: ページ範囲文字列（1始まり）
        total_pages: 総ページ数

    Returns:
        ページ番号リスト（0始まり）

    Raises:
        ValueError: 不正なページ範囲が指定された場合
    """
    pages = set()
    parts = page_range_str.replace(" ", "").split(",")

    for part in parts:
        if not part:
            continue
        if "-" in part:
            bounds = part.split("-")
            if len(bounds) != 2:
                raise ValueError(f"不正なページ範囲: {part}")
            start = int(bounds[0])
            end = int(bounds[1])
            if start < 1 or end > total_pages or start > end:
                raise ValueError(
                    f"ページ範囲が不正です: {part} (有効範囲: 1-{total_pages})"
                )
            pages.update(range(start - 1, end))
        else:
            page_num = int(part)
            if page_num < 1 or page_num > total_pages:
                raise ValueError(
                    f"ページ番号が範囲外です: {page_num} (有効範囲: 1-{total_pages})"
                )
            pages.add(page_num - 1)

    return sorted(pages)


class App(tk.Tk):
    """メインアプリケーション"""

    def __init__(self):
        super().__init__()
        self.title(f"{APP_TITLE} v{APP_VERSION}")
        self.geometry("680x580")
        self.resizable(True, True)
        self.minsize(600, 520)

        # 状態変数
        self.pdf_path = tk.StringVar()
        self.output_dir = tk.StringVar()
        self.dpi = tk.IntVar(value=DEFAULT_DPI)
        self.output_format = tk.StringVar(value=DEFAULT_FORMAT)
        self.mode = tk.StringVar(value="all")  # "all" or "range"
        self.page_range = tk.StringVar()
        self.is_converting = False
        self._cancel_event = threading.Event()
        self._last_output_dir = ""

        self._build_ui()

    def _build_ui(self):
        """UI構築"""
        main_frame = ttk.Frame(self, padding=16)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # --- PDFファイル選択 ---
        file_frame = ttk.LabelFrame(main_frame, text="PDFファイル", padding=8)
        file_frame.pack(fill=tk.X, pady=(0, 8))

        file_row = ttk.Frame(file_frame)
        file_row.pack(fill=tk.X)

        ttk.Entry(file_row, textvariable=self.pdf_path, state="readonly").pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8)
        )
        ttk.Button(file_row, text="参照...", command=self._select_pdf).pack(side=tk.RIGHT)

        self.page_info_label = ttk.Label(file_frame, text="")
        self.page_info_label.pack(anchor=tk.W, pady=(4, 0))

        # --- 出力先ディレクトリ ---
        out_frame = ttk.LabelFrame(main_frame, text="出力先ディレクトリ", padding=8)
        out_frame.pack(fill=tk.X, pady=(0, 8))

        out_row = ttk.Frame(out_frame)
        out_row.pack(fill=tk.X)

        ttk.Entry(out_row, textvariable=self.output_dir, state="readonly").pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8)
        )
        ttk.Button(out_row, text="参照...", command=self._select_output_dir).pack(side=tk.RIGHT)

        # --- 変換設定 ---
        settings_frame = ttk.LabelFrame(main_frame, text="変換設定", padding=8)
        settings_frame.pack(fill=tk.X, pady=(0, 8))

        # DPI
        dpi_row = ttk.Frame(settings_frame)
        dpi_row.pack(fill=tk.X, pady=(0, 4))

        ttk.Label(dpi_row, text="解像度 (DPI):").pack(side=tk.LEFT)
        dpi_spin = ttk.Spinbox(
            dpi_row, from_=MIN_DPI, to=MAX_DPI, increment=50,
            textvariable=self.dpi, width=6
        )
        dpi_spin.pack(side=tk.LEFT, padx=(8, 0))
        ttk.Label(dpi_row, text="(LLM用途には 300 DPI 推奨)", foreground="gray").pack(
            side=tk.LEFT, padx=(8, 0)
        )

        # 出力形式
        fmt_row = ttk.Frame(settings_frame)
        fmt_row.pack(fill=tk.X, pady=(0, 4))

        ttk.Label(fmt_row, text="出力形式:").pack(side=tk.LEFT)
        for fmt in SUPPORTED_FORMATS:
            ttk.Radiobutton(fmt_row, text=fmt, variable=self.output_format, value=fmt).pack(
                side=tk.LEFT, padx=(8, 0)
            )

        # --- 変換モード ---
        mode_frame = ttk.LabelFrame(main_frame, text="変換モード", padding=8)
        mode_frame.pack(fill=tk.X, pady=(0, 8))

        ttk.Radiobutton(
            mode_frame, text="全ページを一括変換",
            variable=self.mode, value="all", command=self._on_mode_change
        ).pack(anchor=tk.W)

        range_row = ttk.Frame(mode_frame)
        range_row.pack(fill=tk.X, pady=(4, 0))

        ttk.Radiobutton(
            range_row, text="指定ページを変換:",
            variable=self.mode, value="range", command=self._on_mode_change
        ).pack(side=tk.LEFT)

        self.page_range_entry = ttk.Entry(range_row, textvariable=self.page_range, width=30)
        self.page_range_entry.pack(side=tk.LEFT, padx=(8, 0))
        self.page_range_entry.configure(state="disabled")

        ttk.Label(mode_frame, text='例: 1,3,5-10', foreground="gray").pack(
            anchor=tk.W, padx=(24, 0), pady=(2, 0)
        )

        # --- 実行ボタン ---
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=(0, 8))

        self.convert_btn = ttk.Button(
            btn_frame, text="変換開始", command=self._start_conversion
        )
        self.convert_btn.pack(side=tk.LEFT)

        self.cancel_btn = ttk.Button(
            btn_frame, text="キャンセル", command=self._cancel_conversion,
            state="disabled"
        )
        self.cancel_btn.pack(side=tk.LEFT, padx=(8, 0))

        self.open_folder_btn = ttk.Button(
            btn_frame, text="出力フォルダを開く", command=self._open_output_folder,
            state="disabled"
        )
        self.open_folder_btn.pack(side=tk.LEFT, padx=(8, 0))

        # --- プログレスバー ---
        self.progress = ttk.Progressbar(main_frame, mode="determinate")
        self.progress.pack(fill=tk.X, pady=(0, 4))

        self.progress_label = ttk.Label(main_frame, text="")
        self.progress_label.pack(anchor=tk.W)

        # --- ログ出力 ---
        log_frame = ttk.LabelFrame(main_frame, text="ログ", padding=4)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

        self.log_text = tk.Text(log_frame, height=8, state="disabled", wrap=tk.WORD)
        scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.pack(fill=tk.BOTH, expand=True)

    def _log(self, message: str):
        """ログにメッセージを追加"""
        self.log_text.configure(state="normal")
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.configure(state="disabled")

    def _select_pdf(self):
        """PDFファイル選択ダイアログ"""
        path = filedialog.askopenfilename(
            title="PDFファイルを選択",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")]
        )
        if path:
            self.pdf_path.set(path)
            try:
                doc = fitz.open(path)
                count = len(doc)
                doc.close()
                self.page_info_label.configure(text=f"総ページ数: {count}")
                self._log(f"PDFファイルを選択: {path} ({count}ページ)")

                # デフォルトの出力先をツールフォルダ配下に設定
                if not self.output_dir.get():
                    app_dir = _get_app_dir()
                    default_out = os.path.join(app_dir, "output_images")
                    self.output_dir.set(default_out)
            except Exception as e:
                messagebox.showerror("エラー", f"PDFファイルの読み込みに失敗しました:\n{e}")
                self.pdf_path.set("")
                self.page_info_label.configure(text="")

    def _select_output_dir(self):
        """出力先ディレクトリ選択ダイアログ"""
        path = filedialog.askdirectory(title="出力先ディレクトリを選択")
        if path:
            self.output_dir.set(path)
            self._log(f"出力先を設定: {path}")

    def _on_mode_change(self):
        """変換モード変更時の処理"""
        if self.mode.get() == "range":
            self.page_range_entry.configure(state="normal")
        else:
            self.page_range_entry.configure(state="disabled")

    def _cancel_conversion(self):
        """変換をキャンセル"""
        if self.is_converting:
            self._cancel_event.set()
            self.cancel_btn.configure(state="disabled")
            self._log("キャンセルを要求しました...")

    def _open_output_folder(self):
        """出力フォルダを開く"""
        out = self._last_output_dir or self.output_dir.get()
        if out and os.path.isdir(out):
            if sys.platform == "win32":
                os.startfile(out)
            elif sys.platform == "darwin":
                subprocess.run(["open", out])
            else:
                subprocess.run(["xdg-open", out])

    def _validate_inputs(self) -> bool:
        """入力バリデーション"""
        if not self.pdf_path.get():
            messagebox.showwarning("入力エラー", "PDFファイルを選択してください。")
            return False

        if not os.path.isfile(self.pdf_path.get()):
            messagebox.showwarning("入力エラー", "指定されたPDFファイルが見つかりません。")
            return False

        if not self.output_dir.get():
            messagebox.showwarning("入力エラー", "出力先ディレクトリを選択してください。")
            return False

        try:
            dpi_val = self.dpi.get()
        except tk.TclError:
            messagebox.showwarning(
                "入力エラー", "DPIには数値を入力してください。"
            )
            return False
        if dpi_val < MIN_DPI or dpi_val > MAX_DPI:
            messagebox.showwarning(
                "入力エラー", f"DPIは {MIN_DPI} から {MAX_DPI} の範囲で指定してください。"
            )
            return False

        if self.mode.get() == "range" and not self.page_range.get().strip():
            messagebox.showwarning("入力エラー", "変換するページ範囲を指定してください。")
            return False

        return True

    def _start_conversion(self):
        """変換処理を開始"""
        if self.is_converting:
            return

        if not self._validate_inputs():
            return

        self.is_converting = True
        self._cancel_event.clear()
        self.convert_btn.configure(state="disabled")
        self.cancel_btn.configure(state="normal")
        self.progress["value"] = 0

        thread = threading.Thread(target=self._run_conversion, daemon=True)
        thread.start()

    def _run_conversion(self):
        """変換処理（バックグラウンドスレッド）"""
        try:
            pdf_path = self.pdf_path.get()
            output_dir = self.output_dir.get()
            dpi = self.dpi.get()
            fmt = self.output_format.get()

            # 日付時間形式のサブフォルダを作成
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_dir = os.path.join(output_dir, timestamp)
            os.makedirs(output_dir, exist_ok=True)
            self._last_output_dir = output_dir

            with PDFConverter(pdf_path) as converter:
                total = converter.page_count

                # 変換対象ページを決定
                if self.mode.get() == "all":
                    pages = list(range(total))
                else:
                    try:
                        pages = parse_page_range(self.page_range.get(), total)
                    except ValueError as e:
                        self.after(0, lambda: messagebox.showerror("ページ指定エラー", str(e)))
                        return

                target_count = len(pages)
                self.after(0, lambda: self._log(
                    f"変換開始: {target_count}ページ (DPI: {dpi}, 形式: {fmt})"
                ))

                for i, page_num in enumerate(pages):
                    if self._cancel_event.is_set():
                        self.after(0, lambda i=i: self._on_cancelled(i, target_count, output_dir))
                        return

                    output_path = converter.convert_page(page_num, output_dir, dpi, fmt)
                    progress_pct = (i + 1) / target_count * 100
                    page_display = page_num + 1
                    basename = os.path.basename(output_path)
                    self.after(0, lambda p=progress_pct, pg=page_display, bn=basename:
                               self._on_page_converted(p, pg, bn))

            self.after(0, lambda: self._on_complete(target_count, output_dir))

        except Exception as e:
            self.after(0, lambda: self._on_error(e))
        finally:
            self.after(0, self._on_finished)

    def _on_page_converted(self, progress_pct: float, page_display: int, basename: str):
        """ページ変換完了時のUI更新"""
        self.progress.configure(value=progress_pct)
        self.progress_label.configure(text=f"変換中... {page_display}ページ目 完了")
        self._log(f"  ページ {page_display} -> {basename}")

    def _on_cancelled(self, completed: int, total: int, output_dir: str):
        """キャンセル時のUI更新"""
        self.progress_label.configure(text=f"キャンセル: {completed}/{total}ページ変換済み")
        self._log(f"変換がキャンセルされました ({completed}/{total}ページ) -> {output_dir}")
        if completed > 0:
            self.open_folder_btn.configure(state="normal")

    def _on_complete(self, target_count: int, output_dir: str):
        """変換完了時のUI更新"""
        self.progress_label.configure(text=f"完了: {target_count}ページを変換しました")
        self._log(f"変換完了: {target_count}ページ -> {output_dir}")
        self.open_folder_btn.configure(state="normal")
        messagebox.showinfo(
            "完了",
            f"{target_count}ページの変換が完了しました。\n\n出力先:\n{output_dir}"
        )

    def _on_error(self, error: Exception):
        """エラー時のUI更新"""
        messagebox.showerror("変換エラー", f"変換中にエラーが発生しました:\n{error}")
        self._log(f"エラー: {error}")

    def _on_finished(self):
        """変換処理終了時の状態リセット"""
        self.is_converting = False
        self.convert_btn.configure(state="normal")
        self.cancel_btn.configure(state="disabled")


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        if getattr(sys, 'frozen', False):
            logging.exception("起動時エラー")
        raise
