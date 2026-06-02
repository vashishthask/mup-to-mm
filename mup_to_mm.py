#!/usr/bin/env python3
"""
mup_to_mm.py — Convert MindMup (.mup) files to FreeMind/Freeplane (.mm) format

Usage:
    python3 mup_to_mm.py input.mup              # outputs input.mm
    python3 mup_to_mm.py input.mup output.mm    # explicit output path
    python3 mup_to_mm.py *.mup                  # batch convert multiple files

Open the resulting .mm file in Freeplane (free, open source):
    https://www.freeplane.org/
"""

import json
import sys
import os
import xml.etree.ElementTree as ET
from xml.dom import minidom


def mup_style_to_mm_attrs(attr: dict) -> dict:
    """Extract style info from a mup node's attr block."""
    mm_attrs = {}
    style = attr.get("style", {})
    bg = style.get("background") or style.get("backgroundColor")
    if bg:
        mm_attrs["BACKGROUND_COLOR"] = bg
    color = style.get("color")
    if color:
        mm_attrs["COLOR"] = color
    return mm_attrs


def build_mm_node(mup_node: dict, parent_el: ET.Element, position: str = None) -> ET.Element:
    """Recursively convert a MUP idea node into a FreeMind <node> element."""
    title = mup_node.get("title", "")
    node_id = str(mup_node.get("id", ""))
    attr = mup_node.get("attr", {})

    el = ET.SubElement(parent_el, "node")
    el.set("TEXT", title)
    if node_id:
        el.set("ID", node_id)
    if position:
        el.set("POSITION", position)

    # Style attributes
    for k, v in mup_style_to_mm_attrs(attr).items():
        el.set(k, v)

    # Notes stored in attr.note
    note_text = attr.get("note", {})
    if isinstance(note_text, dict):
        note_text = note_text.get("text", "")
    if note_text:
        richcontent = ET.SubElement(el, "richcontent")
        richcontent.set("TYPE", "NOTE")
        html_el = ET.SubElement(richcontent, "html")
        body_el = ET.SubElement(html_el, "body")
        p_el = ET.SubElement(body_el, "p")
        p_el.text = str(note_text)

    # Recurse into children — sorted by numeric key to preserve order
    ideas = mup_node.get("ideas", {})
    if ideas:
        sorted_keys = sorted(ideas.keys(), key=lambda k: float(k))
        for key in sorted_keys:
            child = ideas[key]
            if isinstance(child, dict):
                # Negative keys = left side, positive = right side in MindMup
                child_pos = "left" if float(key) < 0 else "right"
                build_mm_node(child, el, position=child_pos)

    return el


def collect_id_map(el: ET.Element, id_map: dict) -> None:
    """Walk the XML tree and map each node ID to its element."""
    node_id = el.get("ID")
    if node_id:
        id_map[node_id] = el
    for child in el:
        collect_id_map(child, id_map)


def build_arrowlink(link: dict, id_map: dict) -> None:
    """Add <arrowlink> to the source node element."""
    from_id = str(link.get("ideaIdFrom", ""))
    to_id = str(link.get("ideaIdTo", ""))
    src_el = id_map.get(from_id)
    if src_el is None:
        return

    style = link.get("attr", {}).get("style", {})
    arrow_el = ET.SubElement(src_el, "arrowlink")
    arrow_el.set("DESTINATION", to_id)
    arrow_el.set("COLOR", style.get("color", "#707070"))
    arrow_dir = style.get("arrow", "to")
    if arrow_dir == "to":
        arrow_el.set("ENDARROW", "Default")
        arrow_el.set("STARTARROW", "None")
    elif arrow_dir == "from":
        arrow_el.set("ENDARROW", "None")
        arrow_el.set("STARTARROW", "Default")
    else:
        arrow_el.set("ENDARROW", "Default")
        arrow_el.set("STARTARROW", "Default")


def x_position(node: dict) -> float:
    """Return the x coordinate of a top-level node (for left/right placement)."""
    pos = node.get("attr", {}).get("position")
    if pos and len(pos) >= 1:
        return float(pos[0])
    return 0.0


def convert(mup_path: str, mm_path: str) -> None:
    print(f"  Reading:  {mup_path}")
    with open(mup_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    ideas = data.get("ideas", {})
    sorted_keys = sorted(ideas.keys(), key=lambda k: float(k))

    map_el = ET.Element("map")
    map_el.set("version", "1.0.1")

    if len(sorted_keys) == 1:
        # Simple case: single root
        root_node = ideas[sorted_keys[0]]
        build_mm_node(root_node, map_el)

    else:
        # Multiple top-level nodes in MindMup.
        # FreeMind only supports one root, so we use key "1" (or the first key)
        # as the FreeMind root, and attach remaining nodes as direct children
        # positioned left or right based on their x coordinate.
        primary_key = "1" if "1" in ideas else sorted_keys[0]
        root_node = ideas[primary_key]
        root_el = build_mm_node(root_node, map_el)

        extra_keys = [k for k in sorted_keys if k != primary_key]
        for k in extra_keys:
            node = ideas[k]
            # Use x position to decide left vs right; default right if unknown
            x = x_position(node)
            pos = "left" if x < 0 else "right"
            build_mm_node(node, root_el, position=pos)

        n_extra = len(extra_keys)
        extra_titles = [ideas[k].get("title", k) for k in extra_keys]
        print(f"  Note: {n_extra} extra root node(s) attached to '{root_node.get('title')}': "
              f"{', '.join(repr(t) for t in extra_titles)}")

    # Add cross-links
    links = data.get("links", [])
    if links:
        id_map: dict = {}
        collect_id_map(map_el, id_map)
        for link in links:
            build_arrowlink(link, id_map)

    # Pretty-print XML
    raw_xml = ET.tostring(map_el, encoding="unicode")
    pretty_xml = minidom.parseString(raw_xml).toprettyxml(indent="  ")
    lines = [l for l in pretty_xml.splitlines() if l.strip()]
    output = "\n".join(lines)

    with open(mm_path, "w", encoding="utf-8") as f:
        f.write(output)

    print(f"  Written:  {mm_path}")


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(0)

    # Two-arg form: input.mup output.mm
    if len(args) == 2 and args[0].endswith(".mup") and not args[1].endswith(".mup"):
        convert(args[0], args[1])
        return

    # Otherwise treat all args as input .mup files
    for path in args:
        if not path.endswith(".mup"):
            print(f"  Skipping non-.mup file: {path}")
            continue
        out = os.path.splitext(path)[0] + ".mm"
        convert(path, out)


if __name__ == "__main__":
    main()
