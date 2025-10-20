from data.items import ITEM_DATA


def initialize_state():
    """Returns the default state for Mejai's Soulstealer."""
    return {'stacks': 0}


def get_stats(champion):
    """Provides bonus stats based on current Mejai's stacks."""
    item_state = champion.active_buffs.get("Mejai's Soulstealer", {})
    stacks = item_state.get('stacks', 0)
    bonus_ap = max(0, stacks) * 5
    return {'ap': bonus_ap}


def configure_state(item_state, config):
    stacks = config.get('stacks')
    if stacks is not None:
        item_state['stacks'] = max(0, stacks)


MEJAIS_HANDLERS = {
    'INITIALIZE_STATE': initialize_state,
    'STAT_PROVIDER': get_stats,
    'CONFIGURE_STATE': configure_state,
}
