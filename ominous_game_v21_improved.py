#!/usr/bin/env python3
"""
OMINOUS SECTOR V21 | SUSTAINABILITY
An idle/incremental RPG game with fishing, cooking, and combat mechanics.
"""

import time
import math
import random
import json
import os
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field

# --- CONSTANTS ---
LEVEL_SCALING_FACTOR = 200
MIN_ACTION_COST = 2
OFFLINE_TICK_MULTIPLIER = 2
AUTO_SAVE_INTERVAL = 300  # Auto-save every 5 minutes
SAVE_FILE = "ominous_v21.json"
MAX_LEVEL = 99

# --- UI COLORS ---
C = {
    "G": "\033[32m",    # Green
    "Y": "\033[33m",    # Yellow
    "C": "\033[36m",    # Cyan
    "W": "\033[37m",    # White
    "R": "\033[31m",    # Red
    "P": "\033[35m",    # Purple
    "CLR": "\033[H\033[J",
    "BOLD": "\033[1m",
    "RE": "\033[0m"     # Reset
}

# --- GAME DATA ---
WIKI = {
    "Fishing": [
        {"id": "Raw Shrimp", "lvl": 1,  "t": 12, "xp": 15},
        {"id": "Raw Salmon", "lvl": 30, "t": 20, "xp": 60},
        {"id": "Raw Shark",  "lvl": 70, "t": 40, "xp": 250},
        {"id": "Raw Whale",  "lvl": 95, "t": 80, "xp": 800}
    ],
    "Cooking": [
        {"id": "Cooked Shrimp", "lvl": 1,  "t": 10, "xp": 20,   "req": "Raw Shrimp", "heal": 15,  "burn_rate": 0.1},
        {"id": "Cooked Salmon", "lvl": 30, "t": 15, "xp": 80,   "req": "Raw Salmon", "heal": 50,  "burn_rate": 0.15},
        {"id": "Cooked Shark",  "lvl": 70, "t": 30, "xp": 350,  "req": "Raw Shark",  "heal": 200, "burn_rate": 0.2},
        {"id": "Cooked Whale",  "lvl": 95, "t": 60, "xp": 1200, "req": "Raw Whale",  "heal": 750, "burn_rate": 0.25}
    ],
    "Mining": [
        {"id": "Copper Ore", "lvl": 1,  "t": 15, "xp": 25},
        {"id": "Iron Ore",   "lvl": 40, "t": 25, "xp": 100},
        {"id": "Mithril Ore","lvl": 80, "t": 50, "xp": 400}
    ],
    "Smithing": [
        {"id": "Bronze Sword", "lvl": 1,  "t": 20, "xp": 30,  "req": "Copper Ore", "dmg": 15},
        {"id": "Iron Sword",   "lvl": 40, "t": 30, "xp": 120, "req": "Iron Ore",   "dmg": 45},
        {"id": "Bronze Armor", "lvl": 10, "t": 25, "xp": 50,  "req": "Copper Ore", "def": 20}
    ],
    "mobs": [
        {"id": "Goblin",       "lvl": 10, "hp": 400,  "dmg": 30,  "atk_spd": 6,  "xp": 150,  "loot": "Copper Ore"},
        {"id": "Steel-Sentry", "lvl": 40, "hp": 1200, "dmg": 85,  "atk_spd": 9,  "xp": 600,  "loot": "Iron Ore"},
        {"id": "Dragon",       "lvl": 80, "hp": 5000, "dmg": 250, "atk_spd": 12, "xp": 3000, "loot": "Mithril Ore"}
    ]
}


class Player:
    """Player character with skills, inventory, and equipment."""
    
    def __init__(self):
        """Initialize a new player with default stats."""
        self.xp: Dict[str, int] = {
            s: 100 for s in ["Attack", "Strength", "Defence", "Hitpoints", 
                           "Fishing", "Cooking", "Mining", "Smithing"]
        }
        self.xp["Hitpoints"] = 1000
        self.bank: Dict[str, int] = {"Cooked Shrimp": 10}
        self.equip: Dict[str, Optional[str]] = {
            "Body": None,
            "Main-Hand": None,
            "Food": "Cooked Shrimp"
        }
        self.hp: float = 100
        self.ticks: int = 0
        self.action: Optional[Dict[str, str]] = None
        self.save_time: float = time.time()
        self.last_auto_save: float = time.time()
        self.stats: Dict[str, int] = {
            "total_fish_caught": 0,
            "total_meals_cooked": 0,
            "total_food_eaten": 0,
            "total_mobs_killed": 0,
            "times_died": 0,
            "total_items_mined": 0,
            "total_items_smithed": 0
        }

    def get_lvl(self, skill: str) -> int:
        """Calculate level from XP using the game formula."""
        return min(MAX_LEVEL, int(math.sqrt(self.xp.get(skill, 0) / 100) + 1))

    def get_max_hp(self) -> int:
        """Calculate max HP based on Hitpoints level."""
        return self.get_lvl("Hitpoints") * 10
    
    def get_combat_stats(self) -> Tuple[int, int, int]:
        """Get combat stats (attack, strength, defence)."""
        atk = self.get_lvl("Attack")
        str_lvl = self.get_lvl("Strength")
        def_lvl = self.get_lvl("Defence")
        
        # Add weapon bonuses
        if self.equip["Main-Hand"]:
            weapon_data = next((w for w in WIKI.get("Smithing", []) 
                              if w["id"] == self.equip["Main-Hand"]), None)
            if weapon_data:
                str_lvl += weapon_data.get("dmg", 0) // 10
        
        # Add armor bonuses
        if self.equip["Body"]:
            armor_data = next((a for a in WIKI.get("Smithing", []) 
                             if a["id"] == self.equip["Body"]), None)
            if armor_data:
                def_lvl += armor_data.get("def", 0) // 10
        
        return atk, str_lvl, def_lvl
    
    def eat(self) -> str:
        """Consume 1 food from Food slot to heal."""
        food_id = self.equip["Food"]
        if not food_id or self.bank.get(food_id, 0) <= 0:
            return "No food equipped or out of food!"
        
        # Get heal value from cooking data
        heal_val = next((f["heal"] for f in WIKI["Cooking"] if f["id"] == food_id), 0)
        old_hp = int(self.hp)
        self.hp = min(self.get_max_hp(), self.hp + heal_val)
        healed = int(self.hp) - old_hp
        
        self.bank[food_id] -= 1
        self.stats["total_food_eaten"] += 1
        
        if self.bank[food_id] <= 0:
            del self.bank[food_id]
            self.equip["Food"] = None
        
        return f"{C['G']}Ate {food_id} and healed {healed} HP (to {int(self.hp)}/{self.get_max_hp()}).{C['RE']}"


class Engine:
    """Main game engine handling game logic and UI."""
    
    def __init__(self):
        """Initialize the game engine."""
        self.p: Player = Player()
        self.load()

    def sync_offline(self) -> Optional[str]:
        """Process offline progress and return summary message."""
        now = time.time()
        elapsed = int(now - self.p.save_time)
        
        if self.p.action and elapsed > 0:
            # Process offline ticks
            offline_ticks = elapsed * OFFLINE_TICK_MULTIPLIER
            msg = self.resolve_ticks(self.p.action, offline_ticks)
            self.p.save_time = now
            return f"{C['C']}Offline Progress: {elapsed}s processed (~{offline_ticks} ticks){C['RE']}\n{msg}"
        
        self.p.save_time = now
        return None

    def calculate_action_cost(self, data: dict, skill: str) -> int:
        """Calculate ticks required for an action based on skill level."""
        base_time = data["t"]
        level = self.p.get_lvl(skill)
        return max(MIN_ACTION_COST, int(base_time * (1.0 - level / LEVEL_SCALING_FACTOR)))

    def resolve_ticks(self, action: dict, total_ticks: int) -> str:
        """Process game ticks for the current action and return result message."""
        cat, tid = action["cat"], action["id"]
        data = next((t for t in WIKI.get(cat, []) if t["id"] == tid), None)
        
        if not data:
            self.p.action = None
            return f"{C['R']}Invalid action data.{C['RE']}"

        # Check level requirement
        if self.p.get_lvl(cat) < data["lvl"]:
            self.p.action = None
            return f"{C['R']}Level too low for {tid}. Need {cat} level {data['lvl']}.{C['RE']}"

        cost = self.calculate_action_cost(data, cat)
        comps = total_ticks // cost

        if comps <= 0:
            return ""

        # Handle resource requirements (cooking)
        if "req" in data:
            available = self.p.bank.get(data["req"], 0)
            comps = min(comps, available)
            
            if comps <= 0:
                self.p.action = None
                return f"{C['R']}Out of {data['req']}! Action stopped.{C['RE']}"
            
            self.p.bank[data["req"]] -= comps

        # Handle burn rate for cooking
        success_count = comps
        if cat == "Cooking" and "burn_rate" in data:
            burn_rate = max(0, data["burn_rate"] - (self.p.get_lvl(cat) / 500))
            burned = sum(1 for _ in range(comps) if random.random() < burn_rate)
            success_count = comps - burned
            if burned > 0:
                self.p.bank["Burnt Food"] = self.p.bank.get("Burnt Food", 0) + burned

        # Award XP and items
        self.p.xp[cat] += (data["xp"] * comps)
        self.p.bank[tid] = self.p.bank.get(tid, 0) + success_count
        self.p.ticks += (comps * cost)

        # Update stats
        if cat == "Fishing":
            self.p.stats["total_fish_caught"] += comps
        elif cat == "Cooking":
            self.p.stats["total_meals_cooked"] += success_count
        elif cat == "Mining":
            self.p.stats["total_items_mined"] += comps
        elif cat == "Smithing":
            self.p.stats["total_items_smithed"] += comps

        # Build result message
        burned_msg = ""
        if cat == "Cooking" and comps > success_count:
            burned_msg = f" ({comps - success_count} burned)"
        
        return f"{C['G']}Completed {success_count}x {tid}{burned_msg}. +{data['xp'] * comps:,} {cat} XP{C['RE']}"

    def combat(self, mob_id: str) -> str:
        """Execute combat encounter with specified mob."""
        mob = next((m for m in WIKI["mobs"] if m["id"] == mob_id), None)
        if not mob:
            return f"{C['R']}Invalid mob!{C['RE']}"

        # Combat setup
        mob_hp = mob["hp"]
        player_atk, player_str, player_def = self.p.get_combat_stats()
        
        log = [f"{C['BOLD']}{C['Y']}=== COMBAT: {mob_id} (Lvl {mob['lvl']}) ==={C['RE']}"]
        log.append(f"Enemy HP: {mob_hp} | Your HP: {int(self.p.hp)}/{self.p.get_max_hp()}")
        
        round_num = 0
        while mob_hp > 0 and self.p.hp > 0:
            round_num += 1
            
            # Player attacks
            if random.random() < (player_atk / (player_atk + mob["lvl"]) * 0.8):
                damage = random.randint(1, player_str) + player_str // 2
                mob_hp -= damage
                log.append(f"{C['G']}Round {round_num}: You hit for {damage} damage!{C['RE']}")
            else:
                log.append(f"{C['Y']}Round {round_num}: You missed!{C['RE']}")
            
            if mob_hp <= 0:
                break
            
            # Mob attacks
            if random.random() < (mob["lvl"] / (mob["lvl"] + player_def) * 0.7):
                damage = random.randint(1, mob["dmg"]) + mob["dmg"] // 3
                self.p.hp -= damage
                log.append(f"{C['R']}{mob_id} hits you for {damage} damage!{C['RE']}")
            else:
                log.append(f"{C['C']}{mob_id} missed!{C['RE']}")
            
            # Auto-eat if HP is low
            if self.p.hp < self.p.get_max_hp() * 0.3 and self.p.equip["Food"]:
                eat_msg = self.p.eat()
                log.append(f"  {eat_msg}")
        
        # Combat resolution
        if self.p.hp <= 0:
            self.p.hp = self.p.get_max_hp()  # Respawn
            self.p.stats["times_died"] += 1
            log.append(f"{C['R']}{C['BOLD']}YOU DIED! Respawned at full HP.{C['RE']}")
            return "\n".join(log)
        
        # Victory
        self.p.stats["total_mobs_killed"] += 1
        for skill in ["Attack", "Strength", "Defence", "Hitpoints"]:
            self.p.xp[skill] += mob["xp"] // 4
        
        if mob["loot"]:
            loot_amount = random.randint(1, 3)
            self.p.bank[mob["loot"]] = self.p.bank.get(mob["loot"], 0) + loot_amount
            log.append(f"{C['G']}{C['BOLD']}VICTORY! +{mob['xp']} XP | Loot: {loot_amount}x {mob['loot']}{C['RE']}")
        
        return "\n".join(log)

    def draw_dashboard(self):
        """Display the main game dashboard."""
        os.system('cls' if os.name == 'nt' else 'clear')
        p = self.p
        
        print(f"{C['BOLD']}{C['C']}╔═══════════════════════════════════════════════════════════════════╗{C['RE']}")
        print(f"{C['BOLD']}{C['C']}║     OMINOUS SECTOR V21 | SUSTAINABILITY - Enhanced Edition       ║{C['RE']}")
        print(f"{C['BOLD']}{C['C']}╚═══════════════════════════════════════════════════════════════════╝{C['RE']}")
        
        print(f"\n{C['BOLD']}TIME:{C['RE']} {p.ticks:,} ticks | " +
              f"{C['BOLD']}HP:{C['RE']} {C['G'] if p.hp > p.get_max_hp() * 0.5 else C['R']}{int(p.hp)}/{p.get_max_hp()}{C['RE']} | " +
              f"{C['BOLD']}Action:{C['RE']} {C['Y']}{p.action['id'] if p.action else 'Idle'}{C['RE']}")
        
        # Skills display
        print(f"\n{C['BOLD']}[SKILLS]{C['RE']}")
        skill_keys = list(p.xp.keys())
        for i in range(0, len(skill_keys), 2):
            s1 = skill_keys[i]
            s2 = skill_keys[i+1] if i+1 < len(skill_keys) else None
            line = f"  {s1.ljust(12)}: {C['C']}{p.get_lvl(s1):2d}{C['RE']}/{MAX_LEVEL}"
            if s2:
                line += f" │ {s2.ljust(12)}: {C['C']}{p.get_lvl(s2):2d}{C['RE']}/{MAX_LEVEL}"
            print(line)
        
        # Equipment display
        print(f"\n{C['BOLD']}[EQUIPMENT]{C['RE']}")
        for slot, item in p.equip.items():
            count_str = f" ({p.bank.get(item, 0)})" if item and slot == "Food" else ""
            item_display = f"{C['G']}{item}{count_str}{C['RE']}" if item else f"{C['R']}EMPTY{C['RE']}"
            print(f"  {slot.ljust(10)}: {item_display}")
        
        # Bank preview
        bank_items = {k: v for k, v in p.bank.items() if v > 0}
        bank_preview = ", ".join([f"{k}({v})" for k, v in sorted(bank_items.items())[:8]])
        if len(bank_items) > 8:
            bank_preview += "..."
        print(f"\n{C['BOLD']}[BANK]{C['RE']} ({len(bank_items)} items): {bank_preview}")
        
        print(f"\n{C['BOLD']}{'─' * 70}{C['RE']}")
        print(f"  {C['C']}[F]{C['RE']}ish  {C['C']}[C]{C['RE']}ook  {C['C']}[M]{C['RE']}ine  " +
              f"{C['C']}[S]{C['RE']}mith  {C['C']}[E]{C['RE']}at  {C['C']}[R]{C['RE']}aid  " +
              f"{C['C']}[B]{C['RE']}ank  {C['C']}[H]{C['RE']}elp  {C['C']}[Q]{C['RE']}uit")

    def show_selection_menu(self, category: str) -> Optional[dict]:
        """Display selection menu for fishing, cooking, mining, or smithing."""
        items = WIKI.get(category, [])
        if not items:
            return None
        
        print(f"\n{C['BOLD']}=== {category.upper()} MENU ==={C['RE']}")
        print(f"{'#':<4} {'Item':<20} {'Lvl':<6} {'Time':<6} {'XP':<8} {'Extra':<20}")
        print("─" * 70)
        
        for i, item in enumerate(items, 1):
            lvl_color = C['G'] if self.p.get_lvl(category) >= item["lvl"] else C['R']
            extra = ""
            if "req" in item:
                have = self.p.bank.get(item["req"], 0)
                extra = f"Needs: {item['req']} ({have})"
            elif "heal" in item:
                extra = f"Heals: {item['heal']} HP"
            elif "dmg" in item:
                extra = f"Damage: +{item['dmg']}"
            elif "def" in item:
                extra = f"Defence: +{item['def']}"
            
            cost = self.calculate_action_cost(item, category)
            print(f"{i:<4} {item['id']:<20} {lvl_color}{item['lvl']:<6}{C['RE']} " +
                  f"{cost:<6} {item['xp']:<8} {extra:<20}")
        
        print(f"\nYour {category} level: {C['C']}{self.p.get_lvl(category)}{C['RE']}")
        choice = input(f"Select item # (or Enter to cancel): ").strip()
        
        if choice.isdigit() and 1 <= int(choice) <= len(items):
            selected = items[int(choice) - 1]
            if self.p.get_lvl(category) >= selected["lvl"]:
                return {"cat": category, "id": selected["id"]}
            else:
                print(f"{C['R']}Level too low! Need {category} level {selected['lvl']}.{C['RE']}")
                time.sleep(2)
        
        return None

    def show_raid_menu(self):
        """Display mob selection menu for raids."""
        print(f"\n{C['BOLD']}=== RAID MENU ==={C['RE']}")
        print(f"{'#':<4} {'Mob':<20} {'Lvl':<6} {'HP':<8} {'Damage':<8} {'Loot':<15}")
        print("─" * 70)
        
        for i, mob in enumerate(WIKI["mobs"], 1):
            rec_lvl = (mob["lvl"] + self.p.get_lvl("Defence")) // 2
            lvl_color = C['G'] if rec_lvl <= 50 else C['Y'] if rec_lvl <= 75 else C['R']
            print(f"{i:<4} {mob['id']:<20} {lvl_color}{mob['lvl']:<6}{C['RE']} " +
                  f"{mob['hp']:<8} {mob['dmg']:<8} {mob['loot']:<15}")
        
        atk, str_lvl, def_lvl = self.p.get_combat_stats()
        print(f"\nYour combat stats: ATK {C['C']}{atk}{C['RE']} | STR {C['C']}{str_lvl}{C['RE']} | DEF {C['C']}{def_lvl}{C['RE']}")
        print(f"HP: {C['G']}{int(self.p.hp)}/{self.p.get_max_hp()}{C['RE']}")
        
        choice = input(f"Select mob # to fight (or Enter to cancel): ").strip()
        
        if choice.isdigit() and 1 <= int(choice) <= len(WIKI["mobs"]):
            mob = WIKI["mobs"][int(choice) - 1]
            result = self.combat(mob["id"])
            print(result)
            input("\nPress Enter to continue...")

    def show_bank_menu(self):
        """Display bank and equipment management menu."""
        while True:
            os.system('cls' if os.name == 'nt' else 'clear')
            print(f"{C['BOLD']}=== BANK & EQUIPMENT ==={C['RE']}\n")
            
            # Show equipment
            print(f"{C['BOLD']}Current Equipment:{C['RE']}")
            for slot, item in self.p.equip.items():
                count_str = f" (x{self.p.bank.get(item, 0)})" if item else ""
                print(f"  {slot}: {item or 'None'}{count_str}")
            
            # Show bank contents
            print(f"\n{C['BOLD']}Bank Contents:{C['RE']}")
            bank_items = {k: v for k, v in self.p.bank.items() if v > 0}
            if bank_items:
                for i, (item, qty) in enumerate(sorted(bank_items.items()), 1):
                    print(f"  {i:2d}. {item:<25} x{qty}")
            else:
                print("  (Empty)")
            
            print(f"\n{C['C']}[1]{C['RE']} Equip Food  {C['C']}[2]{C['RE']} Equip Weapon  " +
                  f"{C['C']}[3]{C['RE']} Equip Armor  {C['C']}[Enter]{C['RE']} Back")
            
            choice = input(">> ").strip()
            
            if choice == "1":
                self.equip_item("Food", "Cooking")
            elif choice == "2":
                self.equip_item("Main-Hand", "Smithing", "dmg")
            elif choice == "3":
                self.equip_item("Body", "Smithing", "def")
            elif choice == "":
                break

    def equip_item(self, slot: str, category: str, stat: Optional[str] = None):
        """Equip an item to the specified slot."""
        items = [k for k in self.p.bank.keys() if self.p.bank[k] > 0]
        
        if slot == "Food":
            items = [i for i in items if any(f["id"] == i for f in WIKI["Cooking"])]
        elif stat:
            valid_ids = [item["id"] for item in WIKI[category] if stat in item]
            items = [i for i in items if i in valid_ids]
        
        if not items:
            print(f"{C['R']}No valid items to equip!{C['RE']}")
            time.sleep(1)
            return
        
        print(f"\nAvailable items: {', '.join(items)}")
        choice = input("Item name to equip: ").strip()
        
        if choice in items:
            self.p.equip[slot] = choice
            print(f"{C['G']}Equipped {choice} to {slot}!{C['RE']}")
        else:
            print(f"{C['R']}Invalid item!{C['RE']}")
        time.sleep(1)

    def show_help(self):
        """Display help information."""
        os.system('cls' if os.name == 'nt' else 'clear')
        print(f"{C['BOLD']}{C['C']}=== HELP & GUIDE ==={C['RE']}\n")
        
        print(f"{C['BOLD']}Game Overview:{C['RE']}")
        print("  OMINOUS SECTOR V21 is an idle RPG where you train skills, gather resources,")
        print("  and fight monsters. Progress continues even when you're offline!\n")
        
        print(f"{C['BOLD']}Skills:{C['RE']}")
        print("  • Fishing: Catch raw fish to cook for food")
        print("  • Cooking: Cook raw fish into healing food (may burn at low levels)")
        print("  • Mining: Gather ore for smithing")
        print("  • Smithing: Create weapons and armor from ore")
        print("  • Combat: Attack, Strength, Defence, Hitpoints\n")
        
        print(f"{C['BOLD']}Commands:{C['RE']}")
        print("  [F]ish   - Select a fishing spot to catch fish")
        print("  [C]ook   - Select food to cook from raw ingredients")
        print("  [M]ine   - Select an ore type to mine")
        print("  [S]mith  - Craft weapons and armor from ore")
        print("  [E]at    - Consume equipped food to heal")
        print("  [R]aid   - Fight monsters for XP and loot")
        print("  [B]ank   - Manage inventory and equipment")
        print("  [H]elp   - Show this help screen")
        print("  [Q]uit   - Save and exit\n")
        
        print(f"{C['BOLD']}Tips:{C['RE']}")
        print("  • Higher skill levels reduce action time and burn rates")
        print("  • Always keep food equipped for auto-eating in combat")
        print("  • Offline progress uses 2x time multiplier")
        print("  • Game auto-saves every 5 minutes")
        print(f"  • Your stats: {self.p.stats}\n")
        
        input("Press Enter to continue...")

    def run(self):
        """Main game loop."""
        # Check for offline progress
        offline_msg = self.sync_offline()
        if offline_msg:
            os.system('cls' if os.name == 'nt' else 'clear')
            print(offline_msg)
            input("\nPress Enter to continue...")
        
        while True:
            # Auto-save check
            if time.time() - self.p.last_auto_save > AUTO_SAVE_INTERVAL:
                self.save()
                self.p.last_auto_save = time.time()
            
            # Process current action
            if self.p.action:
                msg = self.resolve_ticks(self.p.action, 10)
                if msg:
                    pass  # Action completed, continue
            
            self.draw_dashboard()
            cmd = input(">> ").upper().strip()
            
            if cmd == "F":
                action = self.show_selection_menu("Fishing")
                if action:
                    self.p.action = action
                    print(f"{C['G']}Started fishing for {action['id']}.{C['RE']}")
                    time.sleep(1)
            
            elif cmd == "C":
                action = self.show_selection_menu("Cooking")
                if action:
                    self.p.action = action
                    print(f"{C['G']}Started cooking {action['id']}.{C['RE']}")
                    time.sleep(1)
            
            elif cmd == "M":
                action = self.show_selection_menu("Mining")
                if action:
                    self.p.action = action
                    print(f"{C['G']}Started mining {action['id']}.{C['RE']}")
                    time.sleep(1)
            
            elif cmd == "S":
                action = self.show_selection_menu("Smithing")
                if action:
                    self.p.action = action
                    print(f"{C['G']}Started smithing {action['id']}.{C['RE']}")
                    time.sleep(1)
            
            elif cmd == "E":
                print(self.p.eat())
                time.sleep(1)
            
            elif cmd == "R":
                self.p.action = None
                self.show_raid_menu()
            
            elif cmd == "B":
                self.p.action = None
                self.show_bank_menu()
            
            elif cmd == "H":
                self.show_help()
            
            elif cmd == "Q":
                self.save()
                print(f"\n{C['G']}Game saved. Thanks for playing!{C['RE']}")
                break
            
            elif cmd == "STATS":
                # Hidden stats command
                print(f"\n{C['BOLD']}Player Statistics:{C['RE']}")
                for key, value in self.p.stats.items():
                    print(f"  {key}: {value:,}")
                input("\nPress Enter to continue...")

    def save(self):
        """Save game state to file."""
        try:
            self.p.save_time = time.time()
            with open(SAVE_FILE, "w") as f:
                json.dump(self.p.__dict__, f, indent=2)
            print(f"{C['G']}Game saved successfully.{C['RE']}")
        except Exception as e:
            print(f"{C['R']}Save failed: {e}{C['RE']}")

    def load(self):
        """Load game state from file."""
        try:
            if os.path.exists(SAVE_FILE):
                with open(SAVE_FILE, "r") as f:
                    data = json.load(f)
                    # Validate and load data
                    self.p.__dict__.update(data)
                    # Ensure new fields exist for backwards compatibility
                    if "stats" not in self.p.__dict__:
                        self.p.stats = {
                            "total_fish_caught": 0,
                            "total_meals_cooked": 0,
                            "total_food_eaten": 0,
                            "total_mobs_killed": 0,
                            "times_died": 0,
                            "total_items_mined": 0,
                            "total_items_smithed": 0
                        }
                    if "last_auto_save" not in self.p.__dict__:
                        self.p.last_auto_save = time.time()
                print(f"{C['G']}Save file loaded.{C['RE']}")
        except Exception as e:
            print(f"{C['Y']}No save file found or load failed: {e}. Starting new game.{C['RE']}")


def main():
    """Main entry point."""
    try:
        game = Engine()
        game.run()
    except KeyboardInterrupt:
        print(f"\n{C['Y']}Game interrupted. Progress saved.{C['RE']}")
        game.save()
    except Exception as e:
        print(f"{C['R']}Error: {e}{C['RE']}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
