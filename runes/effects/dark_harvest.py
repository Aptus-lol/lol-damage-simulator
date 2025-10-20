from data.runes import RUNE_DATA

def initialize_state():
    """Returns the default state for Dark Harvest."""
    return {'souls': 0}

def on_damage_dealt(simulation, event_data):
    """
    If the target is below 50% HP and Dark Harvest is not on cooldown,
    deal bonus adaptive damage.
    """
    rune_name = 'Dark Harvest'
    champion = simulation.champion
    target = simulation.target
    rune_info = RUNE_DATA[rune_name]


    if simulation.sim_state['rune_cooldowns'].get(rune_name, 0) > event_data['time']:
        return

    if target.current_hp > (target.max_hp * rune_info['health_threshold_percent']):
        return

    print(f"    >>> RUNE PROC: {rune_name} at t={event_data['time']:.2f}s <<<")


    souls = champion.active_buffs.get(rune_name, {}).get('souls', 0)


    bonus_ad = 0
    ap = champion.current_stats.get('ap', 0)

    raw_damage = (rune_info['base_damage'] +
                  (rune_info['damage_per_soul'] * souls) +
                  (bonus_ad * rune_info['bonus_ad_ratio']) +
                  (ap * rune_info['ap_ratio']))


    champion_damage_type = champion.damage_type
    payload_key = 'magic_raw' if champion_damage_type == "Magic" else 'physical_raw'
    simulation._schedule_event(
        event_data['time'],
        {
            'type': 'DAMAGE',
            'source': rune_name.upper(),
            'direct_damage': {payload_key: raw_damage},
        }
    )
    final_damage = simulation._get_mitigated_magic_damage(raw_damage) if champion_damage_type == "Magic" else simulation._get_mitigated_physical_damage(raw_damage)
    print(f"    - Rune Damage ({rune_name}): {final_damage:.2f} ({champion_damage_type})")


    cooldown = rune_info['cooldown']
    simulation.sim_state['rune_cooldowns'][rune_name] = event_data['time'] + cooldown


DARK_HARVEST_HANDLERS = {
    'INITIALIZE_STATE': initialize_state,
    'ON_DAMAGE_DEALT': on_damage_dealt,
}
