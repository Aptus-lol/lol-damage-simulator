from data.runes import RUNE_DATA


def get_stats(champion):
    rune_info = RUNE_DATA['9 Adaptive Force']
    if champion.damage_type.lower() == 'magic':
        return {'ap': rune_info.get('ap', 0)}
    return {'bonus_ad': rune_info.get('ad', 0)}


ADAPTIVE_FORCE_HANDLERS = {
    'STAT_PROVIDER': get_stats,
}
