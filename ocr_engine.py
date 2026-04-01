"""
OCRエンジンモジュール
EasyOCRを使用して画像内のテキストを認識し、位置・サイズ情報を返す。
"""

import easyocr
import numpy as np
from dataclasses import dataclass, field
from PIL import Image
import io


@dataclass
class OCRResult:
    """OCR認識結果"""
    text: str
    x: float  # 左上X（ピクセル）
    y: float  # 左上Y（ピクセル）
    width: float  # 幅（ピクセル）
    height: float  # 高さ（ピクセル）
    confidence: float
    estimated_font_size: float  # 推定フォントサイズ（ポイント）
    bbox_points: list = field(default_factory=list)  # 4頂点の座標


# モジュールレベルのリーダーキャッシュ
_reader_cache = {}


def _get_reader(languages: list) -> easyocr.Reader:
    """EasyOCRリーダーを取得（キャッシュ付き・GPU自動検出）"""
    key = tuple(sorted(languages))
    if key not in _reader_cache:
        # GPU自動検出（CUDAが利用可能なら大幅に高速化）
        use_gpu = False
        try:
            import torch
            use_gpu = torch.cuda.is_available()
        except ImportError:
            pass
        _reader_cache[key] = easyocr.Reader(languages, gpu=use_gpu)
    return _reader_cache[key]


def _estimate_font_size(bbox_height_px: float, dpi: int = 200) -> float:
    """
    バウンディングボックスの高さからフォントサイズ（ポイント）を推定。
    1ポイント = 1/72インチ
    """
    height_inches = bbox_height_px / dpi
    font_size_pt = height_inches * 72.0
    # 実際のフォントサイズは行の高さより少し小さい
    font_size_pt *= 0.85
    return max(6.0, round(font_size_pt * 2) / 2)  # 0.5pt単位に丸め、最小6pt


def run_ocr(
    image_bytes: bytes,
    languages: list = None,
    dpi: int = 200,
    min_confidence: float = 0.3,
    mag_ratio: float = 1.5,
) -> list:
    """
    画像に対してOCRを実行し、認識結果のリストを返す。

    Args:
        image_bytes: PNG画像のバイト列
        languages: 認識言語リスト（デフォルト: ['ja', 'en']）
        dpi: 画像のDPI（フォントサイズ推定に使用）
        min_confidence: 最小信頼度（これ未満の結果は除外）

    Returns:
        OCRResultのリスト
    """
    if languages is None:
        languages = ["ja", "en"]

    reader = _get_reader(languages)

    # バイト列をnumpy配列に変換
    img = Image.open(io.BytesIO(image_bytes))
    img_np = np.array(img)

    # OCR実行
    # パラメータ調整により小さな文字の認識率向上
    results = reader.readtext(
        img_np,
        mag_ratio=mag_ratio,
        contrast_ths=0.1,
        adjust_contrast=0.5
    )

    ocr_results = []
    for bbox, text, confidence in results:
        if confidence < min_confidence:
            continue

        text = text.strip()
        if not text:
            continue

        # バウンディングボックスの座標を取得
        # bbox = [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
        points = [list(p) for p in bbox]
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]

        x_min = min(xs)
        y_min = min(ys)
        x_max = max(xs)
        y_max = max(ys)

        width = x_max - x_min
        height = y_max - y_min

        estimated_font_size = _estimate_font_size(height, dpi)

        ocr_results.append(
            OCRResult(
                text=text,
                x=x_min,
                y=y_min,
                width=width,
                height=height,
                confidence=confidence,
                estimated_font_size=estimated_font_size,
                bbox_points=points,
            )
        )

    return ocr_results


def create_text_mask(
    image_bytes: bytes,
    ocr_results: list,
    padding: int = 3,
) -> bytes:
    """
    OCR結果に基づいてテキスト領域のマスク画像を生成。

    Args:
        image_bytes: 元画像のバイト列
        ocr_results: OCRResultのリスト
        padding: テキスト領域の余白（ピクセル）

    Returns:
        マスク画像のバイト列（白=テキスト領域）
    """
    import cv2

    img = Image.open(io.BytesIO(image_bytes))
    img_np = np.array(img)

    # マスク画像を作成（黒=背景）
    mask = np.zeros(img_np.shape[:2], dtype=np.uint8)

    for result in ocr_results:
        pts = np.array(result.bbox_points, dtype=np.int32)
        # パディングを追加
        center = pts.mean(axis=0)
        pts_expanded = pts.copy()
        for i in range(len(pts_expanded)):
            direction = pts_expanded[i] - center
            norm = np.linalg.norm(direction)
            if norm > 0:
                pts_expanded[i] = pts_expanded[i] + (direction / norm) * padding

        pts_expanded = pts_expanded.astype(np.int32)
        cv2.fillPoly(mask, [pts_expanded], 255)

    # マスク画像をバイト列に変換
    mask_img = Image.fromarray(mask)
    buf = io.BytesIO()
    mask_img.save(buf, format="PNG")
    return buf.getvalue()
