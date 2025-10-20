
from champions.base_champion import BaseChampion

class Diana(BaseChampion):
    def __init__(self, level=1, current_hp_percent=100):
        super().__init__(champion_name="diana", level=level, current_hp_percent=current_hp_percent)
        self.is_passive_as_buff_active = False
        self.aa_counter = 0
        self.passive_lose_buff_event_id = None
        self.moonlight_applied = False

    def _handle_passive_state_change(self, event):
        """Handles Diana's specific passive state changes."""
        source = event['source']
        if source == 'GAIN_DIANA_P_BUFF':
            self.is_passive_as_buff_active = True
        elif source == 'LOSE_DIANA_P_BUFF':
            self.is_passive_as_buff_active = False

    def _get_passive_bonus_stats(self):
        passive_data = self.ability_definitions["P"]
        bonus_entry = passive_data.get("permanent_bonus_as_by_level", 0)
        if isinstance(bonus_entry, list):
            bonus = bonus_entry[self.level - 1]
        else:
            base_bonus = passive_data.get("permanent_bonus_as_base", 0)
            bonus = base_bonus + bonus_entry * (self.level - 1)
        if self.is_passive_as_buff_active:
            return {"bonus_as": bonus * 3 * 100}
        return {"bonus_as": bonus * 100}

    def execute_ability(self, simulation, action, current_time):
        ability_key = action.split()[0]
        ability_def = self.ability_definitions[ability_key]
        cast_time = ability_def.get('cast_time', 0.0)

        if ability_key == 'R':
            damage_delay = 1.0
            completion_time = current_time + cast_time
            simulation._schedule_event(completion_time + damage_delay, {'type': 'DAMAGE', 'source': ability_key})
            simulation._schedule_event(completion_time, {'type': 'ACTION_COMPLETE'})
        elif ability_key == 'W':
            completion_time = current_time + cast_time
            orb_interval = 0.3
            for index in range(3):
                impact_time = completion_time + orb_interval * (index + 1)
                simulation._schedule_event(impact_time, {'type': 'DAMAGE', 'source': f'{ability_key}_ORB{index + 1}'})
            simulation._schedule_event(completion_time, {'type': 'ACTION_COMPLETE'})
        else:
            super().execute_ability(simulation, ability_key, current_time)

    def on_ability_cast(self, simulation, event_data):
        time = event_data['time']
        ability = event_data['ability']
        ability_def = self.ability_definitions.get(ability, {})


        if ability == 'Q':
            print(f"    >>> Diana applied Moonlight at t={time:.2f}s <<<")
            self.moonlight_applied = True
        elif ability == 'E':
            if self.moonlight_applied:
                print(f"    >>> PASSIVE PROC: Diana E cooldown reset at t={time:.2f}s <<<")

                simulation._schedule_event(time, {'type': 'RESET_COOLDOWN', 'ability': 'E'})
                self.moonlight_applied = False

        cc_info = ability_def.get('crowd_control')
        if cc_info:
            cc_type = cc_info.get('type', 'crowd_control')
            label = cc_info.get('label', f"{self.name.capitalize()} Crowd Control")
            apply_time = time + ability_def.get('cast_time', 0.0) + 0.01
            simulation._schedule_event(apply_time, {
                'type': 'STATE_CHANGE',
                'source': 'APPLY_CC',
                'target': simulation.target,
                'cc_type': cc_type,
                'label': label
            })
            duration = cc_info.get('duration', 0)
            if duration:
                simulation._schedule_event(apply_time + duration, {
                    'type': 'STATE_CHANGE',
                    'source': 'REMOVE_CC',
                    'target': simulation.target,
                    'cc_type': cc_type,
                    'label': label
                })

        if self.passive_lose_buff_event_id is not None:
            simulation._cancel_event(self.passive_lose_buff_event_id)
        if not self.is_passive_as_buff_active:
            simulation._schedule_event(time, {'type': 'STATE_CHANGE', 'source': 'GAIN_DIANA_P_BUFF'})
        duration = self.ability_definitions["P"]["buff_duration"]
        self.passive_lose_buff_event_id = simulation._schedule_event(
            time + duration,
            {'type': 'STATE_CHANGE', 'source': 'LOSE_DIANA_P_BUFF'}
        )

    def on_auto_attack_hit(self, simulation, event_data):
        self.aa_counter += 1
        if self.aa_counter % 3 == 0:
            simulation._schedule_event(event_data['time'], {'type': 'DAMAGE', 'source': 'P_PROC'})

    def calculate_damage(self, source, target, event={}):
        """Calculates raw, pre-mitigation damage for Diana's abilities."""
        ap = self.current_stats.get('ap', 0)

        if source == 'Q':
            level_key = self._get_ability_level('Q')
            data = self.ability_definitions['Q']['levels'][level_key]
            return data['base_damage'] + ap * data['ap_ratio']
        if source.startswith('W_ORB'):
            level_key = self._get_ability_level('W')
            data = self.ability_definitions['W']['levels'][level_key]
            return data['base_damage_per_orb'] + ap * data['ap_ratio_per_orb']
        if source == 'W':
            level_key = self._get_ability_level('W')
            data = self.ability_definitions['W']['levels'][level_key]
            per_orb = data['base_damage_per_orb'] + ap * data['ap_ratio_per_orb']
            return per_orb * 3
        if source == 'E':
            level_key = self._get_ability_level('E')
            data = self.ability_definitions['E']['levels'][level_key]
            return data['base_damage'] + ap * data['ap_ratio']
        if source == 'R':
            level_key = self._get_ability_level('R')
            data = self.ability_definitions['R']['levels'][level_key]
            return data['base_damage'] + ap * data['ap_ratio']
        if source == 'P_PROC':
            p_data = self.ability_definitions['P']
            base_dmg = p_data['cleave_base_damage_by_level'][self.level - 1]
            return base_dmg + (ap * p_data['cleave_ap_ratio'])
        return 0
