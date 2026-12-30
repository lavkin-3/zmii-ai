"""CLI entry point for ai_cleaner."""

import argparse
import sys
from pathlib import Path

from .cleaner import clean_text
from .detector import analyze_text
from .io_utils import read_clipboard, read_file_text, write_clipboard, write_file_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai_cleaner",
        description="Анализ и очистка русских текстов от скрытых символов, тире и признаков ИИ.",
    )
    parser.add_argument("input", nargs="?", help="Путь к файлу (.txt, .md, .docx, .pdf)")
    parser.add_argument("-o", "--output", help="Путь для сохранения очищенного файла")
    parser.add_argument("--clipboard", action="store_true", help="Читать (и при --clean писать) из буфера обмена")
    parser.add_argument("--analyze", action="store_true", help="Показать отчет анализа текста")
    parser.add_argument("--clean", action="store_true", help="Очистить текст")
    parser.add_argument("--strip-md", action="store_true", help="Удалить Markdown-разметку (**жирный**, ### заголовки)")
    parser.add_argument("--keep-meta", action="store_true", help="Не удалять вводные/завершающие мета-фразы ИИ")
    parser.add_argument("--no-homoglyphs", action="store_true", help="Не заменять латинские гомоглифы в кириллице")
    parser.add_argument("--ascii-quotes", action="store_true", help="Заменять «ёлочки» на обычные кавычки \"")
    parser.add_argument("--gui", action="store_true", help="Запустить графический интерфейс (Tkinter)")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.gui:
        from .gui import launch_gui

        launch_gui()
        return 0

    if not args.analyze and not args.clean:
        args.analyze = True

    if args.clipboard:
        text = read_clipboard()
        input_path = None
    elif args.input:
        input_path = Path(args.input)
        if not input_path.exists():
            print(f"Файл не найден: {input_path}", file=sys.stderr)
            return 1
        text = read_file_text(input_path)
    else:
        parser.print_help()
        return 1

    if args.analyze:
        report = analyze_text(text)
        print(report.to_text())

    if args.clean:
        cleaned, stats = clean_text(
            text,
            strip_md=args.strip_md,
            remove_meta=not args.keep_meta,
            fix_homoglyphs=not args.no_homoglyphs,
            normalize_guillemets=args.ascii_quotes,
        )
        print(
            "\n=== Очистка завершена ===\n"
            f"Удалено скрытых символов: {stats.invisible_removed}\n"
            f"Нормализовано пробелов: {stats.special_spaces_replaced}\n"
            f"Заменено типографики (тире/кавычки/…): {stats.typography_replaced}\n"
            f"Исправлено гомоглифов: {stats.homoglyphs_fixed}\n"
            f"Удалено мета-фраз ИИ: {stats.meta_phrases_removed}\n"
            f"Убрано Markdown-элементов: {stats.markdown_stripped}"
        )

        if args.clipboard:
            write_clipboard(cleaned)
            print("Результат записан в буфер обмена.")
        else:
            assert input_path is not None
            if args.output:
                out_path = Path(args.output)
            else:
                out_path = input_path.with_name(f"{input_path.stem}_clean{input_path.suffix}")
            saved = write_file_text(out_path, cleaned)
            print(f"Сохранено в: {saved}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
