from data.runes import RUNE_DATA


def get_stats(champion):
    rune_info = RUNE_DATA['Triple Tonic']
    if champion.damage_type.lower() == 'magic':
        return {'ap': rune_info['bonus_ap']}
    return {'bonus_ad': rune_info['bonus_ad']}


TRIPLE_TONIC_HANDLERS = {
    'STAT_PROVIDER': get_stats,
}
