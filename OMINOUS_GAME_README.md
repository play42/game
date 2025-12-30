# OMINOUS SECTOR V21 | SUSTAINABILITY - Enhanced Edition

An idle/incremental RPG game with fishing, cooking, mining, smithing, and combat mechanics.

## Features

### Core Systems
- **Fishing**: Catch raw fish from 4 different fish types (Shrimp, Salmon, Shark, Whale)
- **Cooking**: Cook raw fish into healing food with burn mechanics affected by skill level
- **Mining**: Gather ore resources (Copper, Iron, Mithril)
- **Smithing**: Craft weapons and armor from mined ore
- **Combat**: Fight monsters with dynamic combat system using Attack, Strength, Defence stats
- **Offline Progress**: Continue progressing even when not playing (2x multiplier)
- **Auto-Save**: Automatic saves every 5 minutes

### Skills System
8 trainable skills with level cap of 99:
- Attack, Strength, Defence, Hitpoints (Combat)
- Fishing, Cooking, Mining, Smithing (Gathering/Production)

### Equipment System
- **Main-Hand**: Equip weapons for combat bonuses
- **Body**: Equip armor for defence bonuses
- **Food**: Auto-consume during combat when HP is low

### Combat System
- Fight 3 different monsters (Goblin, Steel-Sentry, Dragon)
- Dynamic damage calculation based on stats and equipment
- Auto-eating when HP drops below 30%
- XP rewards and loot drops
- Respawn system on death

## Improvements from V21

### Critical Fixes
✅ Fixed HTML entity corruption (`&nbsp;`, `&lt;`, `&gt;`)
✅ Fixed syntax errors and made code runnable
✅ Added proper error handling for save/load operations
✅ Added backwards compatibility for save files

### New Features
✅ Selection menus for all skilling activities
✅ Fully implemented combat system with 3 mobs
✅ Mining and Smithing skills implementation
✅ Equipment management system
✅ Auto-save functionality (every 5 minutes)
✅ Comprehensive help system
✅ Player statistics tracking
✅ Burn mechanics for cooking
✅ Level-based action speed scaling

### Code Quality Improvements
✅ Added type hints for better maintainability
✅ Extracted magic numbers to constants
✅ Added docstrings to all methods
✅ Better code organization with proper class structure
✅ Improved UI with better formatting and colors
✅ Added input validation
✅ Try-except blocks for file operations
✅ Statistics tracking system

### UI/UX Enhancements
✅ Better dashboard with bordered header
✅ Color-coded skill levels and HP
✅ Detailed selection menus showing requirements
✅ Combat log with round-by-round updates
✅ Bank management interface
✅ Equipment display with quantities
✅ Help command with full game guide
✅ Better feedback messages for all actions

## How to Play

### Installation
```bash
python3 ominous_game_v21_improved.py
```

### Commands
- **[F]ish** - Select a fishing spot to catch fish
- **[C]ook** - Select food to cook from raw ingredients
- **[M]ine** - Select an ore type to mine
- **[S]mith** - Craft weapons and armor from ore
- **[E]at** - Consume equipped food to heal
- **[R]aid** - Fight monsters for XP and loot
- **[B]ank** - Manage inventory and equipment
- **[H]elp** - Show help screen
- **[Q]uit** - Save and exit
- **STATS** - (Hidden) View detailed statistics

### Tips
- Higher skill levels reduce action time and burn rates
- Always keep food equipped for auto-eating in combat
- Offline progress uses 2x time multiplier
- Game auto-saves every 5 minutes
- Mine ore to craft better equipment for combat
- Cook high-level food for better healing

## Game Progression

1. **Early Game**: Fish for Shrimp, cook them for food
2. **Mid Game**: Unlock Salmon (lvl 30), start Mining copper ore
3. **Combat Ready**: Craft Bronze equipment, fight Goblins
4. **Late Game**: Mine Iron/Mithril, craft advanced equipment, fight Dragons

## Technical Details

### Save System
- Saves to `ominous_v21.json`
- Auto-saves every 5 minutes
- Manual save on quit
- Backwards compatible with old saves

### XP Formula
```python
level = min(99, int(sqrt(xp / 100) + 1))
```

### Action Speed Formula
```python
ticks = max(2, int(base_time * (1.0 - level / 200)))
```

### Combat Formula
- Hit chance: `(attacker_stat / (attacker_stat + defender_level)) * accuracy_modifier`
- Damage: `random(1, max_damage) + max_damage // 3`

## Statistics Tracked
- Total fish caught
- Total meals cooked
- Total food eaten
- Total mobs killed
- Times died
- Total items mined
- Total items smithed

## Requirements
- Python 3.6+
- No external dependencies
- Works on Linux, macOS, Windows

## License
See main repository LICENSE file
