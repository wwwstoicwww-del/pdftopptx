"""
PDFパーサーモジュール
PyMuPDFを使用してPDFからテキスト、画像、レイアウト情報を抽出する。
"""

import fitz  # PyMuPDF
import io
from dataclasses import dataclass, field
from typing import Optional
from PIL import Image


@dataclass
class TextSpan:
    """テキストスパン（同一フォント設定のテキスト単位）"""
    text: str
    font_name: str
    font_size: float
    color: tuple  # (R, G, B) 0-255
    is_bold: bool = False
    is_italic: bool = False

@dataclass
class TextLine:
    """テキスト行"""
    spans: list = field(default_factory=list)

@dataclass
class TextBlock:
    """テキストブロック（段落単位）"""
    x: float
    y: float
    width: float
    height: float
    lines: list = field(default_factory=list)


@dataclass
class ImageInfo:
    """抽出された画像の情報"""
    image_bytes: bytes
    x: float
    y: float
    width: float
    height: float
    image_index: int
    ext: str = "png"


@dataclass
class PageData:
    """ページから抽出されたすべてのデータ"""
    page_number: int
    width: float  # ポイント単位
    height: float  # ポイント単位
    text_blocks: list = field(default_factory=list)
    images: list = field(default_factory=list)
    has_text: bool = False
    page_image_bytes: Optional[bytes] = None  # ページ全体のラスタ画像


def _color_from_int(color_int: int) -> tuple:
    """PyMuPDFの整数カラー値をRGBタプルに変換"""
    r = (color_int >> 16) & 0xFF
    g = (color_int >> 8) & 0xFF
    b = color_int & 0xFF
    return (r, g, b)


def _map_font_name(pdf_font_name: str) -> str:
    """PDFフォント名をシステムフォント名にマッピング"""
    name_lower = pdf_font_name.lower()

    # 日本語フォントのマッピング
    jp_mappings = {
        "msgothic": "MS Gothic",
        "ms-gothic": "MS Gothic",
        "mspgothic": "MS PGothic",
        "ms-pgothic": "MS PGothic",
        "msmincho": "MS Mincho",
        "ms-mincho": "MS Mincho",
        "mspmincho": "MS PMincho",
        "ms-pmincho": "MS PMincho",
        "yugothic": "Yu Gothic",
        "yu-gothic": "Yu Gothic",
        "yugothic-bold": "Yu Gothic",
        "yumincho": "Yu Mincho",
        "yu-mincho": "Yu Mincho",
        "hiragino": "Yu Gothic",
        "meiryo": "Meiryo",
        "kozgopro": "Yu Gothic",
        "kozminpro": "Yu Mincho",
    }

    for key, value in jp_mappings.items():
        if key in name_lower:
            return value

    # 欧文フォントのマッピング
    if "arial" in name_lower:
        return "Arial"
    elif "times" in name_lower:
        return "Times New Roman"
    elif "courier" in name_lower:
        return "Courier New"
    elif "helvetica" in name_lower:
        return "Arial"
    elif "calibri" in name_lower:
        return "Calibri"
    elif "cambria" in name_lower:
        return "Cambria"

    # ゴシック系のデフォルト
    if "gothic" in name_lower or "sans" in name_lower:
        return "Yu Gothic"
    # 明朝系のデフォルト
    if "mincho" in name_lower or "serif" in name_lower:
        return "Yu Mincho"

    # フォーラバックの判定: ASCII以外が含まれる場合は日本語フォント
    return "Yu Gothic"


def parse_pdf(pdf_path: str, dpi: int = 200, progress_callback=None) -> list:
    """
    PDFファイルを解析し、ページごとのデータを返す。

    Args:
        pdf_path: PDFファイルのパス
        dpi: ページ画像のレンダリング解像度
        progress_callback: 進捗コールバック関数 (current, total, message)

    Returns:
        PageDataのリスト
    """
    doc = fitz.open(pdf_path)
    pages = []
    total = len(doc)

    for page_num in range(total):
        if progress_callback:
            progress_callback(page_num, total, f"ページ {page_num + 1}/{total} を解析中...")

        page = doc[page_num]
        page_rect = page.rect

        page_data = PageData(
            page_number=page_num + 1,
            width=page_rect.width,
            height=page_rect.height,
        )

        # テキスト抽出
        text_dict = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)
        for block in text_dict.get("blocks", []):
            if block.get("type") != 0:  # テキストブロックのみ
                continue
                
            bbox = block.get("bbox", (0, 0, 0, 0))
            text_block = TextBlock(
                x=bbox[0],
                y=bbox[1],
                width=bbox[2] - bbox[0],
                height=bbox[3] - bbox[1],
            )

            for line in block.get("lines", []):
                text_line = TextLine()
                for span in line.get("spans", []):
                    text = span.get("text", "")
                    if not text:
                        continue

                    font_name = span.get("font", "")
                    font_size = span.get("size", 12)
                    color_int = span.get("color", 0)
                    flags = span.get("flags", 0)

                    text_span = TextSpan(
                        text=text,
                        font_name=_map_font_name(font_name),
                        font_size=font_size,
                        color=_color_from_int(color_int),
                        is_bold=bool(flags & 2**4),
                        is_italic=bool(flags & 2**1),
                    )
                    text_line.spans.append(text_span)
                
                if text_line.spans:
                    text_block.lines.append(text_line)
            
            if text_block.lines:
                page_data.text_blocks.append(text_block)

        page_data.has_text = len(page_data.text_blocks) > 0

        # 画像抽出
        image_list = page.get_images(full=True)
        for img_idx, img_info in enumerate(image_list):
            xref = img_info[0]
            try:
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                ext = base_image.get("ext", "png")

                # 画像の配置位置を取得
                img_rects = page.get_image_rects(xref)
                if img_rects:
                    rect = img_rects[0]
                    image_info = ImageInfo(
                        image_bytes=image_bytes,
                        x=rect.x0,
                        y=rect.y0,
                        width=rect.width,
                        height=rect.height,
                        image_index=img_idx,
                        ext=ext,
                    )
                    page_data.images.append(image_info)
            except Exception:
                continue

        # ページ全体をラスタ画像としてレンダリング（非テキストページのみ・OCR用）
        # テキスト抽出できたページはレンダリング不要（大幅な高速化）
        if not page_data.has_text:
            zoom = dpi / 72.0
            mat = fitz.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=mat, alpha=False)
            page_data.page_image_bytes = pix.tobytes("jpeg")

        pages.append(page_data)

    doc.close()

    if progress_callback:
        progress_callback(total, total, "PDF解析完了")

    return pages
