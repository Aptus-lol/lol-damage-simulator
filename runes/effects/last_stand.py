
from data.runes import RUNE_DATA

def on_calculate_damage_amplifiers(simulation, amp_state):
    """If the champion is below 60% health, increase damage."""
    rune_name = 'Last Stand'
    rune_info = RUNE_DATA[rune_name]
    champion = simulation.champion

    health_percent = champion.current_hp / champion.current_stats['health']


    damage_amp = 0
    for threshold in rune_info['thresholds']:
        if health_percent <= threshold['max_health_percent']:
            damage_amp = threshold['damage_amp_percent']

    if damage_amp > 0:
        print(f"    >>> RUNE PROC: {rune_name} amp applied (Champion HP: {health_percent:.0%}) <<<")
        amp_state['multiplier'] *= (1 + damage_amp)

LAST_STAND_HANDLERS = {
    'ON_CALCULATE_DAMAGE_AMPLIFIERS': on_calculate_damage_amplifiers,
}
