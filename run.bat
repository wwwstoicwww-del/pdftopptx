@echo off
chcp 65001 > nul
title PDF to PPTX 変換ツール
echo PDF to PPTX 変換ツールを起動中...
cd /d "%~dp0"
python app.py
if errorlevel 1 (
    echo.
    echo エラーが発生しました。
    echo 必要なパッケージがインストールされていない可能性があります。
    echo 以下のコマンドを実行してください:
    echo   python -m pip install -r requirements.txt
    pause
)
