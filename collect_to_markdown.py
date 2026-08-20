#!/usr/bin/env python3
"""
Универсальный скрипт для сбора всех текстовых файлов проекта в один Markdown-файл.

Использование:
    python collect_to_markdown.py [root_dir] [-o output.md] [--max-size 1MB]

Без аргументов собирает текущую директорию и создаёт Markdown-файл
с именем текущей директории, например:

    my_project.md
"""

import argparse
import os
import sys
from pathlib import Path


# === Маппинг расширений → языки для подсветки синтаксиса ===
EXTENSION_TO_LANGUAGE = {
    # Python
    ".py": "python",
    ".pyi": "python",
    ".pyw": "python",

    # JavaScript / TypeScript
    ".js": "javascript",
    ".jsx": "jsx",
    ".ts": "typescript",
    ".tsx": "tsx",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".mts": "typescript",

    # Web
    ".html": "html",
    ".htm": "html",
    ".css": "css",
    ".scss": "scss",
    ".sass": "sass",
    ".less": "less",

    # Данные / конфиги
    ".json": "json",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".toml": "toml",
    ".ini": "ini",
    ".cfg": "ini",
    ".conf": "ini",
    ".env": "bash",
    ".properties": "properties",

    # Shell
    ".sh": "bash",
    ".bash": "bash",
    ".zsh": "bash",
    ".fish": "fish",
    ".ps1": "powershell",
    ".bat": "batch",
    ".cmd": "batch",

    # Системные
    ".dockerfile": "dockerfile",
    ".makefile": "makefile",

    # Языки
    ".go": "go",
    ".rs": "rust",
    ".java": "java",
    ".kt": "kotlin",
    ".kts": "kotlin",
    ".scala": "scala",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".hpp": "cpp",
    ".cc": "cpp",
    ".cs": "csharp",
    ".rb": "ruby",
    ".php": "php",
    ".swift": "swift",
    ".r": "r",
    ".R": "r",
    ".lua": "lua",
    ".pl": "perl",
    ".pm": "perl",

    # SQL
    ".sql": "sql",

    # Документация
    ".md": "markdown",
    ".rst": "rst",
    ".tex": "latex",

    # Прочее
    ".xml": "xml",
    ".graphql": "graphql",
    ".gql": "graphql",
    ".proto": "protobuf",
    ".tf": "hcl",
    ".hcl": "hcl",
    ".nix": "nix",
    ".dart": "dart",
    ".vue": "vue",
    ".svelte": "svelte",
}


# === Директории, которые всегда игнорируются ===
IGNORED_DIRS = {
    ".git",
    ".svn",
    ".hg",
    ".bzr",
    "__pycache__",
    ".mypy_cache",
    ".ruff_cache",
    ".pytest_cache",
    ".tox",
    ".nox",
    ".hypothesis",
    ".venv",
    "venv",
    "env",
    ".env",
    "node_modules",
    ".npm",
    ".yarn",
    ".pnpm-store",
    "bower_components",
    ".idea",
    ".vscode",
    ".vs",
    "dist",
    "build",
    "target",
    "out",
    ".next",
    ".nuxt",
    ".svelte-kit",
    ".cache",
    ".parcel-cache",
    ".turbo",
    "coverage",
    "htmlcov",
    ".nyc_output",
    "__pypackages__",
    ".DS_Store",
    ".Trash",
    "vendor",
    "Pods",
    "Carthage",
    ".gradle",
    ".m2",
    ".dart_tool",
    ".pub-cache",
}


# === Файлы, которые всегда игнорируются ===
IGNORED_FILES = {
    ".DS_Store",
    "Thumbs.db",
    "desktop.ini",
    ".gitignore",
    ".gitattributes",
    ".gitmodules",
    ".env",
    ".env.local",
    ".env.development",
    ".env.production",
    ".env.test",
}


# === Бинарные расширения (игнорируем) ===
BINARY_EXTENSIONS = {
    # Изображения
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".bmp",
    ".ico",
    ".svg",
    ".webp",
    ".tiff",
    ".tif",
    ".psd",
    ".ai",
    ".eps",
    ".raw",
    ".cr2",
    ".nef",

    # Аудио/видео
    ".mp3",
    ".wav",
    ".flac",
    ".aac",
    ".ogg",
    ".wma",
    ".m4a",
    ".mp4",
    ".avi",
    ".mov",
    ".mkv",
    ".wmv",
    ".flv",
    ".webm",
    ".m4v",

    # Архивы
    ".zip",
    ".tar",
    ".gz",
    ".bz2",
    ".xz",
    ".7z",
    ".rar",
    ".tgz",
    ".zst",

    # Документы (бинарные)
    ".pdf",
    ".doc",
    ".docx",
    ".xls",
    ".xlsx",
    ".ppt",
    ".pptx",

    # Исполняемые
    ".exe",
    ".dll",
    ".so",
    ".dylib",
    ".bin",
    ".app",
    ".dmg",
    ".iso",

    # Базы данных
    ".db",
    ".sqlite",
    ".sqlite3",

    # Прочее бинарное
    ".pyc",
    ".pyo",
    ".class",
    ".o",
    ".obj",
    ".lib",
    ".a",
    ".woff",
    ".woff2",
    ".ttf",
    ".otf",
    ".eot",
    ".jar",
    ".war",
    ".ear",
    ".whl",
    ".egg",
    ".lock",
}


def is_binary_file(filepath: Path, sample_size: int = 8192) -> bool:
    """
    Определяет, является ли файл бинарным, читая первые N байт
    и проверяя наличие null-байтов.
    """
    try:
        with open(filepath, "rb") as f:
            chunk = f.read(sample_size)

        if b"\x00" in chunk:
            return True

        # Дополнительная проверка: если больше 30% "непечатных" символов
        # (исключая стандартные управляющие символы), считаем бинарным
        if not chunk:
            return False

        non_text = sum(
            1
            for b in chunk
            if b < 0x20 and b not in (0x09, 0x0A, 0x0D)  # tab, LF, CR
        )

        return (non_text / len(chunk)) > 0.30

    except (OSError, IOError):
        return True


def get_language(filepath: Path) -> str:
    """Определяет язык по расширению файла."""
    ext = filepath.suffix.lower()

    # Специальные случаи для файлов без расширения или с особыми именами
    name = filepath.name.lower()

    if name == "dockerfile":
        return "dockerfile"

    if name == "makefile" or name == "gnumakefile":
        return "makefile"

    if name in ("gemfile", "rakefile", "guardfile"):
        return "ruby"

    if name == "cmakelists.txt":
        return "cmake"

    return EXTENSION_TO_LANGUAGE.get(ext, "")


def should_ignore(filepath: Path, root: Path) -> bool:
    """Проверяет, нужно ли игнорировать файл."""
    try:
        rel = filepath.relative_to(root)
    except ValueError:
        return True

    # Проверяем каждый компонент пути
    for part in rel.parts[:-1]:
        if part in IGNORED_DIRS:
            return True

    # Проверяем имя файла
    if filepath.name in IGNORED_FILES:
        return True

    # Проверяем бинарность по расширению
    if filepath.suffix.lower() in BINARY_EXTENSIONS:
        return True

    return False


def collect_files(
    root: Path,
    max_size: int,
    exclude_path: Path | None = None,
) -> list[Path]:
    """Собирает все подходящие файлы в директории."""
    files = []

    for filepath in root.rglob("*"):
        if not filepath.is_file():
            continue

        if should_ignore(filepath, root):
            continue

        # Исключаем сам выходной файл, если он находится внутри проекта
        if exclude_path is not None:
            try:
                if filepath.resolve() == exclude_path:
                    continue
            except OSError:
                pass

        # Проверка размера
        try:
            if filepath.stat().st_size > max_size:
                continue

            # Дополнительная проверка на бинарность
            if is_binary_file(filepath):
                continue

        except OSError:
            continue

        files.append(filepath)

    # Сортируем для детерминированного вывода
    files.sort()
    return files


def read_file_safe(filepath: Path) -> str | None:
    """
    Читает файл с попытками разных кодировок.
    Возвращает None, если не удалось прочитать.
    """
    encodings = ["utf-8", "utf-8-sig", "latin-1", "cp1251"]

    for enc in encodings:
        try:
            return filepath.read_text(encoding=enc)
        except UnicodeDecodeError:
            continue
        except OSError:
            return None

    return None


def generate_markdown(
    root: Path,
    files: list[Path],
    output_path: Path,
) -> None:
    """Генерирует Markdown-файл из списка файлов."""
    with open(output_path, "w", encoding="utf-8") as out:
        # Заголовок
        out.write(f"# Project Dump: {root.name}\n")
        out.write(f"Total files: {len(files)}\n")
        out.write("---\n")

        # Table of Contents
        out.write("## Table of Contents\n")

        for filepath in files:
            rel = filepath.relative_to(root)
            anchor = str(rel).replace("/", "-").replace(".", "-").lower()
            out.write(f"- [{rel}](#{anchor})\n")

        out.write("\n---\n")

        # Содержимое файлов
        for filepath in files:
            rel = filepath.relative_to(root)
            language = get_language(filepath)
            content = read_file_safe(filepath)

            if content is None:
                continue

            out.write(f"## {rel}\n")
            out.write(f"```{language}\n")
            out.write(content)

            # Гарантируем, что код-блок закрыт корректно
            if not content.endswith("\n"):
                out.write("\n")

            out.write("```\n")
            out.write("---\n")

    print(f"✅ Generated: {output_path} ({len(files)} files)")


def parse_size(size_str: str) -> int:
    """Парсит строку размера (например, '1MB', '500KB') в байты."""
    size_str = size_str.strip().upper().replace(" ", "")

    # Проверяем суффиксы от самых длинных к самым коротким
    multipliers = [
        ("GB", 1024 * 1024 * 1024),
        ("MB", 1024 * 1024),
        ("KB", 1024),
        ("B", 1),
    ]

    for suffix, mult in multipliers:
        if size_str.endswith(suffix):
            try:
                return int(float(size_str[: -len(suffix)]) * mult)
            except ValueError:
                break

    try:
        return int(size_str)
    except ValueError:
        raise ValueError(f"Invalid size format: {size_str}")


def get_default_output_path(root: Path) -> Path:
    """
    Возвращает путь к выходному файлу по умолчанию.

    Имя файла берётся из имени директории, которую собираем.
    Если скрипт запущен без аргументов, это будет имя текущей директории.
    """
    name = root.name or Path.cwd().name or "PROJECT_DUMP"
    return Path.cwd() / f"{name}.md"


def main():
    parser = argparse.ArgumentParser(
        description="Собирает все текстовые файлы проекта в один Markdown-файл."
    )

    parser.add_argument(
        "root",
        nargs="?",
        default=".",
        help="Корневая директория проекта (по умолчанию: текущая)",
    )

    parser.add_argument(
        "-o",
        "--output",
        default=None,
        help=(
            "Путь к выходному Markdown-файлу. "
            "По умолчанию: <имя директории>.md"
        ),
    )

    parser.add_argument(
        "--max-size",
        default="1MB",
        help="Максимальный размер файла (например, '1MB', '500KB'). По умолчанию: 1MB",
    )

    args = parser.parse_args()

    root = Path(args.root).resolve()

    if not root.is_dir():
        print(f"❌ Error: {root} is not a directory", file=sys.stderr)
        sys.exit(1)

    max_size = parse_size(args.max_size)

    if args.output:
        output_path = Path(args.output).resolve()
    else:
        output_path = get_default_output_path(root)

    # Если родительская директория выходного файла не существует — создаём её
    output_path.parent.mkdir(parents=True, exist_ok=True)

    print(f"📂 Scanning: {root}")
    print(f"📏 Max file size: {max_size} bytes")
    print(f"📝 Output file: {output_path}")

    files = collect_files(
        root=root,
        max_size=max_size,
        exclude_path=output_path,
    )

    if not files:
        print("⚠️  No files found matching criteria")
        sys.exit(0)

    print(f"📄 Found {len(files)} text files")

    generate_markdown(root, files, output_path)


if __name__ == "__main__":
    main()