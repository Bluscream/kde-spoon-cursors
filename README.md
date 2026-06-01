# KDE Spoon Cursor Theme Toolchain & Pack

A complete, professional KDE/X11 cursor theme featuring a customized, hand-edited **Spoon** pointer, combined with a lightweight, zero-dependency Python toolchain to easily edit and compile your own custom multi-resolution cursor themes.

> [!IMPORTANT]
> **Attribution & Credits**: This project is based on and derived from the excellent **[Breeze-Dark cursor theme](https://github.com/dev-breeze-com/Breeze-Dark/tree/master)**. All default templates, sizes, hotspots, and X11 alias symlinks are aligned directly with the original Breeze-Dark specifications to ensure absolute, seamless integration with standard modern desktop configurations.

This theme features full multi-resolution support (`24px`, `32px`, `48px`, `64px`), dynamic mathematical hotspot scaling, and complete replication of over 100+ standard default X11 cursor alias symlinks for flawless compatibility across all games, browsers, and desktop tools.

---

## 🛠️ Toolchain Features
* **Single-Source Editing**: Modify only one high-resolution master PNG template for each cursor shape. The toolchain automatically resizes and packages them.
* **Pixel-Perfect Hotspots**: Automatically scales coordinate hotspots dynamically to align cursor click points correctly at every display size.
* **Symlink Replicator**: Inherits and establishes all legacy aliases from the default Breeze theme to guarantee 100% application compatibility.
* **Zero Host Dependencies**: Built using standard Python 3 libraries (`struct`, `json`, `subprocess`) and the host-native `convert`/`magick` (ImageMagick) utility. No pip packages required.

---

## 📂 Repository Structure
* **`src/`**: Contains the highest-resolution (`96x96`) master PNG templates for all 47 unique cursor shapes (including your custom `left_ptr.png`), alongside `hotspots.json`.
* **`build_pack.py`**: The primary compilation script. Automatically reads the master PNG templates and compiles them into a complete X11 cursor theme directory.
* **`extract_cursors.py`**: A helper utility to extract high-resolution master templates and exact hotspot coordinates from any existing binary XCursor theme.
* **`generate_cursor.py`**: A lightweight utility to compile a single PNG into a multi-resolution cursor.

---

## 🚀 How to Install
Download the release `.tar.gz` package, and extract it directly into your local icons directory:
```bash
tar -xf SpoonCursor.tar.gz -C ~/.local/share/icons/
```
Then, open **System Settings** ➔ **Appearance** ➔ **Cursors**, select **SpoonCursor**, and click **Apply**!

---

## 🎨 Customizing & Rebuilding
If you want to customize these cursors or build your own pack:
1. Open and edit any of the `.png` templates inside the `src/` directory.
2. Run the builder script to re-compile your entire theme in a fraction of a second:
   ```bash
   ./build_pack.py
   ```
3. Close and reopen your System Settings window, and apply the updated theme!

---

*Created with love by Bluscream.*
