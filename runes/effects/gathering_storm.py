
from data.runes import RUNE_DATA

def initialize_state():
    """Returns the default state for Gathering Storm."""
    return {'minutes': 0}

def get_stats(champion):
    """Grants bonus stats based on game time."""
    rune_name = 'Gathering Storm'
    rune_info = RUNE_DATA[rune_name]
    state = champion.active_buffs.get(rune_name, {})
    minutes = state.get('minutes', 0)

    bonus_ap = 0
    bonus_ad = 0


    for threshold in rune_info['thresholds']:
        if minutes >= threshold['min_minutes']:
            bonus_ap = threshold['ap']
            bonus_ad = threshold['ad']

    if bonus_ap == 0 and bonus_ad == 0:
        return {}

    if champion.damage_type == "Magic":
        return {"ap": bonus_ap}
    else:
        return {"bonus_ad": bonus_ad}

GATHERING_STORM_HANDLERS = {
    'INITIALIZE_STATE': initialize_state,
    'STAT_PROVIDER': get_stats,
}
