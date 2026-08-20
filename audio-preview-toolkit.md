# Project Dump: audio-preview-toolkit
Total files: 15
---
## Table of Contents
- [.devcontainer/devcontainer.json](#-devcontainer-devcontainer-json)
- [.github/dependabot.yml](#-github-dependabot-yml)
- [.github/workflows/ci-cd.yml](#-github-workflows-ci-cd-yml)
- [.pre-commit-config.yaml](#-pre-commit-config-yaml)
- [Dockerfile](#dockerfile)
- [README.md](#readme-md)
- [collect_to_markdown.py](#collect_to_markdown-py)
- [pyproject.toml](#pyproject-toml)
- [requirements-dev.txt](#requirements-dev-txt)
- [requirements.txt](#requirements-txt)
- [src/audio_toolkit/__init__.py](#src-audio_toolkit-__init__-py)
- [src/audio_toolkit/analyzer.py](#src-audio_toolkit-analyzer-py)
- [src/audio_toolkit/composer.py](#src-audio_toolkit-composer-py)
- [tests/test_analyzer.py](#tests-test_analyzer-py)
- [tests/test_composer.py](#tests-test_composer-py)

---
## .devcontainer/devcontainer.json
```json
{
  "name": "Audio Preview Toolkit Dev",
  "build": {
    "dockerfile": "../Dockerfile"
  },
  "customizations": {
    "vscode": {
      "extensions": [
        "ms-python.python",
        "charliermarsh.ruff",
        "ms-azuretools.vscode-docker"
      ],
      "settings": {
        "python.defaultInterpreterPath": "/usr/local/bin/python",
        "python.testing.pytestEnabled": true,
        "python.testing.pytestArgs": ["tests"],
        "editor.formatOnSave": true,
        "editor.codeActionsOnSave": {
          "source.organizeImports": "explicit",
          "source.fixAll": "explicit"
        }
      }
    }
  },
  // Ensure pre-commit is initialized when the container is created
  "postCreateCommand": "pre-commit install"
}
```
---
## .github/dependabot.yml
```yaml
# .github/dependabot.yml
version: 2
updates:
  # 1. GitHub Actions
  - package-ecosystem: "github-actions"
    directory: "/"
    schedule:
      interval: "weekly"
      day: "monday"
      time: "09:00"
    commit-message:
      prefix: "chore"
      include: "scope"

  # 2. Python Dependencies
  - package-ecosystem: "pip"
    directory: "/"
    schedule:
      interval: "weekly"
      day: "monday"
      time: "09:00"
    commit-message:
      prefix: "chore"
      include: "scope"
    groups:
      python-minor-patch:
        update-types: ["minor", "patch"]
        patterns: ["*"]
```
---
## .github/workflows/ci-cd.yml
```yaml
name: CI/CD Pipeline

on:
  push:
    branches: [ "main" ]
    tags: [ "v*" ]
  pull_request:
    branches: [ "main" ]

env:
  PYTHON_VERSION: "3.11"

permissions:
  contents: read

jobs:
  lint-and-test:
    name: Lint & Test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: ${{ env.PYTHON_VERSION }}
          cache: 'pip'

      - name: Install system dependencies (ffmpeg)
        run: |
          sudo apt-get update
          sudo apt-get install -y ffmpeg

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements-dev.txt
          # 🔑 Explicitly ensure pre-commit is installed
          pip install pre-commit

      - name: Run pre-commit hooks
        run: pre-commit run --all-files

      - name: Run unit tests
        run: pytest tests/ -v

  publish-pypi:
    name: Build & Publish to PyPI
    runs-on: ubuntu-latest
    needs: lint-and-test
    if: startsWith(github.ref, 'refs/tags/v')
    permissions:
      id-token: write
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: ${{ env.PYTHON_VERSION }}

      - name: Install build dependencies
        run: |
          python -m pip install --upgrade pip
          pip install build twine

      - name: Build package
        run: python -m build

      - name: Publish to PyPI
        uses: pypa/gh-action-pypi-publish@release/v1
        with:
          password: ${{ secrets.PYPI_API_TOKEN }}
```
---
## .pre-commit-config.yaml
```yaml
repos:
  # Standard file checks
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v6.0.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
        args: ['--maxkb=1000']

  # Ruff: Linting and Formatting (Replaces Black, isort, flake8)
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.15.17
    hooks:
      - id: ruff
        args: [ --fix ]
      - id: ruff-format
```
---
## Dockerfile
```dockerfile
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install ffmpeg (for pydub) and git (for pre-commit)
RUN apt-get update && \
    apt-get install -y --no-install-recommends ffmpeg git && \
    rm -rf /var/lib/apt/lists/*

# Set the working directory inside the container
WORKDIR /workspace

# 🔑 CRITICAL: Copy the dev requirements file (not requirements.txt)
COPY requirements-dev.txt .

# Install dependencies (this installs the toolkit in editable mode + dev tools)
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements-dev.txt

# Copy the rest of the repository code
COPY . .

# Automatically install git hooks
RUN pre-commit install || true

# Keep the container running for VS Code to attach to
CMD ["sleep", "infinity"]
```
---
## README.md
```markdown
# 🎵 audio-preview-toolkit

[![PyPI version](https://img.shields.io/pypi/v/audio-preview-toolkit.svg)](https://pypi.org/project/audio-preview-toolkit/)
[![Python Version](https://img.shields.io/pypi/pyversions/audio-preview-toolkit.svg)](https://pypi.org/project/audio-preview-toolkit/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A pure, source-agnostic Python toolkit for generating **smart, loudness-optimized audio previews**.

Instead of blindly cutting the first N seconds of a track, `audio-preview-toolkit` uses a sliding-window RMS (Root Mean Square) analysis to dynamically find the loudest, most energetic parts of your audio. It then seamlessly trims, crossfades, and concatenates multiple tracks into a single, professional-sounding preview (perfect for vinyl releases, podcasts, or music streaming cards).

## ✨ Features

- 🧠 **Smart Loudness Analysis**: Automatically skips silent intros/outros and finds the "meat" of the track using RMS amplitude analysis.
- ⚖️ **Dynamic Duration Splitting**: Automatically divides the target preview duration evenly across the provided tracks (e.g., 4 tracks = 7.5s each for a 30s preview).
- 🎛️ **Professional Audio Polishing**: Applies seamless crossfades between segments and master fade-in/fade-out effects.
- 🚀 **Async-First Design**: The core composer runs CPU-intensive `pydub` operations in a thread pool, ensuring it never blocks your `asyncio` event loop.
- 🔌 **Source-Agnostic**: Zero network dependencies. It operates purely on local file paths, making it incredibly easy to test, mock, and integrate into any architecture (FastAPI, ARQ, Celery, CLI, etc.).

## ⚠️ Prerequisites

This library relies on [`pydub`](https://github.com/jiaaro/pydub), which requires **`ffmpeg`** to be installed on your host system or inside your Docker container to read, process, and export audio files.

**Ubuntu/Debian:**
```bash
sudo apt-get update && sudo apt-get install -y ffmpeg
```

**macOS (Homebrew):**
```bash
brew install ffmpeg
```

**Docker:**
```dockerfile
RUN apt-get update && apt-get install -y ffmpeg
```

## 📦 Installation

Install the latest version from PyPI:

```bash
pip install audio-preview-toolkit
```

## 🚀 Quick Start

### 1. Generate a Smart Preview (Async)
The primary use case. Pass a list of local audio file paths, and get back a perfectly mixed, 30-second MP3 preview.

```python
import asyncio
from audio_toolkit import generate_smart_preview

async def main():
    # Provide a list of local audio files
    track_paths = [
        "path/to/track_01.mp3",
        "path/to/track_02.mp3",
        "path/to/track_03.mp3",
        "path/to/track_04.mp3",
    ]

    print("🎵 Generating smart preview...")

    output_path = await generate_smart_preview(
        input_files=track_paths,
        output_path="vinyl_release_preview.mp3",
        target_total_duration_ms=30000,  # 30 seconds total
        max_tracks=4,                    # Use up to 4 tracks
        crossfade_ms=500,                # 500ms overlap between tracks
        fade_in_out_ms=500,              # Master fade in/out
        export_bitrate="192k"
    )

    print(f"✅ Preview saved to: {output_path}")

if __name__ == "__main__":
    asyncio.run(main())
```

### 2. Find the Loudest Segment (Sync)
If you want to build your own custom audio processing pipeline, you can use the underlying analyzer directly.

```python
from pydub import AudioSegment
from audio_toolkit import find_loudest_segment

# Load an audio file
audio = AudioSegment.from_file("my_long_track.mp3")

# Find the loudest 10-second window
best_part = find_loudest_segment(audio, target_duration_ms=10000)

# Export just that loud part
best_part.export("loudest_10_seconds.mp3", format="mp3")
```

## 🛠️ API Reference

### `generate_smart_preview(...)`
An async wrapper that runs the audio processing in a background thread.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `input_files` | `List[str \| Path]` | *Required* | List of local paths to audio files. |
| `output_path` | `str \| Path` | *Required* | Where to save the final generated MP3. |
| `target_total_duration_ms` | `int` | `30000` | Target length of the final preview in milliseconds. |
| `max_tracks` | `int` | `4` | Maximum number of tracks to include from the input list. |
| `crossfade_ms` | `int` | `500` | Overlap in milliseconds between concatenated segments. |
| `fade_in_out_ms` | `int` | `500` | Master fade-in and fade-out duration at the start/end. |
| `export_bitrate` | `str` | `"192k"` | MP3 export bitrate. |

### `find_loudest_segment(audio, target_duration_ms)`
A synchronous function that analyzes a `pydub.AudioSegment` and returns the contiguous window with the highest RMS amplitude.

---

## 🧪 Development & Testing

If you want to contribute or run the test suite locally, clone the repository and set up the development environment:

```bash
# Clone the repo
git clone https://github.com/nikiforidi/audio-preview-toolkit.git
cd audio-preview-toolkit

# Create a virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install core + dev dependencies (pytest, ruff, pre-commit)
pip install -r requirements-dev.txt

# Run the test suite
pytest tests/ -v
```

### Using the Dev Container
This repository includes a `.devcontainer` configuration. If you use VS Code, simply click **"Reopen in Container"** to get a fully pre-configured environment with Python 3.11, `ffmpeg`, and `git` pre-installed.

---

## 📄 License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
```
---
## collect_to_markdown.py
```python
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
```
---
## pyproject.toml
```toml
[build-system]
requires = ["setuptools>=61.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "audio-preview-toolkit"
version = "0.1.0"
description = "A pure audio processing toolkit for generating smart previews (loudness analysis, trimming, crossfading)."
readme = "README.md"
requires-python = ">=3.11"
dependencies = [
    "pydub>=0.25.1",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "ruff>=0.3.0"
]

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```
---
## requirements-dev.txt
```
-r requirements.txt
-e .
pytest>=8.0.0
pytest-asyncio>=0.23.0
ruff>=0.3.0
pre-commit>=3.6.0
```
---
## requirements.txt
```
pydub>=0.25.1
```
---
## src/audio_toolkit/__init__.py
```python
from .composer import generate_smart_preview
from .analyzer import find_loudest_segment

__all__ = [
    "generate_smart_preview",
    "find_loudest_segment",
]
```
---
## src/audio_toolkit/analyzer.py
```python
from pydub import AudioSegment


def find_loudest_segment(audio: AudioSegment, target_duration_ms: int) -> AudioSegment:
    """
    Finds the loudest contiguous segment of the target duration using RMS analysis.
    If the audio is shorter than the target duration, it returns the entire audio.
    """
    if len(audio) <= target_duration_ms:
        return audio

    step_ms = 1000  # Slide the window in 1-second increments
    max_rms = -1
    best_start = 0

    for i in range(0, len(audio) - target_duration_ms + 1, step_ms):
        chunk = audio[i : i + target_duration_ms]
        rms = chunk.rms
        if rms > max_rms:
            max_rms = rms
            best_start = i

    return audio[best_start : best_start + target_duration_ms]
```
---
## src/audio_toolkit/composer.py
```python
import asyncio
from pathlib import Path
from typing import List, Union

from pydub import AudioSegment

from .analyzer import find_loudest_segment

PathLike = Union[str, Path]


def _process_tracks_sync(
    input_files: List[PathLike],
    target_total_duration_ms: int,
    max_tracks: int,
    crossfade_ms: int,
    fade_in_out_ms: int,
    export_bitrate: str,
    output_path: PathLike,
) -> str:
    """Synchronous core logic for audio processing."""
    tracks_to_use = input_files[:max_tracks]
    duration_per_track_ms = target_total_duration_ms // len(tracks_to_use)

    combined_audio: AudioSegment | None = None

    for file_path in tracks_to_use:
        audio = AudioSegment.from_file(str(file_path))
        best_segment = find_loudest_segment(audio, duration_per_track_ms)

        if combined_audio is None:
            combined_audio = best_segment
        else:
            combined_audio = combined_audio.append(best_segment, crossfade=crossfade_ms)

    if combined_audio is None:
        raise ValueError("No valid audio tracks were processed.")

    # 🔑 FIX: Only apply fades if the duration is greater than 0.
    # pydub throws a TypeError if you pass 0 to fade_in() or fade_out().
    if fade_in_out_ms > 0:
        final_audio = combined_audio.fade_in(fade_in_out_ms).fade_out(fade_in_out_ms)
    else:
        final_audio = combined_audio

    # Export
    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    final_audio.export(str(out_path), format="mp3", bitrate=export_bitrate)

    return str(out_path.absolute())


async def generate_smart_preview(
    input_files: List[PathLike],
    output_path: PathLike,
    target_total_duration_ms: int = 30000,
    max_tracks: int = 4,
    crossfade_ms: int = 500,
    fade_in_out_ms: int = 500,
    export_bitrate: str = "192k",
) -> str:
    """
    Generates a smart audio preview from a list of local audio files.
    Runs CPU-intensive pydub operations in a thread pool to avoid blocking asyncio.
    """
    if not input_files:
        raise ValueError("At least one input file is required")

    return await asyncio.to_thread(
        _process_tracks_sync,
        input_files,
        target_total_duration_ms,
        max_tracks,
        crossfade_ms,
        fade_in_out_ms,
        export_bitrate,
        output_path,
    )
```
---
## tests/test_analyzer.py
```python
from pydub import AudioSegment
from pydub.generators import Sine
from audio_toolkit.analyzer import find_loudest_segment


def test_find_loudest_segment_shorter_than_target():
    """If audio is shorter than target, it should return the whole audio."""
    # Create 2 seconds of audio
    audio = AudioSegment.silent(duration=2000)

    # Request 5 seconds
    result = find_loudest_segment(audio, target_duration_ms=5000)

    assert len(result) == 2000
    assert result == audio


def test_find_loudest_segment_finds_loud_burst():
    """Should correctly identify the window with the highest RMS amplitude."""
    # Create 10 seconds of total audio
    # 0-3s: Silent
    # 3-6s: Loud (Sine wave at 440Hz)
    # 6-10s: Silent
    silent_1 = AudioSegment.silent(duration=3000)
    loud_burst = Sine(440).to_audio_segment(
        duration=3000, volume=-3.0
    )  # -3 dBFS (loud)
    silent_2 = AudioSegment.silent(duration=4000)

    audio = silent_1 + loud_burst + silent_2

    # Request a 3-second segment
    target_ms = 3000
    result = find_loudest_segment(audio, target_duration_ms=target_ms)

    # The result should be exactly the loud burst
    assert len(result) == target_ms
    assert result.rms > loud_burst.rms * 0.9  # Allow tiny float margin
    assert result.rms > 1000  # Silent audio has RMS near 0, loud is much higher


def test_find_loudest_segment_exact_match():
    """If audio length equals target, return the whole audio."""
    audio = AudioSegment.silent(duration=5000)
    result = find_loudest_segment(audio, target_duration_ms=5000)
    assert len(result) == 5000
```
---
## tests/test_composer.py
```python
import pytest
import tempfile
from pathlib import Path
from pydub import AudioSegment
from pydub.generators import Sine
from audio_toolkit.composer import generate_smart_preview


@pytest.fixture
def temp_audio_files():
    """Generate temporary MP3 files for testing."""
    files = []
    with tempfile.TemporaryDirectory() as tmp_dir:
        for i in range(3):
            # Create a 5-second audio file with a distinct tone
            audio = Sine(440 + (i * 100)).to_audio_segment(duration=5000, volume=-6.0)
            file_path = Path(tmp_dir) / f"track_{i}.mp3"
            audio.export(str(file_path), format="mp3")
            files.append(str(file_path))
        yield files


@pytest.mark.asyncio
async def test_generate_smart_preview_single_track(temp_audio_files):
    """Test preview generation with a single track."""
    output_path = "test_output_single.mp3"

    try:
        # Request 2 seconds from a 5-second track
        result_path = await generate_smart_preview(
            input_files=[temp_audio_files[0]],
            output_path=output_path,
            target_total_duration_ms=2000,
            max_tracks=1,
            crossfade_ms=0,  # No crossfade for single track
            fade_in_out_ms=0,
        )

        assert Path(result_path).exists()
        assert Path(result_path).is_absolute()

        # Verify duration (allow 100ms margin for MP3 encoding overhead)
        final_audio = AudioSegment.from_file(result_path)
        assert 1900 <= len(final_audio) <= 2100

    finally:
        if Path(output_path).exists():
            Path(output_path).unlink()


@pytest.mark.asyncio
async def test_generate_smart_preview_multiple_tracks_with_crossfade(temp_audio_files):
    """Test preview generation with multiple tracks and crossfading."""
    output_path = "test_output_multi.mp3"

    try:
        # Request 6 seconds total from 3 tracks (2 seconds each)
        result_path = await generate_smart_preview(
            input_files=temp_audio_files,
            output_path=output_path,
            target_total_duration_ms=6000,
            max_tracks=3,
            crossfade_ms=500,
            fade_in_out_ms=0,
        )

        assert Path(result_path).exists()

        final_audio = AudioSegment.from_file(result_path)

        # With 3 tracks of 2000ms and 500ms crossfade between them:
        # Track 1: 2000ms
        # Track 2: adds 1500ms (2000 - 500 overlap)
        # Track 3: adds 1500ms (2000 - 500 overlap)
        # Total expected: 5000ms (allow margin for encoding)
        assert 4800 <= len(final_audio) <= 5200

    finally:
        if Path(output_path).exists():
            Path(output_path).unlink()


@pytest.mark.asyncio
async def test_generate_smart_preview_empty_input():
    """Should raise ValueError if no input files are provided."""
    with pytest.raises(ValueError, match="At least one input file is required"):
        await generate_smart_preview(input_files=[], output_path="fail.mp3")
```
---
