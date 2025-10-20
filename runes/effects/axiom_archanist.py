from data.runes import RUNE_DATA


def on_calculate_damage_amplifiers(simulation, amp_state):
    """Applies Axiom Archanist damage amplification to ultimate abilities."""
    rune_name = 'Axiom Archanist'
    ability_key = amp_state.get('ability_key')
    if ability_key != 'R':
        return

    rune_info = RUNE_DATA[rune_name]
    is_aoe = amp_state.get('is_aoe', False)
    amp_percent = rune_info['aoe_damage_amp_percent'] if is_aoe else rune_info['single_target_damage_amp_percent']

    if amp_percent <= 0:
        return

    mode_label = 'AoE' if is_aoe else 'Single-target'
    print(f"    >>> RUNE PROC: {rune_name} amp applied ({mode_label} ultimate) <<<")
    amp_state['multiplier'] *= (1 + amp_percent)


AXIOM_ARCHANIST_HANDLERS = {
    'ON_CALCULATE_DAMAGE_AMPLIFIERS': on_calculate_damage_amplifiers,
}
