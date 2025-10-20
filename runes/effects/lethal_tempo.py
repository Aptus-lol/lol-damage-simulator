from data.runes import RUNE_DATA


def initialize_state():
    """Returns the default state for Lethal Tempo."""
    return {'stacks': 0}


def _get_mode(champion):
    return 'melee' if champion.attack_type == "Melee" else 'ranged'


def _get_bonus_as_per_stack(champion):
    rune_info = RUNE_DATA['Lethal Tempo']
    per_stack = rune_info['bonus_as_per_stack']
    return per_stack[_get_mode(champion)]


def _calculate_bonus_damage(champion, stack_count=None):
    rune_info = RUNE_DATA['Lethal Tempo']
    state = champion.active_buffs['Lethal Tempo']
    current_stacks = state.get('stacks', 0)
    stacks = stack_count if stack_count is not None else current_stacks
    if stacks < rune_info['max_stacks']:
        return 0.0

    mode = _get_mode(champion)
    empowered = rune_info['empowered'][mode]
    level_ratio = (champion.level - 1) / 17
    base_damage = empowered['base_min'] + (empowered['base_max'] - empowered['base_min']) * level_ratio

    bonus_percent = champion.current_stats.get('total_bonus_as_percent', 0.0)
    if stacks > current_stacks:
        bonus_percent += (_get_bonus_as_per_stack(champion) / 100.0) * (stacks - current_stacks)

    multiplier = 1 + bonus_percent * empowered['bonus_as_scale']
    return base_damage * multiplier


def on_auto_attack_hit(simulation, event_data):
    """When an auto hits, gain a stack of Lethal Tempo for 6 seconds and fire empowered bolt at max stacks."""
    rune_info = RUNE_DATA['Lethal Tempo']
    state = simulation.champion.active_buffs['Lethal Tempo']
    current_stacks = state.get('stacks', 0)
    pending_stacks = min(rune_info['max_stacks'], current_stacks + 1)

    simulation._schedule_event(
        event_data['time'], {'type': 'STATE_CHANGE', 'source': 'LETHAL_TEMPO_STACK_GAIN'}
    )
    duration = rune_info['duration']
    simulation._schedule_event(
        event_data['time'] + duration, {'type': 'STATE_CHANGE', 'source': 'LETHAL_TEMPO_STACK_LOSE'}
    )

    bonus_damage = _calculate_bonus_damage(simulation.champion, stack_count=pending_stacks)
    if bonus_damage <= 0:
        return

    damage_key = 'magic_raw' if simulation.champion.damage_type == "Magic" else 'physical_raw'
    simulation._schedule_event(
        event_data['time'],
        {
            'type': 'DAMAGE',
            'source': 'LETHAL_TEMPO_BOLT',
            'direct_damage': {damage_key: bonus_damage},
        },
    )


def get_stats(champion):
    """
    Calculates the bonus stats provided by Lethal Tempo based on its current stacks
    and whether the champion is melee or ranged.
    """
    stats = {"bonus_as": 0}
    lt_stacks = champion.active_buffs['Lethal Tempo']['stacks']

    if lt_stacks > 0:
        stats["bonus_as"] = _get_bonus_as_per_stack(champion) * lt_stacks
    return stats


def on_state_change(champion, event):
    """Handles gaining and losing stacks for Lethal Tempo."""
    source = event['source']
    rune_info = RUNE_DATA['Lethal Tempo']
    max_stacks = rune_info['max_stacks']
    current_stacks = champion.active_buffs['Lethal Tempo']['stacks']

    if source == 'LETHAL_TEMPO_STACK_GAIN':
        champion.active_buffs['Lethal Tempo']['stacks'] = min(max_stacks, current_stacks + 1)
    elif source == 'LETHAL_TEMPO_STACK_LOSE':
        champion.active_buffs['Lethal Tempo']['stacks'] = max(0, current_stacks - 1)


LETHAL_TEMPO_HANDLERS = {
    'INITIALIZE_STATE': initialize_state,
    'ON_AUTO_ATTACK_HIT': on_auto_attack_hit,
    'STAT_PROVIDER': get_stats,
    'ON_STATE_CHANGE': on_state_change,
}
