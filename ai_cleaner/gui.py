"""Beginner-friendly Tkinter GUI for ai_cleaner."""

from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .cleaner import CleanStats, clean_text
from .detector import AnalysisReport, analyze_text
from .io_utils import read_clipboard, read_file_text, write_clipboard, write_file_text


# (kwarg name in clean_text, Russian label, default in manual mode)
MANUAL_OPTIONS: list[tuple[str, str, bool]] = [
    ("remove_invisible", "Скрытые символы и невидимые метки", True),
    ("replace_special_spaces", "Необычные пробелы (неразрывные, узкие)", True),
    ("replace_dashes", "Длинные и средние тире (— –) → дефис (-)", True),
    ("replace_smart_quotes", "«Умные» английские кавычки (“ ” ‘ ’) → обычные", True),
    ("replace_misc_typo", "Символы многоточия (…) и маркеры (• ▪ ◦)", True),
    ("fix_homoglyphs", "Похожие латинские буквы внутри русских слов", True),
    ("remove_meta", "Фразы ИИ в начале/конце («Конечно! Вот…»)", True),
    ("normalize_whitespace", "Лишние пробелы и пустые строки", True),
    ("strip_md", "Markdown-разметка (**жирный**, ### заголовки)", False),
    ("normalize_guillemets", "Кавычки-ёлочки (« ») → обычные (\")", False),
]

AUTO_SETTINGS: dict[str, bool] = {
    "remove_invisible": True,
    "replace_special_spaces": True,
    "replace_dashes": True,
    "replace_smart_quotes": True,
    "replace_misc_typo": True,
    "fix_homoglyphs": True,
    "remove_meta": True,
    "normalize_whitespace": True,
    "strip_md": True,
    "normalize_guillemets": False,
}


def _format_stats_ru(stats: CleanStats, before: AnalysisReport, after: AnalysisReport) -> str:
    total = (
        stats.invisible_removed
        + stats.special_spaces_replaced
        + stats.typography_replaced
        + stats.homoglyphs_fixed
        + stats.meta_phrases_removed
        + stats.markdown_stripped
    )
    lines = [
        f"Готово! Признаки ИИ: было {before.ai_score}/100 → стало {after.ai_score}/100.",
    ]
    if total == 0:
        lines.append("Скрытых символов и артефактов для удаления не найдено.")
    else:
        parts = []
        if stats.invisible_removed:
            parts.append(f"скрытых символов: {stats.invisible_removed}")
        if stats.special_spaces_replaced:
            parts.append(f"необычных пробелов: {stats.special_spaces_replaced}")
        if stats.typography_replaced:
            parts.append(f"тире/кавычек/многоточий: {stats.typography_replaced}")
        if stats.homoglyphs_fixed:
            parts.append(f"букв-подмен: {stats.homoglyphs_fixed}")
        if stats.meta_phrases_removed:
            parts.append(f"фраз ИИ: {stats.meta_phrases_removed}")
        if stats.markdown_stripped:
            parts.append(f"Markdown-элементов: {stats.markdown_stripped}")
        lines.append("Исправлено — " + ", ".join(parts) + ".")

    if after.cliches_found:
        found = ", ".join(f"«{k}»" for k in list(after.cliches_found)[:5])
        extra = f" и ещё {len(after.cliches_found) - 5}" if len(after.cliches_found) > 5 else ""
        lines.append(f"Обратите внимание: остались речевые штампы ИИ ({found}{extra}) — их лучше переписать своими словами.")
    return "\n".join(lines)


class AICleanerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("zmii-ai — Очистка текста от признаков ИИ")
        self.root.geometry("1040x720")
        self.root.minsize(820, 560)

        self.current_file: Path | None = None
        self.mode_var = tk.StringVar(value="auto")
        self.option_vars: dict[str, tk.BooleanVar] = {
            key: tk.BooleanVar(value=default) for key, _, default in MANUAL_OPTIONS
        }

        self._setup_style()
        self._build_ui()
        self._on_mode_change()

    def _setup_style(self) -> None:
        style = ttk.Style(self.root)
        for theme in ("vista", "clam"):
            if theme in style.theme_names():
                style.theme_use(theme)
                break
        style.configure("Title.TLabel", font=("Segoe UI", 14, "bold"))
        style.configure("Subtitle.TLabel", font=("Segoe UI", 9), foreground="#555555")
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), padding=(16, 8))
        style.configure("Mode.TRadiobutton", font=("Segoe UI", 10, "bold"))

    def _build_ui(self) -> None:
        outer = ttk.Frame(self.root, padding=12)
        outer.pack(fill=tk.BOTH, expand=True)

        # Header
        header = ttk.Frame(outer)
        header.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(header, text="Очистка текста от признаков ИИ", style="Title.TLabel").pack(anchor=tk.W)
        ttk.Label(
            header,
            text="Вставьте текст или откройте файл (.txt, .md, .docx, .pdf) — программа найдёт и уберёт скрытые символы и следы ИИ.",
            style="Subtitle.TLabel",
        ).pack(anchor=tk.W)

        # Mode selector frame
        mode_frame = ttk.LabelFrame(outer, text="Выберите режим работы", padding=10)
        mode_frame.pack(fill=tk.X, pady=(0, 8))

        mode_row = ttk.Frame(mode_frame)
        mode_row.pack(fill=tk.X)
        ttk.Radiobutton(
            mode_row,
            text="Автоматический (рекомендуется)",
            value="auto",
            variable=self.mode_var,
            style="Mode.TRadiobutton",
            command=self._on_mode_change,
        ).pack(side=tk.LEFT, padx=(0, 24))
        ttk.Radiobutton(
            mode_row,
            text="Ручной (выбрать настройки самому)",
            value="manual",
            variable=self.mode_var,
            style="Mode.TRadiobutton",
            command=self._on_mode_change,
        ).pack(side=tk.LEFT)

        # Auto description
        self.auto_panel = ttk.Frame(mode_frame, padding=(4, 8, 4, 2))
        ttk.Label(
            self.auto_panel,
            text=(
                "Ничего настраивать не нужно. Программа сама уберёт скрытые символы, необычные пробелы, "
                "длинные тире, «умные» кавычки, многоточия, латинские буквы-подмены, "
                "типичные фразы ИИ и лишнюю разметку Markdown. Кавычки-ёлочки (« ») сохранятся."
            ),
            wraplength=960,
            foreground="#333333",
        ).pack(anchor=tk.W)

        # Manual checkboxes
        self.manual_panel = ttk.Frame(mode_frame, padding=(4, 8, 4, 2))
        grid = ttk.Frame(self.manual_panel)
        grid.pack(fill=tk.X)
        half = (len(MANUAL_OPTIONS) + 1) // 2
        for idx, (key, label, _) in enumerate(MANUAL_OPTIONS):
            row = idx % half
            col = idx // half
            ttk.Checkbutton(grid, text=label, variable=self.option_vars[key]).grid(
                row=row, column=col, sticky=tk.W, padx=(0, 24), pady=2
            )
        quick_btns = ttk.Frame(self.manual_panel)
        quick_btns.pack(anchor=tk.W, pady=(6, 0))
        ttk.Button(quick_btns, text="Выбрать всё", command=lambda: self._set_all_options(True)).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(quick_btns, text="Снять всё", command=lambda: self._set_all_options(False)).pack(side=tk.LEFT)

        # Action toolbar
        toolbar = ttk.Frame(outer)
        toolbar.pack(fill=tk.X, pady=(0, 8))

        ttk.Button(toolbar, text="Открыть файл…", command=self.open_file).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(toolbar, text="Вставить из буфера", command=self.paste_input).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(toolbar, text="Очистить поле", command=self.clear_all).pack(side=tk.LEFT)

        ttk.Button(toolbar, text="Очистить текст", style="Accent.TButton", command=self.run_clean).pack(side=tk.RIGHT)
        ttk.Button(toolbar, text="Проверить без очистки", command=self.run_analyze).pack(side=tk.RIGHT, padx=(0, 8))

        # Side-by-side text editors
        panes = ttk.Panedwindow(outer, orient=tk.HORIZONTAL)
        panes.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        left_frame = ttk.LabelFrame(panes, text="Исходный текст", padding=6)
        right_frame = ttk.LabelFrame(panes, text="Очищенный текст", padding=6)
        panes.add(left_frame, weight=1)
        panes.add(right_frame, weight=1)

        self.input_text = self._make_text_widget(left_frame)
        self.input_meta = ttk.Label(left_frame, text="Символов: 0", style="Subtitle.TLabel")
        self.input_meta.pack(anchor=tk.W, pady=(4, 0))
        self.input_text.bind("<<Modified>>", self._on_input_modified)

        self.output_text = self._make_text_widget(right_frame)
        out_btns = ttk.Frame(right_frame)
        out_btns.pack(fill=tk.X, pady=(4, 0))
        ttk.Button(out_btns, text="Скопировать результат", command=self.copy_output).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(out_btns, text="Сохранить в файл…", command=self.save_output).pack(side=tk.LEFT)
        self.output_meta = ttk.Label(out_btns, text="", style="Subtitle.TLabel")
        self.output_meta.pack(side=tk.RIGHT)

        # Report panel
        report_frame = ttk.LabelFrame(outer, text="Что найдено и сделано", padding=6)
        report_frame.pack(fill=tk.X)
        self.report_text = tk.Text(
            report_frame,
            height=6,
            wrap=tk.WORD,
            font=("Segoe UI", 9),
            bg="#f8f9fa",
            relief=tk.FLAT,
            state=tk.DISABLED,
        )
        self._attach_context_menu(self.report_text)
        self._attach_shortcuts(self.report_text)
        rep_scroll = ttk.Scrollbar(report_frame, orient=tk.VERTICAL, command=self.report_text.yview)
        self.report_text.configure(yscrollcommand=rep_scroll.set)
        rep_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.report_text.pack(fill=tk.X, expand=True)

        self._set_report("Вставьте текст слева или откройте файл, затем нажмите «Очистить текст».")

    def _make_text_widget(self, parent: ttk.Frame) -> tk.Text:
        container = ttk.Frame(parent)
        container.pack(fill=tk.BOTH, expand=True)
        widget = tk.Text(container, wrap=tk.WORD, font=("Segoe UI", 10), undo=True)
        scroll = ttk.Scrollbar(container, orient=tk.VERTICAL, command=widget.yview)
        widget.configure(yscrollcommand=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        widget.pack(fill=tk.BOTH, expand=True)
        self._attach_context_menu(widget)
        self._attach_shortcuts(widget)
        return widget

    def _attach_shortcuts(self, widget: tk.Text) -> None:
        """Make Ctrl+A/C/V/X/Z/Y work on any keyboard layout (incl. Russian on Windows)."""

        def _on_ctrl_key(event: tk.Event) -> str | None:
            # Ignore when Ctrl is not pressed or when Alt is held (AltGr on some layouts)
            if not (event.state & 0x4) or (event.state & 0x20000):
                return None

            code = event.keycode
            shift = bool(event.state & 0x1)
            readonly = str(widget.cget("state")) == tk.DISABLED

            # Virtual keycodes are layout-independent on Windows
            if code == 65:  # A - select all
                widget.tag_add(tk.SEL, "1.0", "end-1c")
                widget.mark_set(tk.INSERT, "end-1c")
                widget.see(tk.INSERT)
                return "break"
            if code == 67:  # C - copy
                widget.event_generate("<<Copy>>")
                return "break"
            if readonly:
                return None
            if code == 88:  # X - cut
                widget.event_generate("<<Cut>>")
                return "break"
            if code == 86:  # V - paste (replace selection if present)
                if widget.tag_ranges(tk.SEL):
                    widget.delete(tk.SEL_FIRST, tk.SEL_LAST)
                widget.event_generate("<<Paste>>")
                return "break"
            if code == 90:  # Z - undo / Ctrl+Shift+Z - redo
                widget.event_generate("<<Redo>>" if shift else "<<Undo>>")
                return "break"
            if code == 89:  # Y - redo
                widget.event_generate("<<Redo>>")
                return "break"
            return None

        widget.bind("<KeyPress>", _on_ctrl_key, add="+")

    def _attach_context_menu(self, widget: tk.Text) -> None:
        menu = tk.Menu(widget, tearoff=0)
        menu.add_command(label="Вырезать", command=lambda: widget.event_generate("<<Cut>>"))
        menu.add_command(label="Копировать", command=lambda: widget.event_generate("<<Copy>>"))
        menu.add_command(label="Вставить", command=lambda: widget.event_generate("<<Paste>>"))
        menu.add_separator()
        menu.add_command(label="Выделить всё", command=lambda: widget.tag_add(tk.SEL, "1.0", "end-1c"))
        widget.bind("<Button-3>", lambda e: menu.tk_popup(e.x_root, e.y_root))

    def _on_mode_change(self) -> None:
        if self.mode_var.get() == "auto":
            self.manual_panel.pack_forget()
            self.auto_panel.pack(fill=tk.X)
        else:
            self.auto_panel.pack_forget()
            self.manual_panel.pack(fill=tk.X)

    def _set_all_options(self, value: bool) -> None:
        for var in self.option_vars.values():
            var.set(value)

    def _get_input(self) -> str:
        return self.input_text.get("1.0", "end-1c")

    def _set_output(self, text: str) -> None:
        self.output_text.delete("1.0", tk.END)
        self.output_text.insert("1.0", text)
        self.output_meta.config(text=f"Символов: {len(text)}")

    def _set_report(self, text: str) -> None:
        self.report_text.config(state=tk.NORMAL)
        self.report_text.delete("1.0", tk.END)
        self.report_text.insert("1.0", text)
        self.report_text.config(state=tk.DISABLED)

    def _on_input_modified(self, _event: tk.Event) -> None:
        if self.input_text.edit_modified():
            count = len(self._get_input())
            self.input_meta.config(text=f"Символов: {count}")
            self.input_text.edit_modified(False)

    def _current_clean_kwargs(self) -> dict[str, bool]:
        if self.mode_var.get() == "auto":
            return dict(AUTO_SETTINGS)
        return {key: var.get() for key, var in self.option_vars.items()}

    def open_file(self) -> None:
        path_str = filedialog.askopenfilename(
            title="Выберите файл",
            filetypes=[
                ("Поддерживаемые файлы", "*.txt *.md *.markdown *.docx *.pdf"),
                ("Текст и Markdown", "*.txt *.md *.markdown"),
                ("Документы Word", "*.docx"),
                ("PDF", "*.pdf"),
                ("Все файлы", "*.*"),
            ],
        )
        if not path_str:
            return
        try:
            path = Path(path_str)
            content = read_file_text(path)
        except Exception as exc:
            messagebox.showerror("Не удалось открыть файл", str(exc))
            return
        self.current_file = path
        self.input_text.delete("1.0", tk.END)
        self.input_text.insert("1.0", content)
        self._set_report(f"Открыт файл: {path.name}. Нажмите «Проверить без очистки» или «Очистить текст».")

    def paste_input(self) -> None:
        try:
            content = read_clipboard()
        except Exception as exc:
            messagebox.showerror("Ошибка буфера обмена", str(exc))
            return
        if not content:
            messagebox.showinfo("Буфер пуст", "В буфере обмена сейчас нет текста.")
            return
        self.current_file = None
        self.input_text.delete("1.0", tk.END)
        self.input_text.insert("1.0", content)
        self._set_report("Текст вставлен из буфера обмена.")

    def clear_all(self) -> None:
        self.current_file = None
        self.input_text.delete("1.0", tk.END)
        self.output_text.delete("1.0", tk.END)
        self.output_meta.config(text="")
        self._set_report("Поля очищены.")

    def run_analyze(self) -> None:
        text = self._get_input()
        if not text.strip():
            messagebox.showinfo("Нет текста", "Сначала вставьте текст или откройте файл.")
            return
        report = analyze_text(text)
        self._set_report(report.to_text())

    def run_clean(self) -> None:
        text = self._get_input()
        if not text.strip():
            messagebox.showinfo("Нет текста", "Сначала вставьте текст или откройте файл.")
            return
        before = analyze_text(text)
        cleaned, stats = clean_text(text, **self._current_clean_kwargs())
        after = analyze_text(cleaned)
        self._set_output(cleaned)
        self._set_report(_format_stats_ru(stats, before, after))

    def copy_output(self) -> None:
        result = self.output_text.get("1.0", "end-1c")
        if not result:
            messagebox.showinfo("Пусто", "Сначала нажмите «Очистить текст».")
            return
        try:
            write_clipboard(result)
        except Exception as exc:
            messagebox.showerror("Ошибка буфера обмена", str(exc))
            return
        self.output_meta.config(text=f"Символов: {len(result)} (скопировано!)")

    def save_output(self) -> None:
        result = self.output_text.get("1.0", "end-1c")
        if not result:
            messagebox.showinfo("Пусто", "Сначала нажмите «Очистить текст».")
            return

        default_name = "cleaned.txt"
        default_ext = ".txt"
        if self.current_file is not None:
            ext = ".txt" if self.current_file.suffix.lower() == ".pdf" else self.current_file.suffix
            default_name = f"{self.current_file.stem}_clean{ext}"
            default_ext = ext

        save_str = filedialog.asksaveasfilename(
            title="Сохранить очищенный текст",
            initialfile=default_name,
            defaultextension=default_ext,
            filetypes=[
                ("Текстовый файл", "*.txt"),
                ("Markdown", "*.md"),
                ("Документ Word", "*.docx"),
                ("Все файлы", "*.*"),
            ],
        )
        if not save_str:
            return
        try:
            saved = write_file_text(Path(save_str), result)
        except Exception as exc:
            messagebox.showerror("Не удалось сохранить", str(exc))
            return
        messagebox.showinfo("Сохранено", f"Файл успешно сохранён:\n{saved}")


def launch_gui() -> None:
    root = tk.Tk()
    AICleanerApp(root)
    root.mainloop()


if __name__ == "__main__":
    launch_gui()
