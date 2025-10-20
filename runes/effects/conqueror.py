from data.runes import RUNE_DATA


def initialize_state():
    """Returns the default state for Conqueror."""
    return {
        'stacks': 0,
        'expire_event_id': None,
        'pending_dot_grants': {},
    }


def _calculate_per_stack_value(champion):
    rune_info = RUNE_DATA['Conqueror']
    level_ratio = (champion.level - 1) / 17

    if champion.damage_type.lower() == 'magic':
        min_val = rune_info['ap_per_stack']['min']
        max_val = rune_info['ap_per_stack']['max']
        per_stack = min_val + (max_val - min_val) * level_ratio
        return {'ap': per_stack}

    min_val = rune_info['ad_per_stack']['min']
    max_val = rune_info['ad_per_stack']['max']
    per_stack = min_val + (max_val - min_val) * level_ratio
    return {'bonus_ad': per_stack}


def _get_limited_dot_abilities(champion):
    mapping = {
        'fiddlesticks': {'W', 'R'},
        'diana': {'W'},
    }
    return mapping.get(champion.name.lower(), set())


def on_damage_dealt(simulation, event_data):
    rune_name = 'Conqueror'
    champion = simulation.champion
    state = champion.active_buffs.get(rune_name)
    if state is None:
        return

    damage = event_data.get('final_total', 0)
    if damage <= 0:
        return

    source = event_data.get('source', '')
    base_source = source.split('_')[0]
    limited_dots = _get_limited_dot_abilities(champion)
    if base_source in limited_dots:
        pending_map = state.setdefault('pending_dot_grants', {})
        if not pending_map.get(base_source, False):
            return
        pending_map[base_source] = False

    rune_info = RUNE_DATA[rune_name]
    if source == 'AA':
        stacks_gained = rune_info['stacks_per_auto_melee'] if champion.attack_type == "Melee" else rune_info['stacks_per_auto_ranged']
    elif base_source in champion.ability_definitions:
        champ_name = champion.name.lower()
        if champ_name == 'evelynn' and source == 'Q_BONUS':
            return
        if champ_name == 'ekko' and source == 'Q_RETURN':
            return
        stacks_gained = rune_info['stacks_per_ability']
    else:
        return

    if stacks_gained <= 0:
        return
    max_stacks = rune_info['max_stacks']
    state['stacks'] = min(max_stacks, state.get('stacks', 0) + stacks_gained)
    print(state['stacks'])

    expire_time = event_data['time'] + rune_info['stack_duration']
    if state.get('expire_event_id') is not None:
        simulation._cancel_event(state['expire_event_id'])
    state['expire_event_id'] = simulation._schedule_event(
        expire_time,
        {'type': 'STATE_CHANGE', 'source': 'CONQUEROR_EXPIRE'}
    )

    champion._calculate_current_stats()


def on_state_change(champion, event):
    if event.get('source') == 'CONQUEROR_EXPIRE':
        state = champion.active_buffs.get('Conqueror')
        if state:
            state['stacks'] = 0
            state['expire_event_id'] = None


def get_stats(champion):
    state = champion.active_buffs.get('Conqueror', {})
    stacks = state.get('stacks', 0)
    if stacks <= 0:
        return {}

    per_stack_stats = _calculate_per_stack_value(champion)
    if 'ap' in per_stack_stats:
        return {'ap': per_stack_stats['ap'] * stacks}
    if 'bonus_ad' in per_stack_stats:
        return {'bonus_ad': per_stack_stats['bonus_ad'] * stacks}
    return {}


def on_ability_cast(simulation, event_data):
    rune_name = 'Conqueror'
    champion = simulation.champion
    state = champion.active_buffs.get(rune_name)
    if state is None:
        return

    ability = event_data.get('ability')
    if ability in _get_limited_dot_abilities(champion):
        state.setdefault('pending_dot_grants', {})[ability] = True


CONQUEROR_HANDLERS = {
    'INITIALIZE_STATE': initialize_state,
    'ON_DAMAGE_DEALT': on_damage_dealt,
    'ON_STATE_CHANGE': on_state_change,
    'ON_ABILITY_CAST': on_ability_cast,
    'STAT_PROVIDER': get_stats,
}
