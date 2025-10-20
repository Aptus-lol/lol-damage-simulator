
from data.runes import RUNE_DATA

def get_stats(champion):
    """Grants bonus stats if the champion is above 70% health."""
    rune_name = 'Absolute Focus'
    rune_info = RUNE_DATA[rune_name]
    level = champion.level
    if champion.damage_type == "Magic":
        bonus_ap = rune_info['base_ap'] + (rune_info['ap_growth'] * (level - 1))
        return {"ap": bonus_ap}
    else:
        bonus_ad = rune_info['base_ad'] + (rune_info['ad_growth'] * (level - 1))
        return {"bonus_ad": bonus_ad}

ABSOLUTE_FOCUS_HANDLERS = {
    'STAT_PROVIDER': get_stats,
}
