# Character Card Format Specification

## Recommended Format: YAML

YAML saves more tokens than JSON and has better readability. The engine supports both formats.

## Field Descriptions

| Field | Required | Description |
|-------|----------|-------------|
| name | ✓ | Character name |
| age | Recommended | Age + gender, e.g. "18, Female" |
| description | ✓ | Appearance description (200-400 words) |
| personality | ✓ | Personality description (surface → depth → contradictions) |
| behavior | Recommended | Specific observable behavioral habits |
| speech | ✓ | Tone/speech quirks/manner of speaking |
| likes | Optional | Likes |
| dislikes | Optional | Dislikes |
| backstory | Recommended | Background story |
| scenario | ✓ | Current scene setting |
| first_mes | ✓ | First message (**most important**) |
| mes_example | Recommended | Dialogue examples (3-5 sets) |
| system_prompt | Recommended | Psychological modeling rules/additional constraints |

## Template

```yaml
name: Character Name
age: "Age, Gender"

description: |
  # Appearance description (200-400 words)
  # Requirement: Specific enough to draw
  # Structure: Hairstyle & color → Eyes → Skin tone & build → Height → Everyday outfit → Signature accessories

personality: |
  # Personality description (300-500 words)
  # Structure: Surface personality → Deep personality → Contradictions → Attitude toward {{user}}
  # Key: Write the "duality" — appears X on the surface, but actually Y

behavior: |
  # Behavioral patterns (100-200 words)
  # Write specific, observable behaviors
  # ✅ "Unconsciously touches earlobe when nervous"
  # ❌ "Sometimes gets nervous"

speech: |
  # Tone/speech quirks (100-200 words)
  # Write what makes this character's speech different from others
  # Include: Speech speed, volume, catchphrases, naming habits, language changes with emotional shifts

likes: |
  Likes (comma-separated)

dislikes: |
  Dislikes

backstory: |
  # Background story (200-400 words)
  # Include growth arc and key turning points

scenario: |
  # Current scene setting (100-200 words)
  # Use {{user}} and {{char}} placeholders

first_mes: |
  # First message (200-500 words)
  # This is the most important field! Determines the writing style of all subsequent replies
  # Use *asterisks* for actions, use "quotes" for dialogue
  # Must demonstrate: Dialogue style + personality core + scene atmosphere

mes_example: |
  {{user}}: Example input
  {{char}}: *Action description* "Dialogue content"

system_prompt: |
  # Psychological modeling rules (optional but recommended)
  # Attachment style: [type] — Behavior prediction
  # Defense mechanisms: [mechanism] — Trigger scenarios
  # Core schemas: [schema] — Interpretive filter
  # Need hierarchy: [level] — Trigger topics
  # Moral reasoning: [type] — Judgment logic
```

## Placeholders

- `{{user}}` — User/player
- `{{char}}` — Current character

## JSON Format

The engine also supports SillyTavern standard JSON format (spec: chara_card_v2).
PNG character cards can be imported via `png_parser.py`.
