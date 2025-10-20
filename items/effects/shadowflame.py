from data.items import ITEM_DATA

def on_calculate_damage_amplifiers(simulation, amp_state):
    """If target is below the health threshold, amplify damage."""
    target = simulation.target
    passive_data = ITEM_DATA["Shadowflame"]["passive"]
    if target.current_hp <= (target.max_hp * passive_data["amp_threshold_percent"]):
        if amp_state.get('magic_damage', 0.0) > 0:
            print(f"    >>> ITEM PROC: Shadowflame amp applied (Target HP: {target.current_hp / target.max_hp:.0%}) <<<")
            amp_state['magic_multiplier'] *= passive_data["amp_value"]

SHADOWFLAME_HANDLERS = {
    'ON_CALCULATE_DAMAGE_AMPLIFIERS': on_calculate_damage_amplifiers,
}
