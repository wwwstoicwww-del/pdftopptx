"""
PPTX生成モジュール
python-pptxを使用してスライドを構築する。
"""

import io
from pptx import Presentation
from pptx.util import Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from PIL import Image


# PDF座標系はポイント単位 (1pt = 1/72in)
# python-pptxはEMU単位 (1in = 914400 EMU, 1pt = 12700 EMU)
PT_TO_EMU = 12700


def _pt_to_emu(pt_value: float) -> int:
    """ポイントをEMUに変換"""
    return int(pt_value * PT_TO_EMU)


def _px_to_emu(px_value: float, dpi: int = 200) -> int:
    """ピクセルをEMUに変換"""
    inches = px_value / dpi
    return int(inches * 914400)


class PPTXBuilder:
    """PPTXファイルを構築するビルダークラス"""

    def __init__(self, slide_width_pt: float = 720, slide_height_pt: float = 540):
        """
        Args:
            slide_width_pt: スライド幅（ポイント）デフォルト 10インチ
            slide_height_pt: スライド高さ（ポイント）デフォルト 7.5インチ
        """
        self.prs = Presentation()
        self.prs.slide_width = _pt_to_emu(slide_width_pt)
        self.prs.slide_height = _pt_to_emu(slide_height_pt)
        self._current_slide = None

    def set_slide_size(self, width_pt: float, height_pt: float):
        """スライドサイズを設定（ポイント単位）"""
        self.prs.slide_width = _pt_to_emu(width_pt)
        self.prs.slide_height = _pt_to_emu(height_pt)

    def add_slide(self):
        """空のスライドを追加"""
        blank_layout = self.prs.slide_layouts[6]  # 空白レイアウト
        self._current_slide = self.prs.slides.add_slide(blank_layout)
        return self._current_slide

    def add_background_image(self, slide, image_bytes: bytes):
        """
        スライドの背景画像を設定。
        スライド全体を覆うように画像を配置。
        """
        img_stream = io.BytesIO(image_bytes)
        slide.shapes.add_picture(
            img_stream,
            left=0,
            top=0,
            width=self.prs.slide_width,
            height=self.prs.slide_height,
        )

    def add_image(
        self,
        slide,
        image_bytes: bytes,
        x_pt: float,
        y_pt: float,
        width_pt: float,
        height_pt: float,
    ):
        """
        ポイント座標で画像を配置。

        Args:
            slide: スライドオブジェクト
            image_bytes: 画像データ
            x_pt, y_pt: 左上座標（ポイント）
            width_pt, height_pt: サイズ（ポイント）
        """
        img_stream = io.BytesIO(image_bytes)
        slide.shapes.add_picture(
            img_stream,
            left=_pt_to_emu(x_pt),
            top=_pt_to_emu(y_pt),
            width=_pt_to_emu(width_pt),
            height=_pt_to_emu(height_pt),
        )

    def add_image_px(
        self,
        slide,
        image_bytes: bytes,
        x_px: float,
        y_px: float,
        width_px: float,
        height_px: float,
        dpi: int = 200,
    ):
        """
        ピクセル座標で画像を配置。

        Args:
            slide: スライドオブジェクト
            image_bytes: 画像データ
            x_px, y_px: 左上座標（ピクセル）
            width_px, height_px: サイズ（ピクセル）
            dpi: 画像解像度
        """
        img_stream = io.BytesIO(image_bytes)
        slide.shapes.add_picture(
            img_stream,
            left=_px_to_emu(x_px, dpi),
            top=_px_to_emu(y_px, dpi),
            width=_px_to_emu(width_px, dpi),
            height=_px_to_emu(height_px, dpi),
        )

    def add_text_box(
        self,
        slide,
        text: str,
        x_pt: float,
        y_pt: float,
        width_pt: float,
        height_pt: float,
        font_name: str = "Yu Gothic",
        font_size: float = 12,
        color: tuple = (0, 0, 0),
        bold: bool = False,
        italic: bool = False,
        alignment: str = "left",
    ):
        """
        テキストボックスをポイント座標で配置。

        Args:
            slide: スライドオブジェクト
            text: テキスト内容
            x_pt, y_pt: 左上座標（ポイント）
            width_pt, height_pt: サイズ（ポイント）
            font_name: フォント名
            font_size: フォントサイズ（ポイント）
            color: (R, G, B) 0-255
            bold: 太字
            italic: 斜体
            alignment: 配置（"left", "center", "right"）
        """
        txbox = slide.shapes.add_textbox(
            left=_pt_to_emu(x_pt),
            top=_pt_to_emu(y_pt),
            width=_pt_to_emu(max(width_pt * 1.5, 50)),
            height=_pt_to_emu(max(height_pt, font_size * 1.5)),
        )
        tf = txbox.text_frame
        tf.word_wrap = False
        tf.auto_size = MSO_AUTO_SIZE.SHAPE_TO_FIT_TEXT
        tf.margin_left = Emu(0)
        tf.margin_right = Emu(0)
        tf.margin_top = Emu(0)
        tf.margin_bottom = Emu(0)

        p = tf.paragraphs[0]
        p.text = text

        # 配置設定
        align_map = {
            "left": PP_ALIGN.LEFT,
            "center": PP_ALIGN.CENTER,
            "right": PP_ALIGN.RIGHT,
        }
        p.alignment = align_map.get(alignment, PP_ALIGN.LEFT)

        # フォント設定
        run = p.runs[0] if p.runs else p.add_run()
        if not p.runs:
            run.text = text
        run.font.name = font_name
        run.font.size = Pt(font_size)
        run.font.color.rgb = RGBColor(*color)
        run.font.bold = bold
        run.font.italic = italic

        return txbox

    def add_rich_text_block(
        self,
        slide,
        text_block,
        alignment: str = "left",
    ):
        """
        TextBlock（複数行・インラインスタイル付き）を1つのテキストボックスとして配置。
        """
        txbox = slide.shapes.add_textbox(
            left=_pt_to_emu(text_block.x),
            top=_pt_to_emu(text_block.y),
            width=_pt_to_emu(max(text_block.width * 1.5, 50)),
            height=_pt_to_emu(max(text_block.height, 15)),
        )
        tf = txbox.text_frame
        tf.word_wrap = False
        tf.auto_size = MSO_AUTO_SIZE.SHAPE_TO_FIT_TEXT
        tf.margin_left = Emu(0)
        tf.margin_right = Emu(0)
        tf.margin_top = Emu(0)
        tf.margin_bottom = Emu(0)

        align_map = {
            "left": PP_ALIGN.LEFT,
            "center": PP_ALIGN.CENTER,
            "right": PP_ALIGN.RIGHT,
        }

        if not text_block.lines:
            return txbox

        for i, line in enumerate(text_block.lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = align_map.get(alignment, PP_ALIGN.LEFT)
            
            for span in line.spans:
                run = p.add_run()
                run.text = span.text
                if span.font_name:
                    run.font.name = span.font_name
                if span.font_size:
                    run.font.size = Pt(span.font_size)
                if span.color:
                    run.font.color.rgb = RGBColor(*span.color)
                run.font.bold = span.is_bold
                run.font.italic = span.is_italic

        return txbox

    def add_text_box_px(
        self,
        slide,
        text: str,
        x_px: float,
        y_px: float,
        width_px: float,
        height_px: float,
        font_name: str = "Yu Gothic",
        font_size: float = 12,
        color: tuple = (0, 0, 0),
        bold: bool = False,
        italic: bool = False,
        dpi: int = 200,
    ):
        """
        テキストボックスをピクセル座標で配置（OCR結果用）。

        ピクセル座標をポイント座標に変換して配置。
        """
        # ピクセル→ポイント変換
        scale = 72.0 / dpi
        return self.add_text_box(
            slide=slide,
            text=text,
            x_pt=x_px * scale,
            y_pt=y_px * scale,
            width_pt=width_px * scale,
            height_pt=height_px * scale,
            font_name=font_name,
            font_size=font_size,
            color=color,
            bold=bold,
            italic=italic,
        )

    def save(self, output_path: str):
        """PPTXファイルを保存"""
        self.prs.save(output_path)
