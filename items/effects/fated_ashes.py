from data.items import ITEM_DATA

def initialize_state():
    """Returns the default state for Fated Ashes."""
    return {'is_active': False}

def on_ability_damage(simulation, event_data):
    """Activates or refreshes the Fated Ashes burn effect."""
    source = event_data['source']
    champion = simulation.champion
    base_source = source.split('_')[0]
    is_ability_damage = base_source in champion.ability_definitions and base_source != 'AA'
    if not is_ability_damage: return

    champion = simulation.champion
    item_state = champion.active_buffs['Fated Ashes']
    item_data = ITEM_DATA["Fated Ashes"]["passive"]
    current_time = event_data['time']
    is_first_application = not item_state['is_active']

    item_state['is_active'] = True
    new_end_time = round(current_time + item_data['burn']['refresh_duration'], 2)
    item_state['effect_end_time'] = new_end_time
    print(f"    >>> ITEM HOOK: Fated Ashes triggered by {source}, duration extended to t={new_end_time:.2f}s <<<")

    if is_first_application:
        burn_start_time = round(current_time + item_data['burn']['initial_delay'], 2)
        simulation._schedule_event(burn_start_time, {'type': 'FATED_ASHES_BURN_TICK'})

def on_burn_tick(simulation, event_data):
    """Handles the burn tick event for Fated Ashes."""
    current_time = event_data['time']
    champion = simulation.champion
    item_state = champion.active_buffs['Fated Ashes']

    if not item_state['is_active'] or current_time > item_state['effect_end_time']: return

    simulation._schedule_event(current_time, {'type': 'DAMAGE', 'source': 'FATED_ASHES_BURN', 'parent_item': "Fated Ashes"})

    burn_data = ITEM_DATA["Fated Ashes"]['passive']['burn']
    next_tick_time = round(current_time + burn_data['tick_interval'], 2)
    if next_tick_time <= item_state['effect_end_time']:
        simulation._schedule_event(next_tick_time, {'type': 'FATED_ASHES_BURN_TICK'})

def calculate_damage(champion, target, event):
    """Calculates the damage for a single Fated Ashes burn tick."""
    burn_data = ITEM_DATA["Fated Ashes"]["passive"]['burn']
    return burn_data['flat_damage_per_second'] / 2

FATED_ASHES_HANDLERS = {
    'INITIALIZE_STATE': initialize_state,
    'ON_DAMAGE_DEALT': on_ability_damage,
    'damage_calculators': {
        'FATED_ASHES_BURN': calculate_damage,
    },
    'event_handlers': {
        'FATED_ASHES_BURN_TICK': on_burn_tick,
    }
}
