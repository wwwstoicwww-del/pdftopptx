"""
PDF to PPTX 変換アプリケーション - GUI
CustomTkinterベースのモダンなデスクトップアプリケーション。
"""

import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk

# 全体のテーマ設定
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class PDFtoPPTXApp:
    """PDF to PPTX変換GUIアプリケーション (CustomTkinter版)"""

    def __init__(self, root):
        self.root = root
        self.root.title("PDF → PPTX 変換ツール")
        self.root.geometry("750x650")
        self.root.minsize(700, 600)

        # 変数
        self.pdf_path = tk.StringVar()
        self.output_path = tk.StringVar()
        self.enable_ocr = tk.BooleanVar(value=True)
        self.enable_figure_sep = tk.BooleanVar(value=True)
        self.quality_var = tk.StringVar(value="⚖ バランス")
        self.is_converting = False

        # UI構築
        self._build_ui()

    def _build_ui(self):
        # メインフレーム
        main_frame = ctk.CTkFrame(self.root, fg_color="transparent")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=25)

        # ===== タイトル =====
        title_label = ctk.CTkLabel(
            main_frame, text="📄 PDF → PPTX 変換ツール",
            font=ctk.CTkFont(family="Yu Gothic UI", size=24, weight="bold"),
            text_color="#3b8ed0" # アクセントカラー
        )
        title_label.pack(pady=(0, 5))

        subtitle = ctk.CTkLabel(
            main_frame,
            text="PDFの体裁を保持しながらPowerPointに変換します",
            font=ctk.CTkFont(family="Yu Gothic UI", size=13),
            text_color="gray"
        )
        subtitle.pack(pady=(0, 20))

        # ===== ファイル選択カード =====
        file_card = ctk.CTkFrame(main_frame, corner_radius=15)
        file_card.pack(fill=tk.X, pady=(0, 15), ipady=15, ipadx=20)

        ctk.CTkLabel(
            file_card, text="📁 ファイル設定", 
            font=ctk.CTkFont(family="Yu Gothic UI", size=15, weight="bold")
        ).pack(anchor=tk.W, padx=20, pady=(15, 10))

        # PDF入力ファイル
        input_frame = ctk.CTkFrame(file_card, fg_color="transparent")
        input_frame.pack(fill=tk.X, padx=20, pady=(0, 10))

        ctk.CTkLabel(input_frame, text="入力PDF:", width=80, anchor="w").pack(side=tk.LEFT)

        self.pdf_entry = ctk.CTkEntry(
            input_frame, textvariable=self.pdf_path,
            font=ctk.CTkFont(family="Yu Gothic UI", size=13),
            placeholder_text="PDFファイルを選択してください..."
        )
        self.pdf_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 10))

        ctk.CTkButton(
            input_frame, text="参照...", width=80,
            command=self._browse_pdf
        ).pack(side=tk.RIGHT)

        # 出力ファイル
        output_frame = ctk.CTkFrame(file_card, fg_color="transparent")
        output_frame.pack(fill=tk.X, padx=20, pady=(0, 10))

        ctk.CTkLabel(output_frame, text="出力PPTX:", width=80, anchor="w").pack(side=tk.LEFT)

        self.output_entry = ctk.CTkEntry(
            output_frame, textvariable=self.output_path,
            font=ctk.CTkFont(family="Yu Gothic UI", size=13),
            placeholder_text="出力先のパス..."
        )
        self.output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 10))

        ctk.CTkButton(
            output_frame, text="参照...", width=80,
            command=self._browse_output
        ).pack(side=tk.RIGHT)

        # ===== 設定カード =====
        settings_card = ctk.CTkFrame(main_frame, corner_radius=15)
        settings_card.pack(fill=tk.X, pady=(0, 20), ipady=15, ipadx=20)

        ctk.CTkLabel(
            settings_card, text="⚙ 変換設定", 
            font=ctk.CTkFont(family="Yu Gothic UI", size=15, weight="bold")
        ).pack(anchor=tk.W, padx=20, pady=(15, 10))

        settings_inner = ctk.CTkFrame(settings_card, fg_color="transparent")
        settings_inner.pack(fill=tk.X, padx=20, pady=(0, 10))

        ocr_check = ctk.CTkCheckBox(
            settings_inner, text="🔍 OCR処理（細かな文字の認識精度向上済み）",
            variable=self.enable_ocr,
            font=ctk.CTkFont(family="Yu Gothic UI", size=13)
        )
        ocr_check.pack(anchor=tk.W, pady=5)

        fig_check = ctk.CTkCheckBox(
            settings_inner, text="📊 図表分離（画像処理のノイズ軽減対応版）",
            variable=self.enable_figure_sep,
            font=ctk.CTkFont(family="Yu Gothic UI", size=13)
        )
        fig_check.pack(anchor=tk.W, pady=5)

        # 品質モード選択
        quality_frame = ctk.CTkFrame(settings_inner, fg_color="transparent")
        quality_frame.pack(anchor=tk.W, pady=(10, 5), fill=tk.X)

        ctk.CTkLabel(
            quality_frame, text="⏱ 変換品質:",
            font=ctk.CTkFont(family="Yu Gothic UI", size=13)
        ).pack(side=tk.LEFT, padx=(0, 10))

        quality_menu = ctk.CTkOptionMenu(
            quality_frame,
            values=["⚡ 高速", "⚖ バランス", "🎯 高品質"],
            variable=self.quality_var,
            width=160,
            font=ctk.CTkFont(family="Yu Gothic UI", size=13),
            command=self._on_quality_change,
        )
        quality_menu.pack(side=tk.LEFT)

        self.quality_desc = ctk.CTkLabel(
            settings_inner,
            text="DPI: 150 / OCR精度: 標準（推奨）",
            font=ctk.CTkFont(family="Yu Gothic UI", size=11),
            text_color="gray",
        )
        self.quality_desc.pack(anchor=tk.W, padx=(25, 0), pady=(0, 5))

        # ===== 変換ボタン =====
        self.convert_btn = ctk.CTkButton(
            main_frame, text="🚀 変換開始",
            font=ctk.CTkFont(family="Yu Gothic UI", size=16, weight="bold"),
            height=45, corner_radius=8,
            command=self._start_conversion
        )
        self.convert_btn.pack(pady=(10, 15))

        # ===== 進捗バー =====
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ctk.CTkProgressBar(main_frame, variable=self.progress_var)
        self.progress_bar.pack(fill=tk.X, pady=(0, 5))
        self.progress_bar.set(0) # 初期化

        self.status_label = ctk.CTkLabel(
            main_frame, text="待機中...",
            font=ctk.CTkFont(family="Yu Gothic UI", size=12),
            text_color="gray"
        )
        self.status_label.pack(anchor=tk.W, pady=(0, 10))

        # ===== ログ表示 =====
        log_label = ctk.CTkLabel(
            main_frame, text="📋 ログ", 
            font=ctk.CTkFont(family="Yu Gothic UI", size=13, weight="bold")
        )
        log_label.pack(anchor=tk.W, pady=(5, 5))

        self.log_text = ctk.CTkTextbox(
            main_frame, height=120,
            font=ctk.CTkFont(family="Consolas", size=12),
            corner_radius=8, state=tk.DISABLED
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)

    def _browse_pdf(self):
        path = filedialog.askopenfilename(
            title="PDFファイルを選択",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
        )
        if path:
            self.pdf_path.set(path)
            base = os.path.splitext(path)[0]
            self.output_path.set(base + ".pptx")

    def _browse_output(self):
        path = filedialog.asksaveasfilename(
            title="出力ファイルを指定",
            defaultextension=".pptx",
            filetypes=[("PowerPoint files", "*.pptx"), ("All files", "*.*")],
        )
        if path:
            self.output_path.set(path)

    def _on_quality_change(self, value):
        """品質モード変更時の説明更新"""
        descriptions = {
            "⚡ 高速": "DPI: 100 / OCR精度: 簡易（大幅に高速）",
            "⚖ バランス": "DPI: 150 / OCR精度: 標準（推奨）",
            "🎯 高品質": "DPI: 300 / OCR精度: 最高（時間がかかります）",
        }
        self.quality_desc.configure(text=descriptions.get(value, ""))

    def _log(self, message: str):
        self.root.after(0, lambda: self._append_log(message))

    def _append_log(self, message: str):
        self.log_text.configure(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.configure(state=tk.DISABLED)

    def _update_progress(self, current: int, total: int, message: str):
        def _update():
            if total > 0:
                self.progress_bar.set(current / total)
            self.status_label.configure(text=message)
            self._append_log(message)
        self.root.after(0, _update)

    def _start_conversion(self):
        if self.is_converting:
            return

        pdf_path = self.pdf_path.get().strip()
        output_path = self.output_path.get().strip()

        if not pdf_path:
            messagebox.showwarning("警告", "PDFファイルを選択してください。")
            return

        if not os.path.exists(pdf_path):
            messagebox.showerror("エラー", f"ファイルが見つかりません:\n{pdf_path}")
            return

        if not output_path:
            messagebox.showwarning("警告", "出力先を指定してください。")
            return

        self.is_converting = True
        self.convert_btn.configure(state="disabled", text="⏳ 変換中...")
        self.log_text.configure(state=tk.NORMAL)
        self.log_text.delete("0.0", tk.END)
        self.log_text.configure(state=tk.DISABLED)
        self.progress_bar.set(0)

        thread = threading.Thread(
            target=self._run_conversion,
            args=(pdf_path, output_path),
            daemon=True,
        )
        thread.start()

    def _run_conversion(self, pdf_path: str, output_path: str):
        try:
            from converter import convert_pdf_to_pptx

            # 品質モードのマッピング
            quality_map = {
                "⚡ 高速": "fast",
                "⚖ バランス": "balanced",
                "🎯 高品質": "quality",
            }
            quality_mode = quality_map.get(self.quality_var.get(), "balanced")

            self._log(f"入力: {pdf_path}")
            self._log(f"出力: {output_path}")
            self._log(f"OCR: {'有効' if self.enable_ocr.get() else '無効'}")
            self._log(f"図表分離: {'有効' if self.enable_figure_sep.get() else '無効'}")
            self._log(f"品質モード: {self.quality_var.get()}")
            self._log("---")

            import time as _time
            _start = _time.time()

            result = convert_pdf_to_pptx(
                pdf_path=pdf_path,
                output_path=output_path,
                enable_ocr=self.enable_ocr.get(),
                enable_figure_separation=self.enable_figure_sep.get(),
                quality_mode=quality_mode,
                progress_callback=self._update_progress,
            )

            _elapsed = _time.time() - _start
            self._log(f"\n⏱ 処理時間: {_elapsed:.1f}秒")

            self.root.after(0, lambda: self._conversion_complete(result))

        except Exception as e:
            import traceback
            error_msg = traceback.format_exc()
            self._log(f"\nエラーが発生しました:\n{error_msg}")
            self.root.after(
                0,
                lambda: self._conversion_error(str(e))
            )

    def _conversion_complete(self, output_path: str):
        self.is_converting = False
        self.convert_btn.configure(state="normal", text="🚀 変換開始")
        self.progress_bar.set(1.0)
        self.status_label.configure(text="✅ 変換完了！")
        self._append_log(f"\n✅ 変換完了: {output_path}")

        result = messagebox.askyesno(
            "変換完了",
            f"PPTXファイルが生成されました。\n\n{output_path}\n\nファイルを開きますか？",
        )
        if result:
            os.startfile(output_path)

    def _conversion_error(self, error_msg: str):
        self.is_converting = False
        self.convert_btn.configure(state="normal", text="🚀 変換開始")
        self.status_label.configure(text="❌ エラーが発生しました")
        messagebox.showerror("エラー", f"変換中にエラーが発生しました:\n\n{error_msg}")

def main():
    root = ctk.CTk()
    app = PDFtoPPTXApp(root)

    root.update_idletasks()
    w = root.winfo_width()
    h = root.winfo_height()
    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()
    x = (screen_w - w) // 2
    y = (screen_h - h) // 2
    root.geometry(f"+{x}+{y}")

    root.mainloop()

if __name__ == "__main__":
    # 直接実行時はスプラッシュ経由で起動
    from splash import main as splash_main
    splash_main()
