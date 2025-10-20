from data.runes import RUNE_DATA

def initialize_state():
    """Returns the default state for Legend: Haste."""
    return {'stacks': 0}

def get_stats(champion):
    """
    Calculates the bonus ability haste from Legend: Haste based on its stacks.
    """
    rune_name = 'Legend: Haste'
    state = champion.active_buffs.get(rune_name, {})
    rune_info = RUNE_DATA[rune_name]

    stacks = min(state.get('stacks', 0), rune_info['max_stacks'])

    total_bonus_ah = rune_info['ah_per_stack'] * stacks

    return {"ability_haste": total_bonus_ah}

LEGEND_HASTE_HANDLERS = {
    'INITIALIZE_STATE': initialize_state,
    'STAT_PROVIDER': get_stats,
}