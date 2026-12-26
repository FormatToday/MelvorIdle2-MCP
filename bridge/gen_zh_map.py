#!/usr/bin/env python3
"""Regenerate bridge/zh_map.json from the game's extracted zh_CN.po.

The bridge embeds zh_map.json so the API and dashboard show the game's official
Simplified Chinese names regardless of the game's runtime language setting.
Run this after an EA game update that adds new items, then rebuild the bridge
with ``bridge/InstallBridge.ps1 -Rebuild``.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
PO_PATH = ROOT / "knowledge" / "data" / "zh_CN.po"
OUT_PATH = HERE / "zh_map.json"


def parse_po(path: pathlib.Path) -> dict[str, str]:
    """Minimal GNU gettext .po parser mapping English msgid -> translated msgstr."""
    mapping: dict[str, str] = {}
    msgid_parts = None
    msgstr_parts = None
    mode = None

    def flush():
        nonlocal msgid_parts, msgstr_parts
        if msgid_parts is not None and msgstr_parts is not None:
            k = "".join(msgid_parts)
            v = "".join(msgstr_parts)
            if k and v:
                mapping[k] = v
        msgid_parts = None
        msgstr_parts = None

    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            if not line:
                flush()
                mode = None
            continue
        if line.startswith("msgid "):
            flush()
            mode = "id"
            msgid_parts = [json.loads(line[6:])]
            msgstr_parts = None
        elif line.startswith("msgid_plural "):
            mode = "ignore"
        elif line.startswith("msgstr "):
            mode = "str"
            msgstr_parts = [json.loads(line[7:])]
        elif line.startswith("msgstr[0] "):
            mode = "str"
            msgstr_parts = [json.loads(line[10:])]
        elif line.startswith('"') and mode in ("id", "str"):
            s = json.loads(line)
            if mode == "id" and msgid_parts is not None:
                msgid_parts.append(s)
            elif mode == "str" and msgstr_parts is not None:
                msgstr_parts.append(s)

    flush()
    return mapping


def main() -> int:
    if not PO_PATH.is_file():
        print(f"zh_CN.po not found at {PO_PATH}; run knowledge/extract_offline.py first.", file=sys.stderr)
        return 1
    mapping = parse_po(PO_PATH)
    data = json.dumps(mapping, ensure_ascii=False, separators=(",", ":"))
    try:
        OUT_PATH.write_text(data, encoding="utf-8")
    except PermissionError:
        # Some environments (e.g. Windows Controlled Folder Access) block writes
        # here; fall back to a sibling file the user can copy into place.
        fallback = OUT_PATH.with_suffix(".json.tmp")
        fallback.write_text(data, encoding="utf-8")
        print(f"Permission denied writing {OUT_PATH}; wrote {fallback} instead. Copy it to {OUT_PATH}.", file=sys.stderr)
        return 2
    print(f"wrote {len(mapping)} entries -> {OUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
