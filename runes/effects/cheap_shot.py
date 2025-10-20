from data.runes import RUNE_DATA


def initialize_state():
    """Returns the default state for Cheap Shot."""
    return {'cooldown_until': 0.0}


def _is_valid_damage_source(champion, source):
    if source == 'AA':
        return True
    base_source = source.split('_')[0]
    return base_source in champion.ability_definitions


def _calculate_bonus_true_damage(champion):
    rune_info = RUNE_DATA['Cheap Shot']
    base = rune_info['base_true_damage']
    growth = rune_info['true_damage_growth']
    return base + growth * (champion.level - 1)


def on_damage_dealt(simulation, event_data):
    """Deals bonus true damage when hitting a crowd-controlled target."""
    rune_name = 'Cheap Shot'
    state = simulation.champion.active_buffs.get(rune_name)
    if state is None:
        state = simulation.champion.active_buffs[rune_name] = initialize_state()

    if state.get('cooldown_until', 0.0) > event_data['time']:
        return

    source = event_data['source']
    if not _is_valid_damage_source(simulation.champion, source):
        return

    target = simulation.target
    if not target.active_debuffs:
        return

    bonus_true_damage = _calculate_bonus_true_damage(simulation.champion)
    if bonus_true_damage <= 0:
        return
    simulation._schedule_event(
        event_data['time'],
        {
            'type': 'DAMAGE',
            'source': rune_name.upper(),
            'direct_damage': {'true_raw': bonus_true_damage},
        }
    )
    state['cooldown_until'] = event_data['time'] + RUNE_DATA[rune_name]['cooldown']

    print(f"    >>> RUNE PROC: {rune_name} dealt {bonus_true_damage:.2f} true damage <<<")


CHEAP_SHOT_HANDLERS = {
    'INITIALIZE_STATE': initialize_state,
    'ON_DAMAGE_DEALT': on_damage_dealt,
}
