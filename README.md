# mup-to-mm

Converts MindMup maps into `.mm` format so you can keep using your mind maps without being locked into a paid tool. It is lightweight, open source, and built for easy migration.

## Why this exists

MindMup has moved to a paid model. The free tier now caps you at 5 maps, and features like Google Drive integration and large map export require a paid plan (from $6/month). If you have existing `.mup` files you want to keep using without paying, this script converts them to the open `.mm` format used by [Freeplane](https://www.freeplane.org/) — a free, open-source mind map editor that runs on Windows, macOS, and Linux.

## What gets converted

| Feature | Converted? |
|---|---|
| Node text and hierarchy | ✅ |
| Child ordering | ✅ |
| Node background colours | ✅ |
| Node text colours | ✅ |
| Cross-link arrows between nodes | ✅ |
| Node notes/annotations | ✅ |
| Multiple root nodes | ✅ (attached as left/right branches) |

## Requirements

Python 3 — no third-party packages needed, only the standard library.

## Usage

**Single file:**
```bash
python3 mup_to_mm.py mymap.mup
# outputs mymap.mm in the same directory
```

**Explicit output path:**
```bash
python3 mup_to_mm.py mymap.mup output.mm
```

**Batch convert a whole folder:**
```bash
python3 mup_to_mm.py *.mup
```

Then open the resulting `.mm` file in [Freeplane](https://www.freeplane.org/).

## Multiple root nodes

MindMup allows multiple disconnected root nodes floating on the same canvas. FreeMind's format only supports a single root. The script handles this by using the node at key `"1"` (MindMup's primary root) as the FreeMind root, and attaching any additional roots as direct children — placed left or right based on their original canvas position. All content is preserved; only the top-level attachment point changes.

## About the file format

`.mup` files are plain JSON. You can open any `.mup` file in a text editor to inspect or recover your data even without this script.

## Alternative viewers

If you'd prefer not to install Freeplane, a few other options:

- **[draw.io / diagrams.net](https://app.diagrams.net/)** — free web-based diagramming tool; can open `.mm` files via File → Import
- **[FreeMind](https://freemind.sourceforge.io/)** — the original open-source mind mapper that defined the `.mm` format
- **Any text editor** — rename `.mup` to `.json` and open it; your map data is readable as plain text

## License

MIT
