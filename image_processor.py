"""
画像処理モジュール
OpenCVを使用してテキスト除去（inpainting）と図表分離を行う。
"""

import cv2
import numpy as np
from PIL import Image
import io
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class SeparatedElement:
    """分離された図表要素"""
    image_bytes: bytes
    x: float  # 元画像内でのX座標（ピクセル）
    y: float  # 元画像内でのY座標（ピクセル）
    width: float  # 幅（ピクセル）
    height: float  # 高さ（ピクセル）
    element_type: str = "figure"  # "figure", "table", "chart" など


def remove_text_from_image(
    image_bytes: bytes,
    mask_bytes: bytes,
    inpaint_radius: int = 7,  # Radiusを増やしてより自然に塗りつぶす
) -> bytes:
    """
    マスクで指定されたテキスト領域を画像から除去する（inpainting）。

    Args:
        image_bytes: 元画像のバイト列
        mask_bytes: テキスト領域マスクのバイト列（白=除去領域）
        inpaint_radius: inpaintingの半径

    Returns:
        テキスト除去後の画像バイト列
    """
    # 画像を読み込み
    img = np.array(Image.open(io.BytesIO(image_bytes)).convert("RGB"))
    mask = np.array(Image.open(io.BytesIO(mask_bytes)).convert("L"))

    # BGR変換（OpenCV用）
    img_bgr = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)

    # Inpainting実行 (INPAINT_NSの方がテキスト消去に強い場合が多い)
    result = cv2.inpaint(img_bgr, mask, inpaint_radius, cv2.INPAINT_TELEA)

    # RGB変換
    result_rgb = cv2.cvtColor(result, cv2.COLOR_BGR2RGB)

    # バイト列に変換
    result_img = Image.fromarray(result_rgb)
    buf = io.BytesIO()
    result_img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


def get_dominant_color(img_bgr: np.ndarray, k: int = 4) -> tuple:
    """k-meansによる主要な背景色の推定"""
    # 処理負荷を下げるためダウンサンプリング
    small_img = cv2.resize(img_bgr, (64, 64))
    pixels = np.float32(small_img.reshape(-1, 3))
    
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 5, 2.0)
    _, labels, centers = cv2.kmeans(pixels, k, None, criteria, 3, cv2.KMEANS_RANDOM_CENTERS)
    
    # 最も多く出現するクラスタの中心色を背景色とする
    labels = labels.flatten()
    dominant_cluster = np.bincount(labels).argmax()
    dominant_color = centers[dominant_cluster]
    
    return tuple(map(int, dominant_color))

def separate_figures(
    image_bytes: bytes,
    min_area_ratio: float = 0.005,
    max_area_ratio: float = 0.90,
    padding: int = 10,
) -> tuple:
    """
    画像から図表要素を分離する。
    背景画像と個別の図表要素を返す。
    背景色の推定とabsdiffを用いて前景をより正確に抽出し、
    抽出後の背景はInpaintingで自然に修復する。

    Args:
        image_bytes: 入力画像のバイト列
        min_area_ratio: 画像全体に対する最小面積比率
        max_area_ratio: 画像全体に対する最大面積比率
        padding: 切り出し時の余白（ピクセル）

    Returns:
        (background_bytes, [SeparatedElement, ...])
    """
    img = np.array(Image.open(io.BytesIO(image_bytes)).convert("RGB"))
    img_bgr = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
    h, w = img.shape[:2]
    total_area = h * w

    # 1. 背景色の推定
    bg_color = get_dominant_color(img_bgr)
    
    # 2. 前景マスクの生成
    # 均一な背景画像（推定した背景色）を作成
    bg_img = np.full_like(img_bgr, bg_color, dtype=np.uint8)
    
    # 元画像と背景色の差分を計算
    diff = cv2.absdiff(img_bgr, bg_img)
    diff_gray = cv2.cvtColor(diff, cv2.COLOR_BGR2GRAY)
    
    # ノイズ除去と二値化（差分が大きいピクセルを前景とする）
    blur = cv2.GaussianBlur(diff_gray, (5, 5), 0)
    _, thresh = cv2.threshold(blur, 30, 255, cv2.THRESH_BINARY)
    
    # さらにCannyエッジも追加して、境界がはっきりしている領域も拾う
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    
    # 差分マスクとエッジマスクを合成
    combined_mask = cv2.bitwise_or(thresh, edges)

    # 3. モルフォロジー処理で図表パーツを結合
    # 図やグラフ、テキスト、凡例などをひとまとめにするために大きめのカーネルを使用
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (25, 25))
    dilated = cv2.morphologyEx(combined_mask, cv2.MORPH_CLOSE, kernel)
    dilated = cv2.dilate(dilated, kernel, iterations=2)

    # 4. 輪郭検出と矩形抽出
    contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    rects = []

    for contour in contours:
        area = cv2.contourArea(contour)
        area_ratio = area / total_area

        if area_ratio < min_area_ratio or area_ratio > max_area_ratio:
            continue

        x, y, cw, ch = cv2.boundingRect(contour)
        
        # 極端に細長いものはノイズや罫線とみなす
        aspect = max(cw, ch) / max(min(cw, ch), 1)
        if aspect > 15:
            continue
            
        rects.append([x, y, x + cw, y + ch])

    # 5. 近接・重複する矩形を結合
    merged_rects = _merge_overlapping_rects(rects, merge_margin=15)

    elements = []
    # 穴埋め用のマスク画像
    inpaint_mask = np.zeros((h, w), dtype=np.uint8)

    for (x1, y1, x2, y2) in merged_rects:
        # パディング付きで切り出し
        px1 = max(0, x1 - padding)
        py1 = max(0, y1 - padding)
        px2 = min(w, x2 + padding)
        py2 = min(h, y2 + padding)

        element_img = img_bgr[py1:py2, px1:px2].copy()
        
        # Inpaintingマスクを更新
        cv2.rectangle(inpaint_mask, (px1, py1), (px2, py2), 255, -1)

        # バイト列へ
        element_rgb = cv2.cvtColor(element_img, cv2.COLOR_BGR2RGB)
        element_pil = Image.fromarray(element_rgb)
        buf = io.BytesIO()
        element_pil.save(buf, format="JPEG", quality=85)

        elements.append(
            SeparatedElement(
                image_bytes=buf.getvalue(),
                x=px1,
                y=py1,
                width=px2 - px1,
                height=py2 - py1,
                element_type=_classify_element(element_img),
            )
        )

    # 6. 背景の修復（Inpainting）
    # 単純な白塗りではなく周囲の色から推測して穴を埋める
    background_bgr = cv2.inpaint(img_bgr, inpaint_mask, 7, cv2.INPAINT_TELEA)

    bg_rgb = cv2.cvtColor(background_bgr, cv2.COLOR_BGR2RGB)
    bg_pil = Image.fromarray(bg_rgb)
    buf = io.BytesIO()
    bg_pil.save(buf, format="JPEG", quality=85)

    return buf.getvalue(), elements


def _classify_element(img_bgr: np.ndarray) -> str:
    """
    画像要素の種別を推定する。
    直線の多さでテーブル/チャートを判別。
    """
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)

    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, 50, minLineLength=30, maxLineGap=10)

    if lines is not None:
        horizontal = 0
        vertical = 0
        for line in lines:
            x1, y1, x2, y2 = line[0]
            angle = abs(np.arctan2(y2 - y1, x2 - x1) * 180 / np.pi)
            if angle < 10 or angle > 170:
                horizontal += 1
            elif 80 < angle < 100:
                vertical += 1

        if horizontal > 3 and vertical > 3:
            return "table"
        elif horizontal > 2 or vertical > 2:
            return "chart"

    return "figure"


def _merge_overlapping_rects(rects: list, merge_margin: int = 15) -> list:
    """
    [x1, y1, x2, y2] の形式の矩形リストを受け取り、
    重なり合う、または指定マージン以内に近接する矩形を結合して返す。
    """
    def is_overlap(r1, r2):
        # r = [x1, y1, x2, y2]
        # x_overlap: (r1の右端 + margin) が r2の左端より右、かつ r1の左端が (r2の右端 + margin) より左
        return not (r1[2] + merge_margin < r2[0] or 
                    r1[0] - merge_margin > r2[2] or 
                    r1[3] + merge_margin < r2[1] or 
                    r1[1] - merge_margin > r2[3])

    def merge_two(r1, r2):
        return [
            min(r1[0], r2[0]),
            min(r1[1], r2[1]),
            max(r1[2], r2[2]),
            max(r1[3], r2[3])
        ]

    merged = []
    while rects:
        current = rects.pop(0)
        has_merged = True
        
        # current と重なるものがなくなるまで繰り返し結合
        while has_merged:
            has_merged = False
            for i in range(len(rects) - 1, -1, -1):
                if is_overlap(current, rects[i]):
                    current = merge_two(current, rects[i])
                    rects.pop(i)
                    has_merged = True
                    
        merged.append(current)

    return merged
