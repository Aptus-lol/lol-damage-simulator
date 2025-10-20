

from data.items import ITEM_DATA

def initialize_state():
    """Returns the default state for Malignance."""
    return {'has_procced': False}

def on_ability_damage(simulation, event_data):
    """Activates the MR shred and burn effect of Malignance on Ultimate hit."""
    champion = simulation.champion
    item_state = champion.active_buffs['Malignance']

    if not event_data['source'].startswith('R') or item_state.get('has_procced', False):
        return

    target = simulation.target
    item_data = ITEM_DATA["Malignance"]["passive"]
    current_time = event_data['time']

    print(f"    >>> ITEM PROC: Malignance triggered by R at t={current_time:.2f}s <<<")

    item_state['has_procced'] = True


    target.magic_resist_shred = item_data['mr_shred']
    shred_duration = item_data['burn_duration']
    shred_end_time = round(current_time + shred_duration, 2)
    simulation._schedule_event(shred_end_time, {'type': 'REMOVE_MALIGNANCE_MR_SHRED'})


    total_ticks = int(item_data['burn_duration'] / item_data['burn_tick_interval'])
    for i in range(total_ticks):
        tick_time = round(current_time + (i * item_data['burn_tick_interval']), 2)
        simulation._schedule_event(tick_time, {'type': 'MALIGNANCE_BURN_TICK'})

def on_remove_mr_shred(simulation, event_data):
    """Removes the MR shred from the target."""
    current_time = event_data['time']
    print(f"    >>> Malignance MR shred wore off at t={current_time:.2f}s <<<")
    simulation.target.magic_resist_shred = 0

def on_burn_tick(simulation, event_data):
    """Schedules the damage event for a single Malignance burn tick."""
    simulation._schedule_event(event_data['time'], {'type': 'DAMAGE', 'source': 'MALIGNANCE_BURN', 'parent_item': "Malignance"})

def calculate_damage(champion, target, event):
    """Calculates the damage for a single tick of the Malignance burn."""
    item_data = ITEM_DATA["Malignance"]["passive"]
    ap = champion.current_stats.get('ap', 0)
    return item_data['burn_base_damage_per_tick'] + (ap * item_data['burn_ap_ratio_per_tick'])

MALIGNANCE_HANDLERS = {
    'INITIALIZE_STATE': initialize_state,
    'ON_DAMAGE_DEALT': on_ability_damage,
    'event_handlers': {
        'MALIGNANCE_BURN_TICK': on_burn_tick,
        'REMOVE_MALIGNANCE_MR_SHRED': on_remove_mr_shred,
    },
    'damage_calculators': {
        'MALIGNANCE_BURN': calculate_damage,
    }
}
