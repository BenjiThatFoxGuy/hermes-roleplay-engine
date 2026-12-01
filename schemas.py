"""
Tool schemas for the roleplay-engine plugin.

Each schema follows the Hermes tool registration format:
  {name, description, input_schema: {type: "object", properties: {...}, required: [...]}}
"""

TOOL_SCHEMAS = [
    {
        "name": "roleplay_load",
        "description": (
            "Load a character card for roleplay. Builds the character prompt from "
            "a JSON/YAML card file, injects body consistency locks, writing norms, "
            "and World Book index. Switches model parameters to roleplay defaults."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "character": {
                    "type": "string",
                    "description": (
                        "Character name or path to a card file. Searches the "
                        "characters directory by name, filename, or fuzzy match."
                    ),
                },
            },
            "required": ["character"],
        },
    },
    {
        "name": "roleplay_unload",
        "description": (
            "Unload the active character and restore the original SOUL.md and "
            "model parameters. Use when ending a roleplay session."
        ),
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "name": "roleplay_status",
        "description": (
            "Show the current roleplay engine status: which character is active, "
            "available character cards, and whether a prompt is loaded."
        ),
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "name": "roleplay_save",
        "description": (
            "Save the current roleplay scene to a slot (up to 3 per character). "
            "Stores the scene description, dialogue summary, and status bar state "
            "so the session can be resumed later."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "character_name": {
                    "type": "string",
                    "description": "Name of the character whose scene to save.",
                },
                "scene_description": {
                    "type": "string",
                    "description": (
                        "Brief description of the current scene or scenario "
                        "(e.g. 'Evening at the café, first date')."
                    ),
                },
                "dialogue_summary": {
                    "type": "string",
                    "description": (
                        "Summary of the recent dialogue and events to preserve "
                        "continuity when resuming."
                    ),
                },
            },
            "required": ["character_name", "scene_description", "dialogue_summary"],
        },
    },
    {
        "name": "roleplay_resume",
        "description": (
            "Resume a previously saved roleplay session. Loads the character "
            "(if not already active) and restores the scene context, status bar, "
            "and dialogue summary from the specified save slot."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "character_name": {
                    "type": "string",
                    "description": "Name of the character whose save to resume.",
                },
                "slot": {
                    "type": "integer",
                    "description": "Save slot number (1-3).",
                    "minimum": 1,
                    "maximum": 3,
                },
            },
            "required": ["character_name", "slot"],
        },
    },
    {
        "name": "roleplay_list_saves",
        "description": (
            "List saved roleplay sessions. If a character name is given, shows "
            "only that character's saves; otherwise lists all saves across all characters."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "character_name": {
                    "type": "string",
                    "description": (
                        "Optional character name to filter saves. "
                        "Omit to list all saves."
                    ),
                },
            },
            "required": [],
        },
    },
    {
        "name": "roleplay_delete_save",
        "description": (
            "Delete a saved roleplay session from a specific slot. "
            "This action is permanent and cannot be undone."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "character_name": {
                    "type": "string",
                    "description": "Name of the character whose save to delete.",
                },
                "slot": {
                    "type": "integer",
                    "description": "Save slot number to delete (1-3).",
                    "minimum": 1,
                    "maximum": 3,
                },
            },
            "required": ["character_name", "slot"],
        },
    },
    {
        "name": "roleplay_import_png",
        "description": (
            "Import a character card from a SillyTavern PNG file. Extracts the "
            "embedded character data (V2/V3 format) and optionally saves it to "
            "the characters directory for use with roleplay_load."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "Path to the PNG file containing embedded character card data.",
                },
                "save": {
                    "type": "boolean",
                    "description": (
                        "Whether to save the extracted card to the characters "
                        "directory. Defaults to true."
                    ),
                    "default": True,
                },
            },
            "required": ["file_path"],
        },
    },
]
