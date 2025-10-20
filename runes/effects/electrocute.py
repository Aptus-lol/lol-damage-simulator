
from data.runes import RUNE_DATA

def _calculate_raw_electrocute_damage(champion):
    """Calculates Electrocute's raw, pre-mitigation damage."""
    rune_info = RUNE_DATA['Electrocute']['damage']
    level_index = champion.level - 1

    base_damage = rune_info['base_by_level'][level_index]
    ad_stats = champion.base_stats_data.get('attack_damage', {})
    base_ad_at_level = ad_stats.get('base', 0)
    if 'growth' in ad_stats:
        g = ad_stats['growth']
        level_offset = champion.level - 1
        base_ad_at_level = base_ad_at_level + g * level_offset * (0.7025 + 0.0175 * level_offset)
    current_ad = champion.current_stats.get('attack_damage', 0)
    bonus_ad = max(0, current_ad - base_ad_at_level)
    ap = champion.current_stats.get('ap', 0)

    return base_damage + (bonus_ad * rune_info['bonus_ad_ratio']) + (ap * rune_info['ap_ratio'])

def on_damage(simulation, event_data):
    """When any damage is dealt, check if it's the 3rd unique hit to trigger Electrocute."""
    rune_name = 'Electrocute'
    state = simulation.sim_state

    rune_info = RUNE_DATA[rune_name]
    trigger_window = rune_info['trigger_window_seconds']
    last_hit_time = state['event_history'][-1]['time']


    recent_events = [e for e in state['event_history'] if last_hit_time - e['time'] <= trigger_window]



    valid_sources = {'AA', 'Q', 'W', 'E', 'R'}
    electrocute_events = []
    for e in recent_events:
        base_source = e['source'].split('_')[0]
        if base_source in valid_sources:
            electrocute_events.append(e)

    unique_sources = set()
    for e in electrocute_events:
        base_source = e['source'].split('_')[0]
        unique_sources.add(base_source)

    if len(unique_sources) >= 3:
        print(f"    >>> RUNE PROC: {rune_name} at t={event_data['time']:.2f}s <<<")

        raw_damage = _calculate_raw_electrocute_damage(simulation.champion)
        strike_time = event_data['time'] + 0.25

        simulation._schedule_event(
            strike_time,
            {
                'type': 'DAMAGE',
                'source': rune_name.upper(),
                'direct_damage': {'magic_raw': raw_damage},
            }
        )
        final_damage = simulation._get_mitigated_magic_damage(raw_damage)
        print(f"    - Rune Damage ({rune_name}) scheduled for t={strike_time:.2f}s: {final_damage:.2f}")


        state['event_history'] = []

ELECTROCUTE_HANDLERS = {
    'ON_DAMAGE_DEALT': on_damage,
}
