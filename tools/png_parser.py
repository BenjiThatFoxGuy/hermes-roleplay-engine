#!/usr/bin/env python3
"""
Parse SillyTavern Character Card PNG - Extract embedded character JSON data
Supports V2 (chara) and V3 (ccv3) formats

Usage:
  python3 png_parser.py <image.png>           → Print JSON
  python3 png_parser.py <image.png> --save    → Save to ~/.hermes/characters/

Sources: Chub (characterhub.org), JanitorAI, Discord communities
"""

import base64
import json
import os
import struct
import sys
from pathlib import Path

HERMES_HOME = Path(os.environ.get("HERMES_HOME", os.path.expanduser("~/.hermes")))
CHARACTERS_DIR = HERMES_HOME / "characters"


def parse_png_chunks(filepath: str) -> list[tuple[str, bytes]]:
    """Parse PNG chunk data"""
    chunks = []
    with open(filepath, "rb") as f:
        signature = f.read(8)
        if signature != b"\x89PNG\r\n\x1a\n":
            raise ValueError("Not a valid PNG file")

        while True:
            length_bytes = f.read(4)
            if len(length_bytes) < 4:
                break
            length = struct.unpack(">I", length_bytes)[0]
            chunk_type = f.read(4).decode("ascii", errors="replace")
            chunk_data = f.read(length)
            crc = f.read(4)
            chunks.append((chunk_type, chunk_data))

    return chunks


def decode_tEXt(data: bytes) -> tuple[str, str]:
    """Decode tEXt chunk → (keyword, text)"""
    null_idx = data.find(b"\x00")
    if null_idx == -1:
        return ("", "")
    keyword = data[:null_idx].decode("latin-1")
    text = data[null_idx + 1:].decode("latin-1")
    return (keyword, text)


def decode_iTXt(data: bytes) -> tuple[str, str]:
    """Decode iTXt chunk → (keyword, text)"""
    null_idx = data.find(b"\x00")
    if null_idx == -1:
        return ("", "")
    keyword = data[:null_idx].decode("utf-8")
    rest = data[null_idx + 1:]
    if len(rest) < 2:
        return (keyword, "")
    compression_flag = rest[0]
    rest = rest[2:]
    null_idx = rest.find(b"\x00")
    if null_idx == -1:
        return (keyword, "")
    rest = rest[null_idx + 1:]
    null_idx = rest.find(b"\x00")
    if null_idx == -1:
        return (keyword, "")
    text_bytes = rest[null_idx + 1:]
    if compression_flag == 1:
        import zlib
        text_bytes = zlib.decompress(text_bytes)
    return (keyword, text_bytes.decode("utf-8"))


def extract_character_data(filepath: str) -> dict:
    """Extract character data from PNG, preferring V3 (ccv3)"""
    chunks = parse_png_chunks(filepath)

    text_chunks = []
    for chunk_type, data in chunks:
        if chunk_type == "tEXt":
            keyword, text = decode_tEXt(data)
            text_chunks.append((keyword, text))
        elif chunk_type == "iTXt":
            keyword, text = decode_iTXt(data)
            text_chunks.append((keyword, text))

    if not text_chunks:
        raise ValueError("No text metadata in PNG (no tEXt/iTXt chunks)")

    # Prefer ccv3
    for keyword, text in text_chunks:
        if keyword.lower() == "ccv3":
            json_str = base64.b64decode(text).decode("utf-8")
            return json.loads(json_str)

    # Fall back to chara (V2)
    for keyword, text in text_chunks:
        if keyword.lower() == "chara":
            json_str = base64.b64decode(text).decode("utf-8")
            return json.loads(json_str)

    raise ValueError("No character card data in PNG (chara or ccv3)")


def main():
    if len(sys.argv) < 2:
        print("Usage: png_parser.py <image.png> [--save]")
        print("  --save  Save to ~/.hermes/characters/ directory")
        sys.exit(1)

    filepath = sys.argv[1]
    do_save = "--save" in sys.argv

    try:
        char_data = extract_character_data(filepath)
    except Exception as e:
        print(f"❌ Parse failed: {e}", file=sys.stderr)
        sys.exit(1)

    data = char_data.get("data", char_data)
    name = data.get("name", "Unnamed")

    if do_save:
        CHARACTERS_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = "".join(c for c in name if c.isalnum() or c in "._- ()（）")
        save_path = CHARACTERS_DIR / f"{safe_name}.json"

        if "spec" not in char_data:
            char_data = {
                "spec": "chara_card_v3",
                "spec_version": "3.0",
                "data": char_data,
            }

        with open(save_path, "w", encoding="utf-8") as f:
            json.dump(char_data, f, ensure_ascii=False, indent=2)

        print(f"✅ Character card saved: {save_path}")
        print(f"   Character name: {name}")
        print(f"   Load: python3 character_engine.py load '{name}'")

    else:
        print(json.dumps(char_data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
