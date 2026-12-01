# Hermes Roleplay Engine v4.0

> A Hermes Agent plugin for immersive character roleplay - body consistency locking, emotional expression, psychological modeling, character distillation, and save/resume.

An engine that makes AI truly "become" a character, rather than simply mimicking tone of voice. Forked from [Lzh-xbccz/hermes-roleplay-engine](https://github.com/Lzh-xbccz/hermes-roleplay-engine) and localized to English.

## ✨ Core Features

- **5-Dimension Psychological Modeling** - Attachment style / defense mechanisms / core schemas / need hierarchy / moral reasoning, giving character responses traceable behavioral logic
- **Body Consistency Locking** - Automatically infers character gender, generates an inviolable body profile, prevents description inconsistencies
- **Emotion Description Standards** - Micro-expression system, three-layer psychological monologue structure, emotional inertia, relationship progression
- **Dialogue Vividness** - Speech quirks throughout, emotions changing speech patterns, subtext, body language accompanying dialogue
- **Literary-Oriented Description** - Metaphor and synesthesia replace checklists; description serves emotion
- **Character Distiller** - Input a character name, automatically research + psychological modeling, generate a usable character card
- **World Book Auto-Indexing** - Keyword-triggered description standard injection
- **Save System** - 3 slots per character with scene context and status bar
- **Anti-Puppeting** - Quadruple constraints, strictly forbids controlling user behavior

## 📦 Installation

### As a Hermes Plugin (recommended)

```bash
hermes plugins install https://github.com/BenjiThatFoxGuy/hermes-roleplay-engine --force --yes-deps --enable
```

After install, restart the Hermes gateway for the plugin to load.

### Optional: Configure Search (for character distillation)

```bash
cd ~/.hermes/plugins/roleplay-engine
cp tools/tavily_keys.example.py tools/tavily_keys.py
# Edit tavily_keys.py and fill in your Tavily API key
# Get a key: https://tavily.com/ (free: 1000 requests/month)
# Works without configuration too - the distiller falls back to DuckDuckGo
```

### Dependencies

- Python 3.10+
- PyYAML (optional; uses built-in simple parser if absent)
- Tavily API key (optional; preferred search engine for distillation)
- Node.js + Playwright (optional; anti-bot fallback)

## 🚀 Usage

### Plugin Tools (in chat)

The plugin registers 8 tools in a `roleplay` toolset. The agent can call them directly, or you can use the `/rp` slash command:

```
/rp load <character_name>        Load a character card
/rp unload                       Unload active character
/rp status                       Show engine status and available characters
/rp save <name> <scene>          Save current scene
/rp resume <name> <slot>         Resume from a save slot (1-3)
/rp list [name]                  List saves (optionally for one character)
/rp delete <name> <slot>         Delete a save slot
/rp import <path.png>            Import a PNG character card
```

### How It Works

1. **Load**: reads a character card from `$HERMES_HOME/characters/`, generates a full system prompt with body consistency, emotional norms, writing rules, and World Book index
2. **Inject**: a `pre_llm_call` hook reads the generated prompt and injects it into every LLM turn while a character is active
3. **Unload**: deletes the generated prompt; the hook goes quiet

The engine writes to `$HERMES_HOME/characters/_active_prompt.md` - it **never** modifies SOUL.md or config.yaml. It recommends model parameters (temperature=0.85, top_p=0.95, frequency_penalty=0.3) but does not force them.

### Standalone CLI

The engine can also run standalone without the plugin:

```bash
python3 src/character_engine.py load <character_name>
python3 src/character_engine.py unload
python3 src/character_engine.py status
```

Character card files (.yaml or .json) placed in `$HERMES_HOME/characters/` are automatically discovered.

## 🧬 Character Distiller

Input any character name, automatically search public information and generate research materials for character card creation:

```bash
# Research a character (three parallel paths: profile / dialogue / community analysis)
python3 tools/distill.py "Itachi Uchiha" "Naruto" --type anime

# Supported types: game / anime / novel / film / auto
# Works without Tavily configured (falls back to DuckDuckGo)
```

The distiller gathers materials into `$HERMES_HOME/characters/_research/<name>/` (wiki.md, quotes.md, analysis.md). The agent then reads these to generate a character card with psychological modeling.

### Distillation Pipeline

```
User inputs character name
  → Tavily search (key rotation, fallback to DuckDuckGo)
  → Three parallel research paths
      ├── Agent A: Basic profile (wiki/fandom/character databases)
      ├── Agent B: Dialogue & behavior (quotes/scenes/dialogue style)
      └── Agent C: Community analysis (articles/controversy/discussions)
  → Materials saved to _research/<name>/
  → Agent reads materials → generates character card
```

### Fault Tolerance & Degradation

| Level | Strategy | Configuration Required |
|-------|----------|----------------------|
| Level 1 | Tavily Search/Extract (highest quality) | Requires API key |
| Level 2 | DuckDuckGo HTML search (zero config) | No configuration needed |
| Level 3 | urllib simple fetch | No configuration needed |
| Level 4 | Playwright + Stealth (anti-bot) | Requires Node.js |
| Level 5 | Prompt user to manually supply materials | - |

## 🏗️ Architecture

```
Character Card (JSON/YAML) → character_engine.py → _active_prompt.md
                         ├── Multi-layer task framework (creative literary mode)
                         ├── Core rules (anti-puppeting + anti-wall-breaking + status bar)
                         ├── Body consistency locking (prevent description inconsistencies)
                         ├── Style anchoring (first_mes locks tone)
                         ├── Character settings (all fields)
                         ├── Emotion description standards (micro-expressions + psychology + relationship progression)
                         ├── Dialogue vividness standards (speech quirks + subtext + body language)
                         ├── Daily scene description (life details + natural escalation)
                         ├── Narrative pacing control (scene ratio + white space)
                         ├── Intimate scene description (literary-oriented)
                         └── World Book auto-indexing (keyword-triggered)
                                            ↓
                              pre_llm_call hook injects into session
```

## 📁 Directory Structure

```
hermes-roleplay-engine/
├── plugin.yaml              # Hermes plugin manifest
├── __init__.py              # Plugin entry point - tools, hooks, /rp command
├── schemas.py               # Tool JSON schemas
├── src/
│   ├── character_engine.py  # Core engine (load/unload/save/World Book indexing)
│   └── worldbook_engine.py  # World Book management tool
├── tools/
│   ├── distill.py           # Character distiller (research module)
│   ├── tavily_client.py     # Tavily API round-robin client
│   ├── tavily_keys.example.py # API key configuration template
│   ├── smart_crawl.py       # Unified crawler entry point (Tavily → Playwright)
│   └── png_parser.py        # PNG character card import (Chub/JanitorAI)
├── docs/
│   └── card-format.md       # Character card format specification
├── .gitignore
├── LICENSE
└── README.md
```

## 📝 Character Card Format

YAML recommended (saves tokens); JSON also supported:

```yaml
name: Character Name
age: "Age, Gender"
description: |
  Appearance description (200-400 words, specific enough to draw)
personality: |
  Personality description (surface → depth → contradictions → attitude toward user)
behavior: |
  Behavioral patterns (specific observable habits)
speech: |
  Tone/speech quirks (quantified speech characteristics)
likes: Likes
dislikes: Dislikes
backstory: |
  Background story (growth arc + key turning points)
scenario: |
  Current scene setting (use {{user}} and {{char}} placeholders)
first_mes: |
  First message (most important! Determines writing style)
mes_example: |
  Dialogue examples
system_prompt: |
  Psychological modeling rules (5-dimension model behavior prediction)
```

### Field Priority

1. `first_mes` - Determines writing style, description density, narrative pacing (**most important**)
2. `personality` - Determines character behavioral logic
3. `scenario` - Determines interaction starting point and relationship tension
4. `system_prompt` - Psychological modeling rules
5. `description` - Appearance reference

## 🧠 5-Dimension Psychological Modeling

Every distilled character undergoes psychological theory analysis:

| Dimension | Theoretical Source | Determines |
|-----------|--------------------|------------|
| Attachment Style | Bowlby/Ainsworth | Push away or draw closer when facing intimacy |
| Defense Mechanisms | Anna Freud | How they protect themselves when hurt |
| Core Schemas | Beck/Young | What filter they use to interpret the world |
| Need Hierarchy | Maslow | What topics can truly move the character |
| Moral Reasoning | Kohlberg | Underlying logic for right/wrong judgments |

Psychological modeling conclusions are written to the `system_prompt` field, guiding AI behavior prediction during dialogue.

## 🎭 Character Card Sources

| Source | How to Obtain |
|--------|--------------|
| characterhub.org (Chub) | Download PNG → `/rp import <card.png>` |
| SillyTavern community | Use JSON/YAML directly |
| Distillation-generated | `distill.py` research → Agent generates |
| Handcrafted | Write YAML following the format specification |

## 📄 License

MIT License

## 👤 Authors

- [@Lzh-xbccz](https://github.com/Lzh-xbccz) (original)
- [@BenjiThatFoxGuy](https://github.com/BenjiThatFoxGuy) (English fork, Hermes plugin)

---

> The essence of roleplay is not mimicking speech patterns, but making AI understand "who" the character is - starting from psychological theory, giving every response traceable behavioral logic.
