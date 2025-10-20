from data.runes import RUNE_DATA


def initialize_state():
    """Returns the default state for First Strike."""
    return {
        'is_active': False,
        'expire_event_id': None,
        'cooldown_ready_time': 0.0,
    }


def on_damage_dealt(simulation, event_data):
    rune_name = 'First Strike'
    champion = simulation.champion
    state = champion.active_buffs[rune_name]
    current_time = event_data['time']
    rune_info = RUNE_DATA[rune_name]

    if event_data.get('source') == rune_name.upper():
        return

    final_total = event_data.get('final_total', 0)
    if final_total <= 0:
        return

    if not state['is_active']:
        state['is_active'] = True
        expire_time = current_time + rune_info['duration']
        if state['expire_event_id'] is not None:
            simulation._cancel_event(state['expire_event_id'])
        state['expire_event_id'] = simulation._schedule_event(
            expire_time,
            {'type': 'STATE_CHANGE', 'source': 'FIRST_STRIKE_EXPIRE'}
        )
        print(f"    >>> RUNE PROC: First Strike activated at t={current_time:.2f}s <<<")

    bonus_true_percent = rune_info['bonus_true_percent']
    bonus_true_damage = final_total * bonus_true_percent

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
    print(f"    - Rune Damage (First Strike): {bonus_true_damage:.2f}")


def on_state_change(champion, event):
    if event.get('source') == 'FIRST_STRIKE_EXPIRE':
        state = champion.active_buffs.get('First Strike')
        if state:
            state['is_active'] = False
            state['expire_event_id'] = None
            state['is_active'] = False


FIRST_STRIKE_HANDLERS = {
    'INITIALIZE_STATE': initialize_state,
    'ON_DAMAGE_DEALT': on_damage_dealt,
    'ON_STATE_CHANGE': on_state_change,
}
