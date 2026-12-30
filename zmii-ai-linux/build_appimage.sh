#!/usr/bin/env bash
set -euo pipefail

APP_NAME="zmii-ai"
APP_DIR="AppDir"
OUT_APPIMAGE="${APP_NAME}-x86_64.AppImage"
VENV_DIR=".venv"

echo "==> Создание виртуального окружения (.venv)"
if [ ! -d "$VENV_DIR" ]; then
  python3 -m venv "$VENV_DIR"
fi
VENV_PY="$VENV_DIR/bin/python"

echo "==> Проверка зависимостей Python"
"$VENV_PY" -m pip install --upgrade pip pyinstaller
"$VENV_PY" -m pip install -r requirements.txt

echo "==> Сборка бинарника через PyInstaller"
rm -rf build dist "$APP_DIR"
"$VENV_PY" -m PyInstaller \
  --onedir \
  --windowed \
  --name "$APP_NAME" \
  run_gui.py

echo "==> Подготовка структуры AppDir"
mkdir -p "$APP_DIR/usr/bin"
cp -r "dist/$APP_NAME/"* "$APP_DIR/usr/bin/"
cp AppRun "$APP_DIR/AppRun"
cp zmii-ai.desktop "$APP_DIR/zmii-ai.desktop"
cp icon.svg "$APP_DIR/zmii-ai.svg"
chmod +x "$APP_DIR/AppRun" "$APP_DIR/usr/bin/$APP_NAME"

# appimagetool expects an icon matching Icon=zmii-ai
cp icon.svg "$APP_DIR/.DirIcon"

echo "==> Поиск appimagetool"
if command -v appimagetool >/dev/null 2>&1; then
  APPIMAGETOOL="appimagetool"
else
  APPIMAGETOOL="./appimagetool-x86_64.AppImage"
  if [ ! -f "$APPIMAGETOOL" ]; then
    echo "==> Скачивание appimagetool..."
    curl -fsSL -o "$APPIMAGETOOL" \
      "https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage"
    chmod +x "$APPIMAGETOOL"
  fi
fi

echo "==> Сборка $OUT_APPIMAGE"
ARCH=x86_64 "$APPIMAGETOOL" --appimage-extract-and-run "$APP_DIR" "$OUT_APPIMAGE"
echo "==> Готово: $(pwd)/$OUT_APPIMAGE"
