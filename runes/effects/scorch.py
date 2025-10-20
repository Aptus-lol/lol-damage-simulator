from data.runes import RUNE_DATA


def initialize_state():
    """Returns the default state for Scorch."""
    return {'cooldown_until': 0.0}


def _is_valid_ability_source(champion, source):
    if source == 'AA':
        return False
    base_source = source.split('_')[0]
    return base_source in champion.ability_definitions


def _calculate_raw_damage(champion):
    rune_info = RUNE_DATA['Scorch']
    base = rune_info['base_damage']
    growth = rune_info['damage_growth']
    return base + growth * (champion.level - 1)


def on_damage_dealt(simulation, event_data):
    """Schedules the Scorch burn if an ability hits and the rune is off cooldown."""
    rune_name = 'Scorch'
    current_time = event_data['time']
    cooldowns = simulation.sim_state['rune_cooldowns']

    if cooldowns.get(rune_name, 0.0) > current_time:
        return

    if not _is_valid_ability_source(simulation.champion, event_data['source']):
        return

    raw_damage = _calculate_raw_damage(simulation.champion)
    if raw_damage <= 0:
        return

    rune_info = RUNE_DATA[rune_name]
    delay = rune_info.get('delay', 1.0)
    simulation._schedule_event(current_time + delay, {
        'type': 'SCORCH_TICK',
        'rune_name': rune_name,
        'raw_damage': raw_damage
    })

    cooldowns[rune_name] = current_time + rune_info['cooldown']
    print(f"    >>> RUNE PROC: {rune_name} burn primed for {current_time + delay:.2f}s <<<")


def on_scorch_tick(simulation, event):
    """Applies the delayed Scorch burn as magic damage."""
    raw_damage = event.get('raw_damage', 0.0)
    if raw_damage <= 0:
        return

    final_damage = simulation._get_mitigated_magic_damage(raw_damage)
    if final_damage <= 0:
        return

    simulation.target.current_hp = max(0, simulation.target.current_hp - final_damage)
    simulation.total_damage += final_damage
    print(f"    >>> RUNE DAMAGE: Scorch dealt {final_damage:.2f} magic damage at t={event['time']:.2f}s <<<")


SCORCH_HANDLERS = {
    'INITIALIZE_STATE': initialize_state,
    'ON_DAMAGE_DEALT': on_damage_dealt,
    'event_handlers': {
        'SCORCH_TICK': on_scorch_tick,
    }
}
