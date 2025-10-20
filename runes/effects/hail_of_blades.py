from data.runes import RUNE_DATA


def initialize_state():
    """Default state for Hail of Blades."""
    return {
        'is_active': False,
        'attacks_consumed': 0,
        'cooldown_ready_time': 0.0,
        'bonus_attacks': 0,
        'pending_bonus': False,
    }


def on_auto_attack_start(simulation, event_data):
    champion = simulation.champion
    state = champion.active_buffs['Hail of Blades']
    current_time = event_data['time']
    rune_info = RUNE_DATA['Hail of Blades']

    if not state['is_active'] and current_time >= state['cooldown_ready_time']:
        state['is_active'] = True
        state['attacks_consumed'] = 0
        state['cooldown_ready_time'] = current_time + rune_info['cooldown']
        state['bonus_attacks'] = 1 if state.pop('pending_bonus', False) else 0
        print(f"    >>> RUNE PROC: Hail of Blades activated at t={current_time:.2f}s <<<")
    else:
        state['pending_bonus'] = False

    if state['is_active']:
        champion._calculate_current_stats()


def on_auto_attack_hit(simulation, event_data):
    champion = simulation.champion
    state = champion.active_buffs['Hail of Blades']

    if not state['is_active']:
        return

    state['attacks_consumed'] += 1
    rune_info = RUNE_DATA['Hail of Blades']
    max_attacks = rune_info['max_attacks'] + state.get('bonus_attacks', 0)
    deactivated = False

    if state['attacks_consumed'] >= max_attacks:
        state['is_active'] = False
        state['bonus_attacks'] = 0
        deactivated = True

    champion._calculate_current_stats()
    if deactivated:
        base_recovery = 1 / champion.current_stats["attack_speed"]
        next_available = event_data['time'] + base_recovery
        sim_state = simulation.sim_state
        sim_state['auto_attack_timer'] = max(sim_state['auto_attack_timer'], next_available)


def get_stats(champion):
    state = champion.active_buffs.get('Hail of Blades', {})
    if not state.get('is_active'):
        return {}

    rune_info = RUNE_DATA['Hail of Blades']
    bonus = rune_info['bonus_as_percent_melee'] if champion.attack_type == "Melee" else rune_info['bonus_as_percent_ranged']
    return {'bonus_as': bonus}


def on_ability_cast(simulation, event_data):
    champion = simulation.champion
    if champion.name.lower() != 'ekko':
        return
    ability = (event_data.get('ability') or '').split()[0]
    if ability != 'E':
        return
    state = champion.active_buffs['Hail of Blades']
    if state.get('is_active'):
        state['bonus_attacks'] = max(state.get('bonus_attacks', 0), 1)
    else:
        state['pending_bonus'] = True


HAIL_OF_BLADES_HANDLERS = {
    'INITIALIZE_STATE': initialize_state,
    'ON_AUTO_ATTACK_START': on_auto_attack_start,
    'ON_AUTO_ATTACK_HIT': on_auto_attack_hit,
    'ON_ABILITY_CAST': on_ability_cast,
    'STAT_PROVIDER': get_stats,
}
