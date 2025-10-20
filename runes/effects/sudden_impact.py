
from data.runes import RUNE_DATA

def initialize_state():
    """Returns the default state for Sudden Impact."""
    return {'is_active': False, 'cooldown_until': 0}

def on_ability_cast(simulation, event_data):
    """Activates the Sudden Impact buff if the ability is a dash."""
    rune_name = 'Sudden Impact'
    state = simulation.champion.active_buffs.get(rune_name, {})


    if state.get('cooldown_until', 0) > event_data['time']:
        return

    ability_key = event_data['ability']
    ability_def = simulation.champion.ability_definitions.get(ability_key, {})

    if ability_def.get('is_dash', False):
        print(f"    >>> RUNE HOOK: {rune_name} activated by a dash at t={event_data['time']:.2f}s <<<")
        state['is_active'] = True

def on_damage_dealt(simulation, event_data):
    """If the buff is active, deal bonus true damage and put the rune on cooldown."""
    rune_name = 'Sudden Impact'
    rune_info = RUNE_DATA[rune_name]
    state = simulation.champion.active_buffs.get(rune_name, {})

    if state.get('is_active', False):
        level = simulation.champion.level
        true_damage = rune_info['base_true_damage'] + (rune_info['true_damage_growth'] * (level - 1))


        simulation._schedule_event(
            event_data['time'],
            {
                'type': 'DAMAGE',
                'source': rune_name.upper(),
                'direct_damage': {'true_raw': true_damage},
            }
        )
        print(f"    >>> RUNE PROC: {rune_name} dealt {true_damage:.2f} true damage <<<")


        state['is_active'] = False
        state['cooldown_until'] = event_data['time'] + rune_info['cooldown']

SUDDEN_IMPACT_HANDLERS = {
    'INITIALIZE_STATE': initialize_state,
    'ON_ABILITY_CAST': on_ability_cast,
    'ON_DAMAGE_DEALT': on_damage_dealt,
}
