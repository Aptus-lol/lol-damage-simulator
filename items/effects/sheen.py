def initialize_state():
    """Returns the default state for Sheen."""
    return {'is_active': False, 'cooldown_until': 0.0}

def on_ability_cast(simulation, event_data):
    """Grants the 'Spellblade' buff after an ability is used, if not on cooldown."""
    sheen_state = simulation.champion.active_buffs.get('Sheen', {})
    current_time = event_data['time']


    if sheen_state.get('cooldown_until', 0) > current_time:
        return

    print(f"    >>> ITEM HOOK: Sheen triggered by {event_data['ability']} at t={current_time:.2f}s <<<")
    sheen_state['is_active'] = True

def on_auto_attack_hit(simulation, event_data):
    """Consumes Spellblade buff and puts Sheen on cooldown."""
    sheen_state = simulation.champion.active_buffs.get('Sheen', {})
    if sheen_state.get('is_active'):
        print(f"    >>> ITEM PROC: Sheen Spellblade consumed at t={event_data['time']:.2f}s <<<")
        bonus_damage = simulation.champion.current_stats['attack_damage']
        event_data['physical'] += bonus_damage
        sheen_state['is_active'] = False


        cooldown = 1.5
        sheen_state['cooldown_until'] = event_data['time'] + cooldown
        print(f"    >>> Sheen is on cooldown until t={sheen_state['cooldown_until']:.2f}s <<<")

SHEEN_HANDLERS = {
    'INITIALIZE_STATE': initialize_state,
    'ON_ABILITY_CAST': on_ability_cast,
    'ON_AUTO_ATTACK_HIT': on_auto_attack_hit,
}
