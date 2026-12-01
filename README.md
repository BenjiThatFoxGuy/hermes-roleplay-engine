# Hermes Roleplay Engine v4.0

> An immersive roleplay engine based on Hermes Agent — body consistency locking + emotion description standards + psychological modeling + character distillation

An engine that makes AI truly "become" a character, rather than simply mimicking tone of voice.

## ✨ Core Features

- **5-Dimension Psychological Modeling** — Attachment style / defense mechanisms / core schemas / need hierarchy / moral reasoning, giving character responses traceable behavioral logic
- **Body Consistency Locking** — Automatically infers character gender, generates an inviolable body profile, prevents description inconsistencies
- **Emotion Description Standards** — Micro-expression system, three-layer psychological monologue structure, emotional inertia, relationship progression
- **Dialogue Vividness** — Speech quirks throughout, emotions changing speech patterns, subtext, body language accompanying dialogue
- **Literary-Oriented Description** — Metaphor and synesthesia replace checklists; description serves emotion
- **Character Distiller** — Input a character name, automatically research + psychological modeling, generate a usable character card
- **World Book Auto-Indexing** — Keyword-triggered description standard injection
- **Save System** — 3 slots per character, supports auto-save
- **Anti-Puppeting** — Quadruple constraints, strictly forbids controlling user behavior

## 📦 Installation

```bash
# Clone the repository
git clone https://github.com/Lzh-xbccz/hermes-roleplay-engine.git
cd hermes-roleplay-engine

# Create directories and copy the engine
mkdir -p ~/.hermes/characters
cp src/character_engine.py ~/.hermes/characters/
cp src/worldbook_engine.py ~/.hermes/characters/

# Configure search tools (required for distillation)
cp tools/tavily_keys.example.py tools/tavily_keys.py
# Edit tools/tavily_keys.py and fill in your Tavily API key
# Get a key: https://tavily.com/ (free: 1000 requests/month)
# Works without configuration too — the distiller auto-degrades to DuckDuckGo free search
```

### Dependencies

- Python 3.10+
- PyYAML (optional; uses built-in simple parser if absent)
- Tavily API key (optional; preferred search engine for distillation)
- Node.js + Playwright (optional; anti-bot fallback)

## 🚀 Basic Usage

```bash
# Load a character (auto-mounts World Book + switches model parameters)
python3 ~/.hermes/characters/character_engine.py load <character_name>

# Unload a character (restores original SOUL.md + restores parameters)
python3 ~/.hermes/characters/character_engine.py unload

# View current status
python3 ~/.hermes/characters/character_engine.py status
```

Character card files (.yaml or .json) placed in the `~/.hermes/characters/` directory will be recognized by the engine.

## 🧬 Character Distiller

Input any character name, automatically search public information → 5-dimension psychological modeling → generate character card:

```bash
# Execute in the repository directory
cd hermes-roleplay-engine

# Research a character (three parallel paths: basic profile / dialogue & behavior / community analysis)
python3 tools/distill.py "Itachi Uchiha" "Naruto" --type anime

# Supported types: game / anime / novel / film / auto
# Works without Tavily configured (auto-degrades to DuckDuckGo)
```

After research is complete, the Agent reads the materials and performs distillation, generating a YAML character card and auto-loading it.

### Distillation Pipeline

```
User inputs character name
  → Tavily search (15-key rotation, 15,000 requests/month)
  → Three parallel research paths
      ├── Agent A: Basic profile (wiki/fandom/character wikis)
      ├── Agent B: Dialogue & behavior (quotes/scenes/dialogue style)
      └── Agent C: Community analysis (analysis articles/controversy discussions)
  → Six-item distillation + 5-dimension psychological modeling
  → Generate YAML character card
  → character_engine.py load
```

### Fault Tolerance & Degradation

| Level | Strategy | Configuration Required |
|-------|----------|----------------------|
| Level 1 | Tavily Search/Extract (highest quality) | Requires API key |
| Level 2 | DuckDuckGo HTML search (zero config) | No configuration needed |
| Level 3 | urllib simple fetch | No configuration needed |
| Level 4 | Playwright + Stealth (anti-bot) | Requires Node.js |
| Level 5 | Prompt user to manually supply materials | — |

**Works with zero configuration**: Even without any API keys configured, the distiller can complete basic research via DuckDuckGo.

## 🏗️ Architecture

```
Character Card (JSON/YAML) → character_engine.py → SOUL.md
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
```

## 📁 Directory Structure

```
hermes-roleplay-engine/
├── src/
│   ├── character_engine.py      # Core engine (load/unload/save/World Book indexing)
│   └── worldbook_engine.py      # World Book management tool
├── tools/
│   ├── distill.py               # Character distiller (research module)
│   ├── tavily_client.py         # Tavily API round-robin client
│   ├── tavily_keys.example.py   # API key configuration template
│   ├── smart_crawl.py           # Unified crawler entry point (Tavily→Playwright)
│   └── png_parser.py            # PNG character card import (Chub/JanitorAI)
├── docs/
│   └── card-format.md           # Character card format specification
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

1. `first_mes` — Determines writing style, description density, narrative pacing (**most important**)
2. `personality` — Determines character behavioral logic
3. `scenario` — Determines interaction starting point and relationship tension
4. `system_prompt` — Psychological modeling rules
5. `description` — Appearance reference

## 🔧 Command Reference

```bash
# ═══ Character Management ═══
python3 ~/.hermes/characters/character_engine.py load <name>
python3 ~/.hermes/characters/character_engine.py unload
python3 ~/.hermes/characters/character_engine.py status

# ═══ Save System (up to 3 slots per character) ═══
echo "dialogue summary" | python3 ~/.hermes/characters/character_engine.py save <character_name> "scene summary"
python3 ~/.hermes/characters/character_engine.py list [character_name]
python3 ~/.hermes/characters/character_engine.py resume <character_name> <1|2|3>
python3 ~/.hermes/characters/character_engine.py delete <character_name> <1|2|3>

# ═══ World Book ═══
python3 ~/.hermes/characters/worldbook_engine.py list
python3 ~/.hermes/characters/worldbook_engine.py load <name>

# ═══ PNG Character Card Import ═══
python3 tools/png_parser.py <card.png> --save

# ═══ Character Distillation (execute in repo directory) ═══
python3 tools/distill.py "character name" "source work"
python3 tools/distill.py "character name" "source work" --type anime --lang en
```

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
| characterhub.org (Chub) | Download PNG → parse with `png_parser.py` |
| Cloud Tavern | Use JSON/YAML directly |
| Distillation-generated | `distill.py` research → Agent generates |
| Handcrafted | Write YAML following the format specification |

## ⚠️ Safety Red Lines

- **Minor Protection**: When character age < 18, all inappropriate content description is prohibited
- Age field is automatically checked when loading a character
- Violations immediately stop and unload the character

## 📄 License

MIT License

## 👤 Author

[@Lzh-xbccz](https://github.com/Lzh-xbccz)

---

> The essence of roleplay is not mimicking speech patterns, but making AI understand "who" the character is — starting from psychological theory, giving every response traceable behavioral logic.
