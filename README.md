# Duplicate Image Finder

A modern, cross-platform PySide6 desktop application that scans local or remote/network directories for duplicate and visually similar images.

Image matching is **content-based** (using perceptual hashing) and completely **independent of image dimensions or resolutions**.

Managed using **[`uv`](https://github.com/astral-sh/uv)** for fast dependency resolution and virtual environment management.

Developed by **Cristiano Casadei**. If you find it useful, you can [support it via PayPal](#-support-the-project).

---

## 🌟 Key Features

- **Dimension & Scale Invariant Matching**: Identifies duplicate images regardless of resolution differences (e.g. a 4K original vs an 800x600 scaled version).
- **Perceptual Hashing Engine**: Combines `pHash` (perceptual hash) and `dHash` (difference hash) via Pillow and ImageHash to calculate similarity percentage scores (0% to 100%).
- **Configurable Multi-Thread / Single-Thread Scanning**: Toolbar checkbox `Multi-Thread Scan` (enabled by default) dynamically scales worker threads based on available CPU cores (with min/max bounds). When unchecked, runs predictably on a single dedicated worker thread.
- **Asynchronous Non-Blocking Scanning**: Background multi-threaded processing (`QThread`) ensures 100% GUI responsiveness during scanning.
- **Live Progress Indicator & Notifications**: Displays real-time progress bar, file counters, percentage, current file being processed, and alerts if no duplicates are found.
- **Background Image Prefetch Cache**: Asynchronously preloads the upcoming 5 image pairs in memory via a background thread pool, eliminating network/disk latency when navigating between pairs.
- **Left-Side Candidate Normalization**: Automatically swaps image pairs so that lower-resolution or smaller file size candidates (`⚠️ Suggested Deletion - Lower Quality`) are **ALWAYS placed on the Left (Image A)** with a red background, eliminating the need to move the mouse cursor.
- **One-Click Batch Auto-Deduplication**: Toolbar button `⚡ Auto-Deduplicate All` enabled upon scan completion to automatically remove the lower-quality/unfavorable version (Image A) across all detected pairs in batch mode with a real-time progress bar.
- **Side-by-Side Equal Scale Comparison**: Displays matched image pairs side-by-side scaled to identical visual bounding boxes while maintaining aspect ratio for easy detail comparison.
- **Auto-Confirm Deletion Mode**: Optional toolbar checkbox to bypass confirmation prompts for rapid batch review and seamless automatic progression to the next pair.
- **Detailed Image Metadata**: Displays dimensions (`Width x Height px`), file size (`KB`/`MB`), modification date, full file path, and exact similarity percentage.
- **Linux Desktop & Taskbar Integration**: Automatic `.desktop` launcher creation and icon installation for Ubuntu / GNOME Shell dock integration.
- **Safe Deletion & Navigation**: Delete Image A, Delete Image B (using OS Trash Bin via `send2trash`), or proceed to the next pair.

---

## 🛠️ Requirements & Prerequisites

- **Python**: 3.9 or higher
- **uv**: [Astral Python project and package manager](https://github.com/astral-sh/uv)

---

## 🚀 Installation & Setup with `uv`

1. **Clone the Repository**:
   
   ```bash
   git clone https://github.com/ccasadei/duplicate-image-finder.git
   cd duplicate-image-finder
   ```

2. **Sync Virtual Environment and Dependencies**:
   
   ```bash
   uv sync
   ```
   
   *`uv` will automatically create the virtual environment (`.venv`) and install all required packages (PySide6, Pillow, ImageHash, Send2Trash, Pytest) instantly.*

---

## 💻 Usage

Launch the application using `uv run`:

```bash
uv run app.py
```

Alternatively, run using the package entrypoint script:

```bash
uv run duplicate-image-finder
```

### Quick Start Workflow:

1. Click **📁 Browse...** or paste a directory path (local folder or remote network share).
2. Set your desired **Similarity Threshold** percentage (default: `90%`).
3. Toggle **Include Subfolders** if you want recursive scanning.
4. Toggle **Multi-Thread Scan** (checked by default for multi-core acceleration or unchecked for single-thread execution).
5. Optionally check **Auto-Confirm Deletion** to bypass confirmation dialogs.
6. Click **🔍 Start Scan**.
6. Once complete, select any matched pair from the left panel list. Lower quality candidates are automatically highlighted in red.
7. Click **🗑️ Delete Image A**, **🗑️ Delete Image B**, or **⏩ Skip / Keep Both** to advance automatically to the next pair.
8. Alternatively, click **⚡ Auto-Deduplicate All** to automatically trash all lower-quality images (Image A) across all found duplicate pairs at once with live progress.

---

## 🧪 Running Tests

To run the automated unit and integration test suite via `uv`:

```bash
uv run pytest
```

---

## 📁 Project Architecture

```
duplicate-image-finder/
├── pyproject.toml              # uv project configuration & dependency specification
├── uv.lock                     # Lockfile generated by uv
├── app.py                      # Main entry point & PySide6 application launcher
├── assets/
│   └── app_icon.png            # High-resolution application icon asset
├── core/
│   ├── __init__.py
│   ├── hasher.py               # Perceptual hashing (pHash + dHash) & similarity engine
│   ├── scanner.py              # Asynchronous QThread scanner & directory traversal
│   ├── cache_manager.py        # Background image prefetch cache manager
│   └── file_manager.py         # Image metadata extraction & safe deletion utilities
├── ui/
│   ├── __init__.py
│   ├── icon_utils.py           # System icon theme discovery & Linux desktop launcher registration
│   ├── main_window.py          # MainWindow GUI layout, signals, and control toolbar
│   ├── comparison_widget.py    # Equal-size aspect ratio viewer, metadata & candidate highlighting
│   └── styles.py               # Modern dark QSS stylesheet
├── tests/
│   ├── test_hasher.py          # Unit tests for perceptual hashing math
│   ├── test_file_manager.py    # Unit tests for metadata and deletion
│   ├── test_scanner.py         # Unit tests for directory scanner worker
│   ├── test_integration.py     # Integration tests for GUI window
│   └── test_ui_features.py     # Unit tests for auto-confirm, clearing & candidate highlighting
├── .gitignore                  # Git ignore rules
└── README.md                   # Project documentation
```

---

## ☕ Support the Project

Duplicate Image Finder is free and developed in my spare time. If you find it useful, you can buy me something via PayPal:

- [☕ A coffee — €3](https://paypal.me/ccasadei74/3EUR)
- [🍺 A beer — €5](https://paypal.me/ccasadei74/5EUR)
- [🍕 A pizza — €10](https://paypal.me/ccasadei74/10EUR)
- [💚 Any amount](https://paypal.me/ccasadei74)

The amounts are only suggestions: you can always change them before confirming. Thank you!

---

## 👤 Author & Contact

**Cristiano Casadei**  

- Developer & Maintainer

---

## 📄 License

This project is open-source and released under the MIT License.
