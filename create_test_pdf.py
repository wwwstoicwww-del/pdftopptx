"""
テスト用PDFを生成するスクリプト。
テキスト、画像、図表を含むPDFを生成して変換テストに使用する。
"""

import fitz  # PyMuPDF
import os


def create_test_pdf(output_path: str):
    """テスト用PDFを生成"""
    doc = fitz.open()

    # ===== ページ1: テキストベースのページ =====
    page1 = doc.new_page(width=595, height=842)  # A4サイズ

    # タイトル
    page1.insert_text(
        fitz.Point(50, 80),
        "PDF to PPTX 変換テスト",
        fontname="japan",
        fontsize=24,
        color=(0.1, 0.2, 0.6),
    )

    # サブタイトル
    page1.insert_text(
        fitz.Point(50, 120),
        "このPDFはテスト用のサンプルです",
        fontname="japan",
        fontsize=14,
        color=(0.3, 0.3, 0.3),
    )

    # 本文テキスト
    body_text = [
        "1. テキストの抽出テスト",
        "   PDFからテキストを正しく抽出できるか確認します。",
        "   フォントサイズや色も再現されるべきです。",
        "",
        "2. 画像の処理テスト",
        "   PDF内の画像を正しく抽出し、PPTX内に配置できるか",
        "   確認します。",
        "",
        "3. OCRテスト",
        "   画像化されたテキストをOCRで認識し、",
        "   テキストボックスに変換できるか確認します。",
    ]

    y = 170
    for line in body_text:
        if line:
            page1.insert_text(
                fitz.Point(50, y),
                line,
                fontname="japan",
                fontsize=11,
                color=(0, 0, 0),
            )
        y += 20

    # 色付きテキスト
    page1.insert_text(
        fitz.Point(50, y + 20),
        "赤色のテキスト",
        fontname="japan",
        fontsize=16,
        color=(0.8, 0.1, 0.1),
    )

    page1.insert_text(
        fitz.Point(250, y + 20),
        "青色のテキスト",
        fontname="japan",
        fontsize=16,
        color=(0.1, 0.1, 0.8),
    )

    # 図形を描画（矩形）
    rect = fitz.Rect(50, y + 60, 250, y + 160)
    page1.draw_rect(rect, color=(0, 0.5, 0), width=2)
    page1.insert_text(
        fitz.Point(80, y + 110),
        "図形テスト",
        fontname="japan",
        fontsize=14,
        color=(0, 0.5, 0),
    )

    # 円を描画
    center = fitz.Point(400, y + 110)
    page1.draw_circle(center, 50, color=(0.5, 0, 0.5), width=2)
    page1.insert_text(
        fitz.Point(370, y + 115),
        "円テスト",
        fontname="japan",
        fontsize=12,
        color=(0.5, 0, 0.5),
    )

    # テーブル風のレイアウト
    table_y = y + 200
    page1.insert_text(
        fitz.Point(50, table_y),
        "表テスト:",
        fontname="japan",
        fontsize=12,
        color=(0, 0, 0),
    )
    table_y += 25

    # テーブルの罫線
    for i in range(5):
        line_y = table_y + i * 25
        page1.draw_line(
            fitz.Point(50, line_y), fitz.Point(500, line_y),
            color=(0.5, 0.5, 0.5), width=0.5,
        )
    for i in range(4):
        col_x = 50 + i * 150
        page1.draw_line(
            fitz.Point(col_x, table_y), fitz.Point(col_x, table_y + 100),
            color=(0.5, 0.5, 0.5), width=0.5,
        )

    # テーブルの内容
    headers = ["項目", "値", "備考"]
    for i, h in enumerate(headers):
        page1.insert_text(
            fitz.Point(60 + i * 150, table_y + 17),
            h,
            fontname="japan",
            fontsize=10,
            color=(0, 0, 0),
        )

    data = [
        ["テスト1", "100", "正常"],
        ["テスト2", "200", "正常"],
        ["テスト3", "300", "要確認"],
    ]
    for row_idx, row in enumerate(data):
        for col_idx, val in enumerate(row):
            page1.insert_text(
                fitz.Point(60 + col_idx * 150, table_y + 42 + row_idx * 25),
                val,
                fontname="japan",
                fontsize=10,
                color=(0, 0, 0),
            )

    # ===== ページ2: 別テキストページ =====
    page2 = doc.new_page(width=595, height=842)

    page2.insert_text(
        fitz.Point(50, 80),
        "ページ2 - 追加テスト",
        fontname="japan",
        fontsize=20,
        color=(0.2, 0.4, 0.1),
    )

    page2.insert_text(
        fitz.Point(50, 130),
        "このページは複数ページ対応のテストです。",
        fontname="japan",
        fontsize=12,
        color=(0, 0, 0),
    )

    page2.insert_text(
        fitz.Point(50, 160),
        "異なるフォントサイズのテスト：",
        fontname="japan",
        fontsize=12,
        color=(0, 0, 0),
    )

    sizes = [8, 10, 12, 14, 18, 24]
    y = 190
    for size in sizes:
        page2.insert_text(
            fitz.Point(50, y),
            f"フォントサイズ {size}pt",
            fontname="japan",
            fontsize=size,
            color=(0, 0, 0),
        )
        y += size + 10

    doc.save(output_path)
    doc.close()
    print(f"テストPDFを生成しました: {output_path}")


if __name__ == "__main__":
    script_dir = os.path.dirname(os.path.abspath(__file__))
    output = os.path.join(script_dir, "test_sample.pdf")
    create_test_pdf(output)
