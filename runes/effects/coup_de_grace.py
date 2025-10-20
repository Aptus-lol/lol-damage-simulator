from data.runes import RUNE_DATA

def on_calculate_damage_amplifiers(simulation, amp_state):
    """If the target is below 40% health, increase damage by 8%."""
    rune_name = 'Coup de Grace'
    rune_info = RUNE_DATA[rune_name]
    target = simulation.target


    if target.current_hp <= (target.max_hp * rune_info['health_threshold_percent']):
        print(f"    >>> RUNE PROC: {rune_name} amp applied (Target HP: {target.current_hp / target.max_hp:.0%}) <<<")
        amp_value = 1 + rune_info['damage_amp_percent']
        amp_state['multiplier'] *= amp_value

COUP_DE_GRACE_HANDLERS = {
    'ON_CALCULATE_DAMAGE_AMPLIFIERS': on_calculate_damage_amplifiers,
}
