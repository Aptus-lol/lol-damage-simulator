from data.items import ITEM_DATA

def initialize_state():
    """Returns the default state for Haunting Guise."""
    return {'is_active': False, 'amp_level': 0}

def on_damage_dealt(simulation, event_data):
    """Activates or refreshes the Haunting Guise damage amp."""
    source = event_data['source']
    is_damaging_event = any(source.startswith(key) for key in ['Q', 'W', 'E', 'R', 'AA'])
    if not is_damaging_event: return

    champion = simulation.champion
    item_state = champion.active_buffs['Haunting Guise']
    item_data = ITEM_DATA["Haunting Guise"]["passive"]
    current_time = event_data['time']
    is_first_application = not item_state['is_active']

    item_state['is_active'] = True
    new_end_time = round(current_time + 3.0, 2)
    item_state['effect_end_time'] = new_end_time
    print(f"   >>> ITEM HOOK: Haunting Guise triggered by {source}, duration extended to t={new_end_time:.2f}s <<<")

    if is_first_application:
        item_state['amp_level'] = 0
        amp_start_time = round(current_time + item_data['agony']['amp_initial_delay'], 2)
        simulation._schedule_event(amp_start_time, {'type': 'HAUNTING_GUISE_AMP_TICK', 'level': 1})

def on_amp_tick(simulation, event_data):
    """Handles the damage amp tick for Haunting Guise."""
    current_time = event_data['time']
    champion = simulation.champion
    item_state = champion.active_buffs['Haunting Guise']

    if not item_state['is_active'] or current_time > item_state['effect_end_time']:
        item_state['amp_level'] = 0
        return

    current_level = event_data['level']
    item_state['amp_level'] = current_level
    print(f" {current_time:.2f}   >>> ITEM PROC: Haunting Guise amp increased to level {current_level} <<<")

    agony_data = ITEM_DATA["Haunting Guise"]["passive"]['agony']
    if current_level < len(agony_data['amp_values']):
        next_amp_time = round(current_time + agony_data['amp_tier_times'][0], 2)
        if next_amp_time <= item_state['effect_end_time']:
            simulation._schedule_event(next_amp_time, {'type': 'HAUNTING_GUISE_AMP_TICK', 'level': current_level + 1})

def on_calculate_damage_amplifiers(simulation, amp_state):
    """Applies the damage amplification from Haunting Guise."""
    item_state = simulation.champion.active_buffs['Haunting Guise']
    if item_state['is_active'] and item_state['amp_level'] > 0:
        amp_values = ITEM_DATA["Haunting Guise"]["passive"]['agony']['amp_values']
        amp_state['multiplier'] *= amp_values[item_state['amp_level'] - 1]

HAUNTING_GUISE_HANDLERS = {
    'INITIALIZE_STATE': initialize_state,
    'ON_DAMAGE_DEALT': on_damage_dealt,
    'ON_CALCULATE_DAMAGE_AMPLIFIERS': on_calculate_damage_amplifiers,
    'event_handlers': {
        'HAUNTING_GUISE_AMP_TICK': on_amp_tick,
    }
}