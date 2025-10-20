
from data.items import ITEM_DATA

def initialize_state():
    """Returns the default state for Liandry's Torment."""
    return {
        'is_burn_active': False,
        'burn_effect_end_time': 0,
        'is_amp_active': False,
        'amp_effect_end_time': 0,
        'amp_level': 0
    }

def on_damage_dealt(simulation, event_data):
    """
    Activates Liandry's effects.
    - Burn is applied/refreshed by ABILITY damage.
    - Damage amplification is applied/refreshed by ANY champion damage.
    """
    source = event_data['source']
    champion = simulation.champion
    base_source = source.split('_')[0]
    ability_keys = champion.ability_definitions.keys()
    is_ability_damage = base_source in ability_keys and base_source != 'AA'
    is_any_damage_event = is_ability_damage or base_source == 'AA'


    if not is_any_damage_event:
        return

    liandry_state = champion.active_buffs["Liandry's Torment"]
    liandry_data = ITEM_DATA["Liandry's Torment"]["passive"]
    current_time = event_data['time']


    if is_ability_damage:
        is_first_burn_application = not liandry_state.get('is_burn_active', False)
        liandry_state['is_burn_active'] = True
        burn_end_time = round(current_time + liandry_data['burn']['refresh_duration'], 2)
        liandry_state['burn_effect_end_time'] = burn_end_time
        print(f"    >>> ITEM HOOK: Liandry's Burn triggered by {source}, duration extended to t={burn_end_time:.2f}s <<<")

        if is_first_burn_application:
            burn_start_time = round(current_time + liandry_data['burn']['initial_delay'], 2)
            simulation._schedule_event(burn_start_time, {'type': 'LIANDRYS_BURN_TICK'})

    is_first_amp_application = not liandry_state.get('is_amp_active', False)
    liandry_state['is_amp_active'] = True
    amp_end_time = round(current_time + 3.0, 2)
    liandry_state['amp_effect_end_time'] = amp_end_time
    print(f"    >>> ITEM HOOK: Liandry's Amp triggered by {source}, duration extended to t={amp_end_time:.2f}s <<<")

    if is_first_amp_application:
        liandry_state['amp_level'] = 0
        amp_start_time = round(current_time + liandry_data['agony']['amp_initial_delay'], 2)
        simulation._schedule_event(amp_start_time, {'type': 'LIANDRYS_AMP_TICK', 'level': 1})


def on_burn_tick(simulation, event_data):
    """Handles the burn tick event for Liandry's."""
    current_time = event_data['time']
    champion = simulation.champion
    liandry_state = champion.active_buffs["Liandry's Torment"]

    if not liandry_state.get('is_burn_active', False) or current_time > liandry_state.get('burn_effect_end_time', 0):
        return

    simulation._schedule_event(current_time, {'type': 'DAMAGE', 'source': 'LIANDRYS_BURN', 'parent_item': "Liandry's Torment"})

    burn_data = ITEM_DATA["Liandry's Torment"]['passive']['burn']
    next_tick_time = round(current_time + burn_data['tick_interval'], 2)
    if next_tick_time <= liandry_state.get('burn_effect_end_time', 0):
        simulation._schedule_event(next_tick_time, {'type': 'LIANDRYS_BURN_TICK'})

def on_amp_tick(simulation, event_data):
    """Handles the damage amp tick for Liandry's."""
    current_time = event_data['time']
    champion = simulation.champion
    liandry_state = champion.active_buffs["Liandry's Torment"]

    if not liandry_state.get('is_amp_active', False) or current_time > liandry_state.get('amp_effect_end_time', 0):
        liandry_state['amp_level'] = 0
        return

    current_level = event_data['level']
    liandry_state['amp_level'] = current_level
    print(f"  {current_time:.2f}  >>> ITEM PROC: Liandry's amp increased to level {current_level} <<<")

    agony_data = ITEM_DATA["Liandry's Torment"]["passive"]['agony']
    if current_level < len(agony_data['amp_values']):
        next_amp_time = round(current_time + agony_data['amp_tier_times'][0], 2)
        if next_amp_time <= liandry_state.get('amp_effect_end_time', 0):
            simulation._schedule_event(next_amp_time, {'type': 'LIANDRYS_AMP_TICK', 'level': current_level + 1})

def on_calculate_damage_amplifiers(simulation, amp_state):
    """Applies the damage amplification from Liandry's."""
    liandry_state = simulation.champion.active_buffs["Liandry's Torment"]
    if liandry_state.get('is_amp_active', False) and liandry_state.get('amp_level', 0) > 0:
        amp_values = ITEM_DATA["Liandry's Torment"]["passive"]['agony']['amp_values']
        amp_state['multiplier'] *= amp_values[liandry_state['amp_level'] - 1]

def calculate_damage(champion, target, event):
    """Calculates the damage for a single Liandry's burn tick."""
    burn_data = ITEM_DATA["Liandry's Torment"]["passive"]['burn']
    return target.max_hp * burn_data['percent_max_hp']

LIANDRYS_HANDLERS = {
    'INITIALIZE_STATE': initialize_state,
    'ON_DAMAGE_DEALT': on_damage_dealt,
    'ON_CALCULATE_DAMAGE_AMPLIFIERS': on_calculate_damage_amplifiers,
    'damage_calculators': {
        'LIANDRYS_BURN': calculate_damage,
    },
    'event_handlers': {
        'LIANDRYS_BURN_TICK': on_burn_tick,
        'LIANDRYS_AMP_TICK': on_amp_tick,
    }
}
