
from champions.base_champion import BaseChampion

class Fiddlesticks(BaseChampion):
    def __init__(self, level=1, current_hp_percent=100):
        super().__init__(champion_name="fiddlesticks", level=level, current_hp_percent=current_hp_percent)

    def _schedule_fear(self, simulation, apply_time):
        cc_info = self.ability_definitions['Q'].get('crowd_control', {})
        cc_type = cc_info.get('type', 'fear')
        duration = cc_info.get('duration', 0)
        label = cc_info.get('label', "Fiddlesticks Fear")
        simulation._schedule_event(apply_time, {
            'type': 'STATE_CHANGE',
            'source': 'APPLY_CC',
            'target': simulation.target,
            'cc_type': cc_type,
            'label': label
        })
        if duration:
            simulation._schedule_event(apply_time + duration, {
                'type': 'STATE_CHANGE',
                'source': 'REMOVE_CC',
                'target': simulation.target,
                'cc_type': cc_type,
                'label': label
            })

    def execute_ability(self, simulation, action, current_time):
        """Fiddlesticks overrides this to handle his special channeled abilities and fear logic."""

        action_parts = action.split()
        ability_key = action_parts[0]
        modifier = action_parts[1] if len(action_parts) > 1 else None

        ability_def = self.ability_definitions[ability_key]


        cast_time = ability_def.get('cast_time', 0.0)
        if ability_key == 'R' and current_time == 0.0:
            cast_time = 0.0
            print("    >>> R is the first action, cast time is instant! <<<")

        fear_time = current_time + cast_time + 0.01


        if modifier == 'Fear':
            self._schedule_fear(simulation, fear_time)

        if ability_key == 'Q':
            if 'fear' not in simulation.target.active_debuffs:
                self._schedule_fear(simulation, fear_time)

        if ability_key == 'R':
            print(f"    >>> Fiddlesticks is executing his custom 'R' logic <<<")

            total_ticks = ability_def.get("total_ticks")
            for i in range(total_ticks):
                tick_time = current_time + cast_time + (i * ability_def['tick_interval'])
                simulation._schedule_event(tick_time, {'type': 'DAMAGE', 'source': f'{ability_key}_TICK'})

            completion_time = current_time + cast_time
            simulation._schedule_event(completion_time, {'type': 'ACTION_COMPLETE'})

        elif ability_key == 'W':
            print(f"    >>> Fiddlesticks is executing his custom 'W' logic <<<")

            total_ticks = ability_def.get("total_damage_ticks", 0)
            for i in range(total_ticks):
                tick_time = current_time + cast_time + (i * ability_def['tick_interval'])
                simulation._schedule_event(tick_time, {'type': 'DAMAGE', 'source': f'{ability_key}_TICK'})
                if i == total_ticks - 1:
                    simulation._schedule_event(
                        tick_time,
                        {'type': 'DAMAGE', 'source': f'{ability_key}_MISSING'}
                    )

            completion_time = current_time + cast_time + ability_def['channel_duration']
            simulation._schedule_event(completion_time, {'type': 'ACTION_COMPLETE'})
        else:

            super().execute_ability(simulation, ability_key, current_time)

    def calculate_damage(self, source, target, event={}):
        """Calculates raw, pre-mitigation damage for Fiddlesticks' abilities."""
        ap = self.current_stats.get('ap', 0)

        if source == 'W_TICK':
            level_key = self._get_ability_level('W')
            data = self.ability_definitions['W']['levels'][level_key]
            raw_tick_damage = data['base_damage_per_tick'] + (ap * data['ap_ratio_per_tick'])
            return raw_tick_damage
        if source == 'W_MISSING':
            level_key = self._get_ability_level('W')
            data = self.ability_definitions['W']['levels'][level_key]
            missing_health = target.max_hp - target.current_hp
            return missing_health * data.get('missing_hp_damage_percent', 0)

        if source == 'E':
            level_key = self._get_ability_level('E')
            data = self.ability_definitions['E']['levels'][level_key]
            return data['base_damage'] + ap * data['ap_ratio']

        if source == 'Q':
            damage_multiplier = 1.0


            if 'fear' in target.active_debuffs:
                damage_multiplier = 2.0
                target.active_debuffs.remove('fear')
                print("    >>> Fiddlesticks Q damage doubled and consumed Fear <<<")

            level_key = self._get_ability_level('Q')
            data = self.ability_definitions['Q']['levels'][level_key]
            ap_scaling_percent = (self.current_stats.get('ap', 0) / 100) * data['ap_ratio_per_100_ap']
            total_percent_hp = data['current_hp_percent'] + ap_scaling_percent

            return (target.current_hp * total_percent_hp) * damage_multiplier

        if source == 'R_TICK':
            r_rank = self._get_ability_level('R')
            data = self.ability_definitions['R']['levels'][r_rank]
            return data['base_damage_per_tick'] + (ap * data['ap_ratio_per_tick'])

        return 0
