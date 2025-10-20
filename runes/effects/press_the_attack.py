from data.runes import RUNE_DATA

def initialize_state():
    """Returns the default state for Press the Attack."""
    return {'hits': 0, 'is_exposed': False, 'amp_ready_time': 0.0}

def on_auto_attack_hit(simulation, event_data):
    """Counts auto-attacks and procs Press the Attack on the 3rd hit."""
    rune_name = 'Press the Attack'
    state = simulation.champion.active_buffs.get(rune_name, {})


    if state.get('is_exposed', False):
        return

    state['hits'] = state.get('hits', 0) + 1

    if state['hits'] >= RUNE_DATA[rune_name]['hits_to_proc']:
        print(f"    >>> RUNE PROC: {rune_name} at t={event_data['time']:.2f}s <<<")


        rune_info = RUNE_DATA[rune_name]
        level = simulation.champion.level
        raw_damage = rune_info['proc_base_damage'] + (rune_info['proc_damage_per_level'] * (level - 1))


        champion_damage_type = simulation.champion.damage_type
        if champion_damage_type == "Magic":
            payload_key = "magic_raw"
        else:
            payload_key = "physical_raw"

        simulation._schedule_event(
            event_data['time'],
            {
                'type': 'DAMAGE',
                'source': rune_name.upper(),
                'direct_damage': {payload_key: raw_damage},
            }
        )

        final_damage = simulation._get_mitigated_magic_damage(raw_damage) if champion_damage_type == "Magic" else simulation._get_mitigated_physical_damage(raw_damage)
        print(f"    - Rune Damage ({rune_name}): {final_damage:.2f} ({champion_damage_type})")


        state['is_exposed'] = True
        state['amp_ready_time'] = event_data['time'] + 0.05
        state['hits'] = 0


def on_calculate_damage_amplifiers(simulation, amp_state):
    """Applies the 8% damage amp if the target is exposed."""
    rune_name = 'Press the Attack'
    state = simulation.champion.active_buffs.get(rune_name, {})

    if state.get('is_exposed', False):
        ready_time = state.get('amp_ready_time', 0.0)
        current_time = amp_state.get('time', 0.0)
        if current_time < ready_time:
            return
        amp_value = 1 + RUNE_DATA[rune_name]['damage_amp_percent']
        amp_state['multiplier'] *= amp_value


PRESS_THE_ATTACK_HANDLERS = {
    'INITIALIZE_STATE': initialize_state,
    'ON_AUTO_ATTACK_HIT': on_auto_attack_hit,
    'ON_CALCULATE_DAMAGE_AMPLIFIERS': on_calculate_damage_amplifiers,
}
