from data.items import ITEM_DATA

def initialize_state():
    """Returns the default state for Lich Bane."""
    return {'is_active': False, 'cooldown_until': 0.0, 'is_as_buff_active': False}

def on_ability_cast(simulation, event_data):
    """Grants the Spellblade buff if Lich Bane is not on cooldown."""
    lich_bane_state = simulation.champion.active_buffs.get('Lich Bane', {})
    current_time = event_data['time']

    if lich_bane_state.get('cooldown_until', 0) > current_time:
        return

    print(f"    >>> ITEM HOOK: Lich Bane triggered by {event_data['ability']} at t={current_time:.2f}s <<<")
    lich_bane_state['is_active'] = True


    lich_bane_state['is_as_buff_active'] = True
    simulation.champion._calculate_current_stats()


def on_auto_attack_hit(simulation, event_data):
    """Consumes the Lich Bane buff, adds damage, and puts it on cooldown."""
    lich_bane_state = simulation.champion.active_buffs.get('Lich Bane', {})

    if lich_bane_state.get('is_active'):
        print(f"    >>> ITEM PROC: Lich Bane Spellblade consumed at t={event_data['time']:.2f}s <<<")

        passive_data = ITEM_DATA['Lich Bane']['passive']

        base_ad = simulation.champion.current_stats['attack_damage']
        ap = simulation.champion.current_stats['ap']


        bonus_damage = (base_ad * passive_data['base_ad_ratio']) + (ap * passive_data['ap_ratio'])
        event_data['magic'] += bonus_damage


        lich_bane_state['is_active'] = False
        lich_bane_state['is_as_buff_active'] = False
        cooldown = passive_data.get('cooldown', 1.5)
        lich_bane_state['cooldown_until'] = event_data['time'] + cooldown
        print(f"    >>> Lich Bane is on cooldown until t={lich_bane_state['cooldown_until']:.2f}s <<<")


        simulation.champion._calculate_current_stats()

def get_stats(champion):
    """Provides a temporary Attack Speed buff if the passive is active."""
    lich_bane_state = champion.active_buffs.get('Lich Bane', {})
    if lich_bane_state.get('is_as_buff_active'):
        bonus_as = ITEM_DATA['Lich Bane']['passive']['bonus_as']
        return {'bonus_as': bonus_as}
    return {}

LICH_BANE_HANDLERS = {
    'INITIALIZE_STATE': initialize_state,
    'ON_ABILITY_CAST': on_ability_cast,
    'ON_AUTO_ATTACK_HIT': on_auto_attack_hit,
    'STAT_PROVIDER': get_stats,
}
