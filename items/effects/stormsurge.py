from data.items import ITEM_DATA

def initialize_state():
    """Returns the default state for Stormsurge."""
    return {'damage_history': [], 'is_pending': False, 'has_procced': False}

def on_damage_dealt(simulation, event_data):
    """
    Tracks recent damage. If it exceeds the threshold within the time window,
    it triggers the Squall passive. This effect can only happen once.
    """
    item_state = simulation.champion.active_buffs.get('Stormsurge', {})


    if item_state.get('has_procced', False) or item_state.get('is_pending', False):
        return

    if 'damage_history' not in item_state:
        item_state['damage_history'] = []

    passive_data = ITEM_DATA["Stormsurge"]["passive"]
    current_time = event_data['time']
    damage_window = passive_data["damage_window"]


    damage_this_event = event_data.get('physical', 0) + event_data.get('magic', 0) + event_data.get('true', 0)
    item_state['damage_history'].append({'time': current_time, 'damage': damage_this_event})


    item_state['damage_history'] = [
        d for d in item_state['damage_history'] if current_time - d['time'] <= damage_window
    ]


    total_recent_damage = sum(d['damage'] for d in item_state['damage_history'])


    threshold = simulation.target.max_hp * passive_data["trigger_threshold_percent"]

    if total_recent_damage >= threshold:
        print(f"    >>> ITEM PROC: Stormsurge threshold met. Squall is active! <<<")
        item_state['is_pending'] = True
        item_state['has_procced'] = True


        strike_time = current_time + passive_data['lightning_delay']
        simulation._schedule_event(strike_time, {'type': 'STORM_SURGE_STRIKE'})


def on_lightning_strike(simulation, event_data):
    """Schedules the damage event for the lightning strike."""
    simulation._schedule_event(event_data['time'], {'type': 'DAMAGE', 'source': 'STORM_SURGE_STRIKE', 'parent_item': "Stormsurge"})


    item_state = simulation.champion.active_buffs.get('Stormsurge', {})
    item_state['is_pending'] = False


def calculate_damage(champion, target, event):
    """Calculates the damage for the Stormsurge lightning strike."""
    passive_data = ITEM_DATA["Stormsurge"]["passive"]
    ap = champion.current_stats.get('ap', 0)
    return passive_data['base_damage'] + (ap * passive_data['ap_ratio'])

STORM_SURGE_HANDLERS = {
    'INITIALIZE_STATE': initialize_state,
    'ON_DAMAGE_DEALT': on_damage_dealt,
    'damage_calculators': {
        'STORM_SURGE_STRIKE': calculate_damage,
    },
    'event_handlers': {
        'STORM_SURGE_STRIKE': on_lightning_strike,
    }
}
