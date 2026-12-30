# zmii-ai (Linux AppImage)

Локальная утилита с графическим интерфейсом (Tkinter) для анализа и очистки русских текстов от скрытых символов, длинных тире, умных кавычек, гомоглифов и других признаков ИИ.

> На Windows нельзя напрямую собрать нативный Linux `.AppImage` (здесь также не установлен дистрибутив WSL). Поэтому в этой папке подготовлен полный комплект для сборки одной командой на любом Linux (или в WSL / GitHub Actions).

## Зависимости на Linux (Ubuntu / Debian)
```bash
sudo apt update
sudo apt install -y python3 python3-pip python3-venv python3-tk xclip curl fuse libfuse2
```

## Сборка `.AppImage`
```bash
cd zmii-ai-linux
chmod +x build_appimage.sh AppRun
./build_appimage.sh
```
После завершения рядом появится файл `zmii-ai-x86_64.AppImage`.

## Запуск без сборки
```bash
python3 -m pip install -r requirements.txt
python3 run_gui.py
```
