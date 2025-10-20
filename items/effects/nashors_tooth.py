from data.items import ITEM_DATA

def on_auto_attack_hit(simulation, event_data):
    """Adds bonus on-hit magic damage to an auto-attack."""
    ap = simulation.champion.current_stats['ap']
    passive_data = ITEM_DATA["Nashor's Tooth"]["passive"]["on_hit"]
    bonus_damage = passive_data['base_damage'] + (ap * passive_data['ap_ratio'])
    event_data['magic'] += bonus_damage

NASHORS_TOOTH_HANDLERS = {
    'ON_AUTO_ATTACK_HIT': on_auto_attack_hit,
}