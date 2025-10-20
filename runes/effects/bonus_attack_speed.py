from data.runes import RUNE_DATA


def get_stats(champion):
    """Provides a flat bonus attack speed percentage."""
    rune_info = RUNE_DATA['10% bonus attack speed']
    return {'bonus_as': rune_info.get('bonus_as_percent', 0)}


BONUS_ATTACK_SPEED_HANDLERS = {
    'STAT_PROVIDER': get_stats,
}
