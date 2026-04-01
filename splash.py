"""
スプラッシュスクリーン呼び出しとメインアプリ起動
PyInstallerのネイティブスプラッシュ( Splash )機能と連携する。
"""

import sys
import time

LOAD_STEPS = [
    ("基本ライブラリを読み込み中...", ["numpy", "PIL"]),
    ("PDF処理エンジンを読み込み中...", ["fitz"]),
    ("画像処理エンジンを読み込み中...", ["cv2"]),
    ("OCRエンジンを読み込み中...", ["easyocr"]),
    ("UIフレームワークを読み込み中...", ["customtkinter"]),
    ("PowerPoint生成エンジンを読み込み中...", ["pptx"]),
    ("UIを構築中...", []),
]

def load_libraries():
    """重いライブラリを段階的にimportしながら、ネイティブスプラッシュのテキストを更新する"""
    try:
        import pyi_splash
        has_splash = True
    except ImportError:
        has_splash = False

    for message, modules in LOAD_STEPS:
        if has_splash:
            pyi_splash.update_text(message)
        
        for module_name in modules:
            try:
                __import__(module_name)
            except ImportError as e:
                print(f"Warning: Failed to import {module_name}: {e}", file=sys.stderr)
        
        time.sleep(0.01)  # 短いスリープでUI更新を確実に行う

    # メインアプリの起動準備が整う直前でスプラッシュを閉じる
    if has_splash:
        pyi_splash.close()

def main():
    """エントリーポイント"""
    if "--no-splash" not in sys.argv:
        load_libraries()

    # メインアプリケーションを起動 (ここで初めて import_ctk されるため高速)
    import customtkinter as ctk
    from app import PDFtoPPTXApp

    # CustomTkinterのテーマ設定
    ctk.set_appearance_mode("Dark")
    ctk.set_default_color_theme("blue")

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
    main()
