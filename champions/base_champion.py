
import json
from runes.rune_effects import RUNE_EFFECT_HANDLERS
from items.item_effects import ITEM_EFFECT_HANDLERS
from data.runes import RUNE_DATA
from data.items import ITEM_DATA


class BaseChampion:
    def __init__(self, champion_name, level=1, current_hp_percent=100):
        self.name = champion_name
        self.level = level
        self.current_hp_percent = current_hp_percent


        with open('data/champions.json', 'r') as f: champion_data = json.load(f)[self.name.lower()]
        self.base_stats_data = champion_data["stats"]
        self.attack_type = champion_data.get("attack_type", champion_data.get("range", "Melee"))
        self.damage_type = champion_data.get("damage_type", "Physical")

        with open('data/abilities.json', 'r') as f: self.ability_definitions = json.load(f)[self.name.lower()]


        self.items = []
        self.runes = []
        self.current_stats = {}
        self.active_buffs = {}
        self.current_hp = None
        self.ability_levels_override = {}

    def set_ability_levels(self, ability_levels):
        """Sets manual ability levels (expects ints)."""
        normalized = {}
        for key, value in (ability_levels or {}).items():
            if value:
                normalized[key.upper()] = max(1, int(value))
        self.ability_levels_override = normalized

    def _get_default_ability_level(self, ability_key):
        ability_key = ability_key.upper()
        if ability_key == 'R':
            return '3' if self.level >= 16 else '2' if self.level >= 11 else '1'
        if ability_key in {'Q', 'W', 'E'}:
            if self.level >= 9:
                return '5'
            if self.level >= 7:
                return '4'
            if self.level >= 5:
                return '3'
            if self.level >= 3:
                return '2'
        return '1'

    def _get_ability_level(self, ability_key):
        ability_key = ability_key.upper()
        if ability_key in self.ability_levels_override:
            return str(self.ability_levels_override[ability_key])
        return self._get_default_ability_level(ability_key)

    def equip_build(self, item_name_list):
        self.items = item_name_list


        for item_name in item_name_list:
            handler = ITEM_EFFECT_HANDLERS.get(item_name)
            if handler and 'INITIALIZE_STATE' in handler:
                self.active_buffs[item_name] = handler['INITIALIZE_STATE']()

        self._calculate_current_stats()

    def equip_runes(self, rune_name_list):
        """Equips runes and initializes them with their default state."""
        self.runes = rune_name_list
        for rune_name in rune_name_list:
            handler = RUNE_EFFECT_HANDLERS.get(rune_name)
            if handler and 'INITIALIZE_STATE' in handler:
                self.active_buffs[rune_name] = handler['INITIALIZE_STATE']()
        self._calculate_current_stats()

    def configure_item(self, item_name, config_dict):
        """Configures the state of an already equipped item if supported."""
        if item_name not in self.items:
            print(f"    >>> WARNING: Cannot configure item '{item_name}' because it is not equipped. <<<")
            return

        handler = ITEM_EFFECT_HANDLERS.get(item_name, {})
        if 'CONFIGURE_STATE' not in handler:
            print(f"    >>> WARNING: Item '{item_name}' does not support configuration. <<<")
            return

        item_state = self.active_buffs.setdefault(item_name, handler.get('INITIALIZE_STATE', lambda: {})())
        handler['CONFIGURE_STATE'](item_state, config_dict)
        print(f"    >>> Configured {item_name} with: {config_dict} <<<")
        self._calculate_current_stats()

    def configure_rune(self, rune_name, config_dict):
        """Configures the state of an already equipped rune."""
        if rune_name in self.active_buffs:
            self.active_buffs[rune_name].update(config_dict)
            print(f"    >>> Configured {rune_name} with: {config_dict} <<<")
            self._calculate_current_stats()
        else:
            print(f"    >>> WARNING: Cannot configure rune '{rune_name}' because it is not equipped. <<<")


    def handle_hook(self, hook_name, simulation, event_data):
        if hook_name == 'ON_ABILITY_CAST':
            self.on_ability_cast(simulation, event_data)
        elif hook_name == 'ON_AUTO_ATTACK_HIT':
            self.on_auto_attack_hit(simulation, event_data)
        elif hook_name == 'ON_DAMAGE_DEALT':
            self.on_damage_dealt(simulation, event_data)

    def handle_state_change(self, event):
        source = event.get('source')
        target = event.get('target')

        if source == 'APPLY_CC' and target is not None:
            cc_type = event.get('cc_type', 'crowd_control')
            target.active_debuffs.add(cc_type)
            label = event.get('label', f"{cc_type.capitalize()} applied")
            print(f"    >>> {label} at t={event['time']:.2f}s <<<")
        elif source == 'REMOVE_CC' and target is not None:
            cc_type = event.get('cc_type', 'crowd_control')
            if cc_type in target.active_debuffs:
                target.active_debuffs.remove(cc_type)
            label = event.get('label')
            message = f"{label} ended" if label else f"{cc_type.capitalize()} ended"
            print(f"    >>> {message} at t={event['time']:.2f}s <<<")

        for rune_name in self.runes:
            handler = RUNE_EFFECT_HANDLERS.get(rune_name, {})
            if 'ON_STATE_CHANGE' in handler:
                handler['ON_STATE_CHANGE'](self, event)
        for item_name in self.items:
            handler = ITEM_EFFECT_HANDLERS.get(item_name, {})
            if 'ON_STATE_CHANGE' in handler:
                handler['ON_STATE_CHANGE'](self, event)
        self._handle_passive_state_change(event)
        self._calculate_current_stats()

    def _handle_passive_state_change(self, event):
        pass

    def on_ability_cast(self, simulation, event_data):
        pass

    def on_auto_attack_hit(self, simulation, event_data):
        pass

    def on_damage_dealt(self, simulation, event_data):
        pass

    def _get_passive_bonus_stats(self):
        return {}

    def execute_ability(self, simulation, action, current_time):
        ability_def = self.ability_definitions[action]
        cast_time = ability_def.get('cast_time', 0.0)

        simulation._schedule_event(current_time + cast_time, {'type': 'DAMAGE', 'source': action})
        simulation._schedule_event(current_time + cast_time, {'type': 'ACTION_COMPLETE'})

    def _calculate_current_stats(self):
        n = self.level
        final_stats = {}


        for stat_name, stat_data in self.base_stats_data.items():
            if 'growth' in stat_data:
                base = stat_data['base']
                g = stat_data['growth']
                calculated_growth = g * (n - 1) * (0.7025 + 0.0175 * (n - 1))
                final_stats[stat_name] = base + calculated_growth
            elif 'base' in stat_data:
                final_stats[stat_name] = stat_data['base']

        item_ap = 0; item_bonus_as = 0; item_flat_mpen = 0
        item_bonus_hp = 0; item_percent_mpen_multiplier = 1.0; item_ah = 0
        for item_name in self.items:
            item_data = ITEM_DATA.get(item_name, {})
            stats = item_data.get("stats", {})
            item_ap += stats.get("ap", 0)
            item_bonus_as += stats.get("bonus_as", 0)
            item_flat_mpen += stats.get("flat_mpen", 0)
            item_bonus_hp += stats.get("health", 0)
            item_ah += stats.get("ability_haste", 0)
            item_percent_mpen_multiplier *= (1 - stats.get("percent_mpen", 0))

        final_stats['health'] += item_bonus_hp


        for item_name in self.items:
            passive_data = ITEM_DATA.get(item_name, {}).get("passive", {})
            if "stat_conversions" in passive_data:
                for conversion in passive_data["stat_conversions"]:
                    if conversion["source"] == "bonus" and conversion["from_stat"] == "health":
                        converted_value = item_bonus_hp * conversion["ratio"]
                        item_ap += converted_value

        for item_name in self.items:
            handler = ITEM_EFFECT_HANDLERS.get(item_name, {})
            if 'STAT_PROVIDER' in handler:
                provided_stats = handler['STAT_PROVIDER'](self)
                item_ap += provided_stats.get('ap', 0)
                item_bonus_as += provided_stats.get('bonus_as', 0)
                item_bonus_hp += provided_stats.get('health', 0)
                item_ah += provided_stats.get('ability_haste', 0)
                item_flat_mpen += provided_stats.get('flat_mpen', 0)
                item_percent_mpen_multiplier *= (1 - provided_stats.get('percent_mpen', 0))

        rune_stats = {}
        for rune_name in self.runes:
            handler = RUNE_EFFECT_HANDLERS.get(rune_name, {})
            if 'STAT_PROVIDER' in handler:
                provided_stats = handler['STAT_PROVIDER'](self)
                for stat_name, value in provided_stats.items():
                    rune_stats[stat_name] = rune_stats.get(stat_name, 0) + value

        total_ap_before_multiplier = item_ap + rune_stats.get('ap', 0)

        total_ap_multiplier = 1.0
        for item_name in self.items:
            passive_data = ITEM_DATA.get(item_name, {}).get("passive", {})
            if "ap_multiplier" in passive_data:
                total_ap_multiplier += passive_data["ap_multiplier"]

        final_stats['ap'] = total_ap_before_multiplier * total_ap_multiplier


        final_stats['ability_haste'] = item_ah + rune_stats.get('ability_haste', 0)
        final_stats['flat_mpen'] = item_flat_mpen
        final_stats['percent_mpen'] = 1 - item_percent_mpen_multiplier
        final_stats['attack_damage'] += rune_stats.get('bonus_ad', 0)

        passive_bonuses = self._get_passive_bonus_stats()

        as_data = self.base_stats_data["attack_speed"]
        bonus_as_entry = as_data.get("bonus_as_from_levels", 0)
        if isinstance(bonus_as_entry, list):
            bonus_as_from_levels = bonus_as_entry[n - 1]
        else:
            g = bonus_as_entry

            calculated_growth = g * (n - 1) * (0.7025 + 0.0175 * (n - 1))
            bonus_as_from_levels = calculated_growth
        bonus_as_from_items = item_bonus_as / 100.0
        bonus_as_from_runes = rune_stats.get('bonus_as', 0) / 100.0
        bonus_as_from_passives = passive_bonuses.get('bonus_as', 0) / 100.0

        total_bonus_as_percent = bonus_as_from_levels + bonus_as_from_items + bonus_as_from_runes + bonus_as_from_passives
        as_ratio = as_data.get('ratio', as_data['base'])
        bonus_attack_speed = total_bonus_as_percent * as_ratio
        final_stats["attack_speed"] = as_data['base'] + bonus_attack_speed
        final_stats["total_bonus_as_percent"] = total_bonus_as_percent
        final_stats["attack_windup_percent"] = as_data.get("windup_percent", 0.3)
        self.current_stats = final_stats

        self.current_hp = self.current_stats['health'] * (self.current_hp_percent / 100)


    def get_ability_cooldown(self, ability_key):
        ability_level = self._get_ability_level(ability_key)
        return self.ability_definitions[ability_key]['levels'][ability_level]['cooldown']

    def display_stats(self):
        print(f"----- Stats for Level {self.level} {self.name.capitalize()} -----")
        print(f"Build: {', '.join(self.items) if self.items else 'No Items'}")
        print(f"Runes: {', '.join(self.runes) if self.runes else 'No Runes'}")
        print("-" * 20)
        for stat, value in self.current_stats.items():
            if isinstance(value, float):
                print(f"{stat.replace('_', ' ').capitalize():<20}: {value:.3f}")
            else:
                print(f"{stat.replace('_', ' ').capitalize():<20}: {value}")
        print("-" * 45 + "\n")

    def calculate_damage(self, source, target, event={}):
        """Placeholder for child classes to implement ability damage formulas."""
        return 0
