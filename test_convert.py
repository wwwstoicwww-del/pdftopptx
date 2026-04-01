"""
変換テストスクリプト。
テスト用PDFをPPTXに変換し、結果を確認する。
"""

import os
import sys

# stdout のエンコーディングを UTF-8 に
sys.stdout.reconfigure(encoding='utf-8')

# プロジェクトディレクトリをパスに追加
script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, script_dir)

from converter import convert_pdf_to_pptx


def progress(current, total, message):
    print(f"[{current}/{total}] {message}")


def main():
    pdf_path = os.path.join(script_dir, "test_sample.pdf")
    output_path = os.path.join(script_dir, "test_output.pptx")

    if not os.path.exists(pdf_path):
        print("テストPDFが見つかりません。先にcreate_test_pdf.pyを実行してください。")
        return

    print(f"入力: {pdf_path}")
    print(f"出力: {output_path}")
    print("---")

    # まずOCRなし・図表分離なしで基本変換テスト
    print("\n=== テスト1: 基本変換（OCRなし、図表分離なし）===")
    basic_output = os.path.join(script_dir, "test_output_basic.pptx")
    try:
        result = convert_pdf_to_pptx(
            pdf_path=pdf_path,
            output_path=basic_output,
            enable_ocr=False,
            enable_figure_separation=False,
            progress_callback=progress,
        )
        print(f"[OK] 基本変換成功: {result}")
    except Exception as e:
        print(f"[NG] 基本変換失敗: {e}")
        import traceback
        traceback.print_exc()

    # OCRあり・図表分離ありの完全変換テスト
    print("\n=== テスト2: 完全変換（OCRあり、図表分離あり）===")
    try:
        result = convert_pdf_to_pptx(
            pdf_path=pdf_path,
            output_path=output_path,
            enable_ocr=True,
            enable_figure_separation=True,
            progress_callback=progress,
        )
        print(f"[OK] 完全変換成功: {result}")
    except Exception as e:
        print(f"[NG] 完全変換失敗: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
