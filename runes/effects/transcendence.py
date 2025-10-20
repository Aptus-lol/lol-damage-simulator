from data.runes import RUNE_DATA

def get_stats(champion):
    """
    Grants bonus Ability Haste at levels 5 and 8.

    """
    rune_name = 'Transcendence'
    rune_info = RUNE_DATA[rune_name]
    level = champion.level
    bonus_ah = 0

    for level_milestone, ah_gain in rune_info['level_thresholds'].items():
        if level >= int(level_milestone):
            bonus_ah += ah_gain

    return {"ability_haste": bonus_ah}

TRANSCENDENCE_HANDLERS = {
    'STAT_PROVIDER': get_stats,
}