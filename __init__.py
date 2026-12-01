"""
Hermes plugin: roleplay-engine

Immersive character roleplay with body consistency locking, literary writing
norms, World Book auto-indexing, and a save/resume system.
"""

import json


def register(ctx):
    """Register tools, hooks, and slash commands with the Hermes plugin context."""

    # -- Lazy imports inside register() to keep module-level thin --
    from .schemas import TOOL_SCHEMAS
    from .src.character_engine import (
        load_character,
        unload_character,
        status,
        get_active_prompt,
        save_scene,
        load_scene,
        list_saves,
        delete_save,
    )
    from .tools.png_parser import extract_character_data

    # ------------------------------------------------------------------ #
    #  Tool handlers — each returns a string, never raises                #
    # ------------------------------------------------------------------ #

    def _handle_load(args: dict, **kwargs) -> str:
        try:
            result = load_character(args["character"])
            if result.get("success"):
                return f"✅ Loaded character: {result.get('name', '?')} ({result.get('path', '')})"
            return f"❌ {result.get('error', 'Unknown error')}"
        except Exception as exc:
            return f"❌ Failed to load character: {exc}"

    def _handle_unload(args: dict, **kwargs) -> str:
        try:
            result = unload_character()
            if result.get("success"):
                return "✅ Character unloaded."
            return f"❌ {result.get('error', 'Unknown error')}"
        except Exception as exc:
            return f"❌ Failed to unload: {exc}"

    def _handle_status(args: dict, **kwargs) -> str:
        try:
            info = status()
            active = info.get("active")
            available = info.get("available", [])
            lines = []
            if active:
                lines.append(f"🎭 Active: {active.get('name', '?')} ({active.get('path', '')})")
            else:
                lines.append("🎭 No character loaded.")
            if available:
                names = ", ".join(c.get("name", c.get("file", "?")) for c in available)
                lines.append(f"📂 Available ({len(available)}): {names}")
            else:
                lines.append("📂 No character cards found.")
            return "\n".join(lines)
        except Exception as exc:
            return f"❌ Status check failed: {exc}"

    def _handle_save(args: dict, **kwargs) -> str:
        try:
            char_name = args["character_name"]
            scene = args["scene_description"]
            summary = args["dialogue_summary"]
            # save_scene accepts: char_name, summary, key_flags, context, slot, status_bar
            # Map scene_description → context, dialogue_summary → summary
            result = save_scene(char_name, summary, context=scene)
            if result.get("success"):
                slot = result.get("slot", "?")
                return f"💾 Saved to slot {slot}/3 for {char_name}."
            return f"❌ {result.get('error', 'Save failed')}"
        except Exception as exc:
            return f"❌ Failed to save: {exc}"

    def _handle_resume(args: dict, **kwargs) -> str:
        try:
            char_name = args["character_name"]
            slot = args["slot"]
            data = load_scene(char_name, slot)
            if not data.get("success"):
                return f"❌ {data.get('error', 'Resume failed')}"
            # Ensure the character is loaded
            load_character(char_name)
            lines = [
                f"📂 Resumed: {data.get('character', char_name)} (slot {slot})",
                f"⏰ Saved: {data.get('timestamp', 'unknown')}",
                f"📝 Summary: {data.get('summary', 'none')}",
            ]
            if data.get("context"):
                lines.append(f"## Recent context:\n{data['context']}")
            if data.get("status_bar") and isinstance(data["status_bar"], dict):
                sb = data["status_bar"]
                emoji_map = {
                    "Scene": "📍", "Outfit": "👗", "Pose": "🧍",
                    "Mind": "💭", "Arousal": "🔥", "Body": "🌸",
                }
                sb_lines = [f"{emoji_map.get(k, '•')} {k}: {v}" for k, v in sb.items()]
                lines.append("## Status Bar:\n```\n" + "\n".join(sb_lines) + "\n```")
            return "\n".join(lines)
        except Exception as exc:
            return f"❌ Failed to resume: {exc}"

    def _handle_list_saves(args: dict, **kwargs) -> str:
        try:
            char_name = args.get("character_name") or None
            saves = list_saves(char_name) if char_name else list_saves()
            if not saves:
                target = f" for {char_name}" if char_name else ""
                return f"📭 No saves found{target}."
            lines = [f"💾 Saves ({len(saves)}):"]
            for s in saves:
                lines.append(
                    f"  • {s.get('character', '?')} slot {s.get('slot', '?')} "
                    f"— {s.get('summary', '(no summary)')[:60]} "
                    f"({s.get('timestamp', '?')})"
                )
            return "\n".join(lines)
        except Exception as exc:
            return f"❌ Failed to list saves: {exc}"

    def _handle_delete_save(args: dict, **kwargs) -> str:
        try:
            result = delete_save(args["character_name"], args["slot"])
            if result.get("success"):
                return f"🗑️ Deleted {args['character_name']} save slot {args['slot']}."
            return f"❌ {result.get('error', 'Delete failed')}"
        except Exception as exc:
            return f"❌ Failed to delete save: {exc}"

    def _handle_import_png(args: dict, **kwargs) -> str:
        try:
            filepath = args["file_path"]
            do_save = args.get("save", True)
            char_data = extract_character_data(filepath)
            data = char_data.get("data", char_data)
            name = data.get("name", "Unnamed")

            if do_save:
                import os
                from pathlib import Path

                hermes_home = Path(
                    os.environ.get("HERMES_HOME", os.path.expanduser("~/.hermes"))
                )
                chars_dir = hermes_home / "characters"
                chars_dir.mkdir(parents=True, exist_ok=True)
                safe_name = "".join(
                    c for c in name if c.isalnum() or c in "._- ()（）"
                )
                save_path = chars_dir / f"{safe_name}.json"
                if "spec" not in char_data:
                    char_data = {
                        "spec": "chara_card_v3",
                        "spec_version": "3.0",
                        "data": char_data,
                    }
                with open(save_path, "w", encoding="utf-8") as f:
                    json.dump(char_data, f, ensure_ascii=False, indent=2)
                return (
                    f"✅ Imported and saved: {name}\n"
                    f"   Path: {save_path}\n"
                    f"   Use roleplay_load to activate."
                )
            else:
                preview = json.dumps(data, ensure_ascii=False, indent=2)
                if len(preview) > 2000:
                    preview = preview[:2000] + "\n... (truncated)"
                return f"✅ Extracted: {name}\n{preview}"
        except Exception as exc:
            return f"❌ PNG import failed: {exc}"

    # ------------------------------------------------------------------ #
    #  Map tool names → handlers                                          #
    # ------------------------------------------------------------------ #

    _HANDLERS = {
        "roleplay_load": _handle_load,
        "roleplay_unload": _handle_unload,
        "roleplay_status": _handle_status,
        "roleplay_save": _handle_save,
        "roleplay_resume": _handle_resume,
        "roleplay_list_saves": _handle_list_saves,
        "roleplay_delete_save": _handle_delete_save,
        "roleplay_import_png": _handle_import_png,
    }

    # ------------------------------------------------------------------ #
    #  Register tools                                                     #
    # ------------------------------------------------------------------ #

    for schema in TOOL_SCHEMAS:
        handler = _HANDLERS.get(schema["name"])
        if handler:
            ctx.register_tool(
                name=schema["name"],
                toolset="roleplay",
                schema=schema,
                handler=handler,
            )

    # ------------------------------------------------------------------ #
    #  pre_llm_call hook — inject active character prompt                  #
    # ------------------------------------------------------------------ #

    def _pre_llm_call_hook(messages: list, **kwargs) -> dict | None:
        """If a character is loaded, inject its prompt into the system context."""
        try:
            prompt = get_active_prompt()
            if prompt:
                return {"system_append": prompt}
        except Exception:
            pass
        return None

    ctx.register_hook("pre_llm_call", _pre_llm_call_hook)

    # ------------------------------------------------------------------ #
    #  /rp slash command                                                   #
    # ------------------------------------------------------------------ #

    def _rp_command(raw_input: str, **kwargs) -> str:
        """
        /rp <subcommand> [args]

        Subcommands:
          load <name>                    Load a character card
          unload                         Unload active character
          status                         Show engine status
          save <name> <scene>            Save current scene (prompts for summary)
          resume <name> <slot>           Resume from a save slot
          list [name]                    List saves (optionally for one character)
          delete <name> <slot>           Delete a save slot
          import <path> [--no-save]      Import a PNG character card
        """
        parts = raw_input.strip().split(None, 1)
        if not parts:
            return (
                "Usage: /rp <load|unload|status|save|resume|list|delete|import> [args]\n"
                "Try /rp status to see available characters."
            )

        sub = parts[0].lower()
        rest = parts[1] if len(parts) > 1 else ""

        if sub == "load":
            if not rest:
                return "Usage: /rp load <character_name_or_path>"
            return _handle_load({"character": rest})

        elif sub == "unload":
            return _handle_unload({})

        elif sub == "status":
            return _handle_status({})

        elif sub == "save":
            # /rp save <char_name> <scene_description>
            save_parts = rest.split(None, 1)
            if len(save_parts) < 2:
                return "Usage: /rp save <character_name> <scene_description>"
            return _handle_save({
                "character_name": save_parts[0],
                "scene_description": save_parts[1],
                "dialogue_summary": save_parts[1],  # use scene as summary fallback
            })

        elif sub == "resume":
            resume_parts = rest.split()
            if len(resume_parts) < 2:
                return "Usage: /rp resume <character_name> <slot>"
            try:
                slot = int(resume_parts[1])
            except ValueError:
                return "Slot must be a number (1-3)."
            return _handle_resume({"character_name": resume_parts[0], "slot": slot})

        elif sub == "list":
            char_name = rest.strip() or None
            args = {}
            if char_name:
                args["character_name"] = char_name
            return _handle_list_saves(args)

        elif sub == "delete":
            del_parts = rest.split()
            if len(del_parts) < 2:
                return "Usage: /rp delete <character_name> <slot>"
            try:
                slot = int(del_parts[1])
            except ValueError:
                return "Slot must be a number (1-3)."
            return _handle_delete_save({"character_name": del_parts[0], "slot": slot})

        elif sub == "import":
            import_parts = rest.split()
            if not import_parts:
                return "Usage: /rp import <path.png> [--no-save]"
            return _handle_import_png({
                "file_path": import_parts[0],
                "save": "--no-save" not in import_parts,
            })

        else:
            return f"Unknown subcommand: {sub}. Try: load, unload, status, save, resume, list, delete, import"

    ctx.register_command(
        name="rp",
        description="Roleplay engine — load characters, save/resume sessions, import cards.",
        handler=_rp_command,
    )
