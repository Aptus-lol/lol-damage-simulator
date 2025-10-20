from data.runes import RUNE_DATA

def initialize_state():
    """Returns the default state for Legend: Alacrity."""
    return {'stacks': 0}

def get_stats(champion):
    """
    Calculates the bonus attack speed from Legend: Alacrity based on its stacks.
    """
    rune_name = 'Legend: Alacrity'
    state = champion.active_buffs.get(rune_name, {})
    rune_info = RUNE_DATA[rune_name]

    stacks = min(state.get('stacks', 0), rune_info['max_stacks'])

    total_bonus_as = rune_info['base_as'] + (rune_info['as_per_stack'] * stacks)

    return {"bonus_as": total_bonus_as}

LEGEND_ALACRITY_HANDLERS = {
    'INITIALIZE_STATE': initialize_state,
    'STAT_PROVIDER': get_stats,
}