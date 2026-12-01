#!/usr/bin/env python3
"""
World Book Auto-Mount Engine
Usage: worldbook_engine.py load <world_book_name>  →  Parse WB entries → Write to memory
      worldbook_engine.py list                     →  View mounted WBs
      worldbook_engine.py unload <world_book_name> →  Unload
"""

import json, os, sys
from pathlib import Path

HERMES_HOME = Path(os.environ.get("HERMES_HOME", os.path.expanduser("~/.hermes")))
REFS_DIR = HERMES_HOME / "skills/sillytavern-roleplay/references"
STATE_FILE = HERMES_HOME / "characters/_active_worldbooks.json"
MEMORY_PREFIX = "[WB]"

# ─── Load World Book ───
def load_worldbook(name: str) -> dict:
    """Parse WB JSON, return list of entries"""
    # Fuzzy match filename
    wb_path = None
    for f in REFS_DIR.glob("*.json"):
        if name.lower() in f.stem.lower():
            wb_path = f
            break
    if not wb_path:
        return {"success": False, "error": f"World book not found: {name}"}

    with open(wb_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    entries = data.get("entries", {})
    if not entries:
        return {"success": False, "error": "No entries in world book"}

    # Compatible with entries as list or dict
    if isinstance(entries, list):
        entry_iter = enumerate(entries)
    else:
        entry_iter = entries.items()

    # Extract entries
    items = []
    for uid, entry in entry_iter:
        if not isinstance(entry, dict):
            continue
        keys = entry.get("key", entry.get("keys", []))
        if isinstance(keys, str):
            keys = [keys]
        comment = entry.get("comment", "")
        content = entry.get("content", "")

        if not content:
            continue

        # Build memory entry: keywords help with semantic matching
        kw_str = ", ".join(keys[:10]) if keys else ""
        header = f"[WB:{name} | {comment}]" if comment else f"[WB:{name}]"
        if kw_str:
            header += f" Trigger words: {kw_str}"

        # Truncate overly long content
        if len(content) > 800:
            content = content[:800] + "..."

        items.append({
            "uid": str(uid),
            "keys": keys[:10],
            "comment": comment,
            "content": f"{header}\n{content}",
            "wb_name": name,
        })

    return {"success": True, "name": name, "count": len(items), "items": items, "path": str(wb_path)}


# ─── Output memory write commands ───
def print_memory_commands(items: list, wb_name: str):
    """Print memory write commands for Hermes to execute"""
    print(f"\n⚠️  Please execute the following memory writes (copy to Hermes or use a skill):\n")
    for i, item in enumerate(items):
        # Limit length
        content = item['content'][:500]
        keys_tag = f" [{', '.join(item['keys'][:5])}]" if item['keys'] else ""
        print(f"#{i+1} {item['comment']}{keys_tag}")
        print(f"   {content[:150]}...")
    print(f"\nTotal {len(items)} entries, recommend writing to memory in 3 batches")


# ─── Save/Read mount state ───
def get_active_wbs() -> list:
    if STATE_FILE.exists():
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    return []


def save_active_wbs(wbs: list):
    with open(STATE_FILE, "w") as f:
        json.dump(wbs, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: worldbook_engine.py <load|list|unload> [name]")
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == "load":
        if len(sys.argv) < 3:
            print("Usage: worldbook_engine.py load <world_book_name>")
            sys.exit(1)
        name = sys.argv[2]
        result = load_worldbook(name)
        if not result["success"]:
            print(f"❌ {result['error']}")
            sys.exit(1)

        items = result["items"]
        print(f"📖 World Book: {result['name']} ({result['count']} entries) — {result['path']}")
        print_memory_commands(items, result["name"])

        # Record mount (deduplicate)
        active = get_active_wbs()
        active = [wb for wb in active if result["name"].lower() not in wb["name"].lower()]
        active.append({"name": result["name"], "count": result["count"], "path": result["path"]})
        save_active_wbs(active)

    elif cmd == "list":
        active = get_active_wbs()
        # Also list available world books
        print("📖 Mounted:")
        for wb in active:
            print(f"  ✅ {wb['name']} ({wb['count']} entries)")

        print("\n📚 Available World Books:")
        for f in sorted(REFS_DIR.glob("*.json")):
            try:
                with open(f, "r") as fp:
                    d = json.load(fp)
                entries = len(d.get("entries", {}))
                name = d.get("name", f.stem)
                print(f"  📖 {name} ({entries} entries)")
            except:
                print(f"  ❓ {f.stem}")

    elif cmd == "unload":
        if len(sys.argv) < 3:
            print("Usage: worldbook_engine.py unload <world_book_name>")
            sys.exit(1)
        name = sys.argv[2]
        active = get_active_wbs()
        new_active = [wb for wb in active if name.lower() not in wb["name"].lower()]
        save_active_wbs(new_active)
        print(f"✅ Unloaded {name} (you need to manually clean up corresponding entries in memory)")

    else:
        print(f"Unknown command: {cmd}")
