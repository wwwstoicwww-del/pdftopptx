"""
メインコンバーターモジュール
PDF→PPTX変換のパイプライン全体を制御する。
"""

import os
import time
from pdf_parser import parse_pdf, PageData
from ocr_engine import run_ocr, create_text_mask
from image_processor import remove_text_from_image, separate_figures
from pptx_builder import PPTXBuilder


# 品質プリセット定義
QUALITY_PRESETS = {
    "fast": {"dpi": 100, "mag_ratio": 1.0},
    "balanced": {"dpi": 150, "mag_ratio": 1.2},
    "quality": {"dpi": 300, "mag_ratio": 1.5},
}


def convert_pdf_to_pptx(
    pdf_path: str,
    output_path: str = None,
    enable_ocr: bool = True,
    enable_figure_separation: bool = True,
    ocr_languages: list = None,
    dpi: int = None,
    quality_mode: str = "balanced",
    progress_callback=None,
):
    """
    PDFファイルをPPTXに変換する。

    Args:
        pdf_path: 入力PDFファイルのパス
        output_path: 出力PPTXファイルのパス（Noneの場合自動生成）
        enable_ocr: OCR処理を有効にするか
        enable_figure_separation: 図表分離を有効にするか
        ocr_languages: OCR認識言語リスト
        dpi: レンダリング解像度
        progress_callback: 進捗コールバック (current, total, message)

    Returns:
        出力ファイルのパス
    """
    if output_path is None:
        base = os.path.splitext(pdf_path)[0]
        output_path = base + ".pptx"

    if ocr_languages is None:
        ocr_languages = ["ja", "en"]

    # 品質プリセットの解決
    preset = QUALITY_PRESETS.get(quality_mode, QUALITY_PRESETS["balanced"])
    if dpi is None:
        dpi = preset["dpi"]
    mag_ratio = preset["mag_ratio"]

    start_time = time.time()

    def _progress(current, total, msg):
        if progress_callback:
            progress_callback(current, total, msg)

    # ステップ1: PDF解析
    _progress(0, 100, "PDFを解析中...")
    pages = parse_pdf(pdf_path, dpi=dpi)
    total_pages = len(pages)

    if total_pages == 0:
        raise ValueError("PDFにページがありません")

    # PPTXビルダーを初期化（最初のページのサイズを使用）
    builder = PPTXBuilder(
        slide_width_pt=pages[0].width,
        slide_height_pt=pages[0].height,
    )

    for page_idx, page_data in enumerate(pages):
        page_num = page_idx + 1
        progress_base = int((page_idx / total_pages) * 100)

        _progress(progress_base, 100, f"ページ {page_num}/{total_pages} を変換中...")

        # ページごとにスライドサイズを更新（異なるサイズのページに対応）
        if page_idx == 0:
            builder.set_slide_size(page_data.width, page_data.height)

        slide = builder.add_slide()

        if page_data.has_text:
            # テキストベースのページ：テキストと画像を個別に配置
            _convert_text_page(
                builder=builder,
                slide=slide,
                page_data=page_data,
                enable_ocr=enable_ocr,
                enable_figure_separation=enable_figure_separation,
                ocr_languages=ocr_languages,
                dpi=dpi,
                mag_ratio=mag_ratio,
                progress_callback=lambda c, t, m: _progress(
                    progress_base + int((c / max(t, 1)) * (100 // total_pages)),
                    100, m
                ),
            )
        else:
            # 画像ベースのページ：全体OCR + 図表分離
            _convert_image_page(
                builder=builder,
                slide=slide,
                page_data=page_data,
                enable_ocr=enable_ocr,
                enable_figure_separation=enable_figure_separation,
                ocr_languages=ocr_languages,
                dpi=dpi,
                mag_ratio=mag_ratio,
                progress_callback=lambda c, t, m: _progress(
                    progress_base + int((c / max(t, 1)) * (100 // total_pages)),
                    100, m
                ),
            )

    # ステップ4: 保存
    _progress(95, 100, "PPTXファイルを保存中...")
    builder.save(output_path)

    elapsed = time.time() - start_time
    _progress(100, 100, f"変換完了！（処理時間: {elapsed:.1f}秒）")

    return output_path


def _convert_text_page(
    builder: PPTXBuilder,
    slide,
    page_data: PageData,
    enable_ocr: bool,
    enable_figure_separation: bool,
    ocr_languages: list,
    dpi: int,
    mag_ratio: float = 1.5,
    progress_callback=None,
):
    """
    テキストベースのページを変換。
    ネイティブテキストはテキストボックスとして配置。
    埋め込み画像はOCR→テキスト除去→図表分離処理。
    """
    # ネイティブテキストをテキストボックスとして配置
    for text_block in page_data.text_blocks:
        builder.add_rich_text_block(
            slide=slide,
            text_block=text_block,
        )

    # 埋め込み画像の処理
    for img_info in page_data.images:
        processed_image = img_info.image_bytes

        if enable_ocr:
            # 画像内テキストのOCR
            ocr_results = run_ocr(img_info.image_bytes, languages=ocr_languages, dpi=dpi, mag_ratio=mag_ratio)

            if ocr_results:
                # テキスト領域のマスク生成
                mask_bytes = create_text_mask(img_info.image_bytes, ocr_results)

                # テキスト除去
                processed_image = remove_text_from_image(img_info.image_bytes, mask_bytes)

                # OCRテキストをテキストボックスとして配置
                # 画像内のピクセル座標をPDF座標に変換
                from PIL import Image as PILImage
                import io as _io
                orig_img = PILImage.open(_io.BytesIO(img_info.image_bytes))
                img_w, img_h = orig_img.size

                scale_x = img_info.width / img_w
                scale_y = img_info.height / img_h

                for ocr_result in ocr_results:
                    text_x = img_info.x + ocr_result.x * scale_x
                    text_y = img_info.y + ocr_result.y * scale_y
                    text_w = ocr_result.width * scale_x
                    text_h = ocr_result.height * scale_y

                    builder.add_text_box(
                        slide=slide,
                        text=ocr_result.text,
                        x_pt=text_x,
                        y_pt=text_y,
                        width_pt=text_w,
                        height_pt=text_h,
                        font_size=ocr_result.estimated_font_size,
                    )

        if enable_figure_separation:
            # 図表分離
            bg_bytes, elements = separate_figures(processed_image)

            if elements:
                # 背景画像を配置
                builder.add_image(
                    slide=slide,
                    image_bytes=bg_bytes,
                    x_pt=img_info.x,
                    y_pt=img_info.y,
                    width_pt=img_info.width,
                    height_pt=img_info.height,
                )

                # 分離した図表を個別に配置
                from PIL import Image as PILImage
                import io as _io
                orig_img = PILImage.open(_io.BytesIO(img_info.image_bytes))
                img_w, img_h = orig_img.size
                scale_x = img_info.width / img_w
                scale_y = img_info.height / img_h

                for element in elements:
                    elem_x = img_info.x + element.x * scale_x
                    elem_y = img_info.y + element.y * scale_y
                    elem_w = element.width * scale_x
                    elem_h = element.height * scale_y

                    builder.add_image(
                        slide=slide,
                        image_bytes=element.image_bytes,
                        x_pt=elem_x,
                        y_pt=elem_y,
                        width_pt=elem_w,
                        height_pt=elem_h,
                    )
            else:
                # 図表がなければ画像全体を配置
                builder.add_image(
                    slide=slide,
                    image_bytes=processed_image,
                    x_pt=img_info.x,
                    y_pt=img_info.y,
                    width_pt=img_info.width,
                    height_pt=img_info.height,
                )
        else:
            # 図表分離無効の場合
            builder.add_image(
                slide=slide,
                image_bytes=processed_image,
                x_pt=img_info.x,
                y_pt=img_info.y,
                width_pt=img_info.width,
                height_pt=img_info.height,
            )


def _convert_image_page(
    builder: PPTXBuilder,
    slide,
    page_data: PageData,
    enable_ocr: bool,
    enable_figure_separation: bool,
    ocr_languages: list,
    dpi: int,
    mag_ratio: float = 1.5,
    progress_callback=None,
):
    """
    画像ベースのページを変換（スキャンPDF等）。
    ページ全体を画像として扱い、OCR→テキスト除去→図表分離。
    """
    page_image = page_data.page_image_bytes
    if page_image is None:
        return

    processed_image = page_image
    ocr_results = []

    if enable_ocr:
        if progress_callback:
            progress_callback(1, 4, "OCR処理中...")

        # ページ全体のOCR
        ocr_results = run_ocr(page_image, languages=ocr_languages, dpi=dpi, mag_ratio=mag_ratio)

        if ocr_results:
            if progress_callback:
                progress_callback(2, 4, "テキスト除去中...")

            # テキスト除去
            mask_bytes = create_text_mask(page_image, ocr_results)
            processed_image = remove_text_from_image(page_image, mask_bytes)

    if enable_figure_separation:
        if progress_callback:
            progress_callback(3, 4, "図表分離中...")

        # 図表分離
        bg_bytes, elements = separate_figures(processed_image)

        # 背景画像をスライド全体に配置
        builder.add_background_image(slide, bg_bytes)

        # 分離した図表を個別のシェイプとして配置
        for element in elements:
            builder.add_image_px(
                slide=slide,
                image_bytes=element.image_bytes,
                x_px=element.x,
                y_px=element.y,
                width_px=element.width,
                height_px=element.height,
                dpi=dpi,
            )
    else:
        # 図表分離無効の場合、ページ全体を背景として配置
        builder.add_background_image(slide, processed_image)

    # OCRテキストをテキストボックスとして配置
    for ocr_result in ocr_results:
        builder.add_text_box_px(
            slide=slide,
            text=ocr_result.text,
            x_px=ocr_result.x,
            y_px=ocr_result.y,
            width_px=ocr_result.width,
            height_px=ocr_result.height,
            font_size=ocr_result.estimated_font_size,
            dpi=dpi,
        )

    if progress_callback:
        progress_callback(4, 4, "ページ変換完了")
