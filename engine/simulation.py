
import heapq
from runes.rune_effects import RUNE_EFFECT_HANDLERS
from items.item_effects import ITEM_EFFECT_HANDLERS
from data.items import ITEM_DATA

class Simulation:
    def __init__(self, champion, target):
        self.champion = champion
        self.target = target
        self.rune_handlers = RUNE_EFFECT_HANDLERS
        self.item_handlers = ITEM_EFFECT_HANDLERS
        self.damage_events = []

    def _get_mitigated_magic_damage(self, raw_damage):
        target_mr = self.target.magic_resist - self.target.magic_resist_shred
        percent_pen = self.champion.current_stats.get('percent_mpen', 0.0)
        mr_after_percent_pen = target_mr * (1 - percent_pen)
        flat_pen = self.champion.current_stats.get('flat_mpen', 0)
        effective_mr = mr_after_percent_pen - flat_pen
        effective_mr = max(0, effective_mr)
        mr_reduction = effective_mr / (100 + effective_mr)
        return raw_damage * (1 - mr_reduction)

    def _get_mitigated_physical_damage(self, raw_damage):
        armor = self.target.armor
        effective_armor = max(0, armor)
        armor_reduction = effective_armor / (100 + effective_armor)
        return raw_damage * (1 - armor_reduction)

    def run(self, action_sequence, total_duration):
        print(f"\n--- Running Real-Time Simulation for {self.champion.name.capitalize()} ---")
        self.target.reset()
        self.total_damage = 0.0
        self.damage_events = []

        self.event_queue = []
        self.event_counter = 0

        self.sim_state = {
            'cooldowns': {'Q': 0.0, 'W': 0.0, 'E': 0.0, 'R': 0.0},
            'auto_attack_timer': 0.0,
            'action_queue': list(action_sequence),
            'event_history': [],
            'rune_cooldowns': {},
            'is_busy': False,
            'cancelled_event_ids': set()
        }

        self._schedule_event(0.0, {'type': 'TRY_ACTION'})

        while self.event_queue and self.event_queue[0][0] <= total_duration:
            current_time, event_id, event = heapq.heappop(self.event_queue)

            if event_id in self.sim_state['cancelled_event_ids']:
                continue

            self._handle_event(current_time, event)

        print("-" * 25)
        print(f"Total Damage Dealt: {self.total_damage:.2f}")
        print(f"Target Remaining HP: {max(0, self.target.current_hp):.2f}")

    def _schedule_event(self, time, event):
        event_id = self.event_counter
        heapq.heappush(self.event_queue, (time, event_id, event))
        self.event_counter += 1
        return event_id

    def _cancel_event(self, event_id):
        if event_id is not None:
            self.sim_state['cancelled_event_ids'].add(event_id)

    def _dispatch_hook(self, hook_name, event_data):
        self.champion.handle_hook(hook_name, self, event_data)
        for item_name in self.champion.items:
            handler = self.item_handlers.get(item_name, {})
            if hook_name in handler:
                handler[hook_name](self, event_data)
        for rune_name in self.champion.runes:
            handler = self.rune_handlers.get(rune_name, {})
            if hook_name in handler:
                handler[hook_name](self, event_data)

    def _handle_event(self, current_time, event):
        event_type = event['type']
        event['time'] = current_time

        if event_type == 'TRY_ACTION':
            if self.sim_state['is_busy']: return
            if not self.sim_state['action_queue']:
                print(f"t={current_time:.2f}s: --- Action sequence finished ---")
                return

            action_string = self.sim_state['action_queue'][0]
            action_parts = action_string.split()
            priority_action = action_parts[0]
            action_modifier = action_parts[1] if len(action_parts) > 1 else None

            if priority_action in self.sim_state['cooldowns']:
                cooldown_ready_time = self.sim_state['cooldowns'].get(priority_action, 0)
                if cooldown_ready_time <= current_time:
                    self.sim_state['action_queue'].pop(0)

                    self._perform_ability(current_time, priority_action, action_modifier)
                elif self.sim_state['auto_attack_timer'] <= current_time:
                    self._perform_auto_attack(current_time)
                else:
                    next_available_time = min(cooldown_ready_time, self.sim_state['auto_attack_timer'])
                    self._schedule_event(next_available_time, {'type': 'TRY_ACTION'})
            elif priority_action == 'AA':
                if self.sim_state['auto_attack_timer'] <= current_time:
                    self.sim_state['action_queue'].pop(0)
                    self._perform_auto_attack(current_time)
                else:
                    self._schedule_event(self.sim_state['auto_attack_timer'], {'type': 'TRY_ACTION'})
        elif event_type == 'DAMAGE':
            self._apply_damage(current_time, event)
        elif event_type == 'ACTION_COMPLETE':
            self.sim_state['is_busy'] = False
            self._schedule_event(current_time, {'type': 'TRY_ACTION'})
        elif event_type == 'STATE_CHANGE':
            self.champion.handle_state_change(event)
        elif event_type == 'RESET_COOLDOWN':
            ability = event['ability']
            if ability in self.sim_state['cooldowns']:
                self.sim_state['cooldowns'][ability] = current_time
                print(f"    t={current_time:.2f}s: --- Cooldown for {ability} has been reset ---")
        else:
            handled = False
            item_event_handlers = self.item_handlers.get('event_handlers', {})
            if event_type in item_event_handlers:
                item_event_handlers[event_type](self, event)
                handled = True

            for rune_name in self.champion.runes:
                rune_handler = self.rune_handlers.get(rune_name, {})
                rune_event_handlers = rune_handler.get('event_handlers', {})
                if event_type in rune_event_handlers:
                    rune_event_handlers[event_type](self, event)
                    handled = True

            if not handled:
                pass

    def _apply_damage(self, current_time, event):
        source = event['source']
        base_source = source.split('_')[0]
        event_data = {'time': current_time, 'source': source, 'physical': 0, 'magic': 0, 'true': 0}
        source_def = None
        ability_key = None
        is_aoe = False

        direct_damage = event.get('direct_damage')

        if direct_damage:
            event_data['physical'] += direct_damage.get('physical', 0)
            event_data['magic'] += direct_damage.get('magic', 0)
            event_data['true'] += direct_damage.get('true', 0)
            event_data['physical'] += direct_damage.get('physical_raw', 0)
            event_data['magic'] += direct_damage.get('magic_raw', 0)
            event_data['true'] += direct_damage.get('true_raw', 0)
            if direct_damage.get('magic_raw'):
                source_def = {'damage_type': 'Magic'}
            if direct_damage.get('physical_raw'):
                source_def = {'damage_type': 'Physical'}
        elif source == 'AA':
            event_data['physical'] += self.champion.current_stats.get('attack_damage', 0)
        else:
            damage_calculators = self.item_handlers.get('damage_calculators', {})
            if source in damage_calculators:
                 raw_damage = damage_calculators[source](self.champion, self.target, event)
            else:
                raw_damage = self.champion.calculate_damage(source, self.target, event)

            if 'parent_item' in event:
                parent_item_name = event['parent_item']
                source_def = ITEM_DATA.get(parent_item_name, {}).get('passive')
            elif base_source in self.champion.ability_definitions:
                source_def = self.champion.ability_definitions.get(base_source)
                ability_key = base_source
                is_aoe = source_def.get('is_aoe', False)

            damage_type = source_def.get('damage_type', 'Magic').lower() if source_def else 'Magic'
            if damage_type in event_data:
                event_data[damage_type] += raw_damage

        if source == 'AA': self._dispatch_hook('ON_AUTO_ATTACK_HIT', event_data)

        amp_state = {
            'multiplier': 1.0,
            'physical_multiplier': 1.0,
            'magic_multiplier': 1.0,
            'true_multiplier': 1.0,
            'source': source,
            'base_source': base_source,
            'ability_key': ability_key,
            'is_aoe': is_aoe,
            'time': current_time,
            'physical_damage': event_data['physical'],
            'magic_damage': event_data['magic'],
            'true_damage': event_data['true'],
        }
        self._dispatch_hook('ON_CALCULATE_DAMAGE_AMPLIFIERS', amp_state)
        final_amp = amp_state['multiplier']

        final_phys_multiplier = final_amp * amp_state.get('physical_multiplier', 1.0)
        final_magic_multiplier = final_amp * amp_state.get('magic_multiplier', 1.0)
        final_true_multiplier = final_amp * amp_state.get('true_multiplier', 1.0)

        total_raw_phys = event_data['physical'] * final_phys_multiplier
        total_raw_magic = event_data['magic'] * final_magic_multiplier
        total_raw_true = event_data['true'] * final_true_multiplier

        final_phys = self._get_mitigated_physical_damage(total_raw_phys)
        final_magic = self._get_mitigated_magic_damage(total_raw_magic)
        final_true = total_raw_true
        total_damage = final_phys + final_magic + final_true

        if total_damage > 0:
            self.total_damage += total_damage
            self.target.current_hp = max(0.0, self.target.current_hp - total_damage)
            print(f"t={current_time:.2f}s: --- Event: {source} | Damage: {total_damage:.2f} (P:{final_phys:.1f}, M:{final_magic:.1f}, T:{final_true:.1f}) ---")
            self.damage_events.append({'time': current_time, 'damage': total_damage})

        event_data['final_physical'] = final_phys
        event_data['final_magic'] = final_magic
        event_data['final_true'] = final_true
        event_data['final_total'] = total_damage

        self.sim_state['event_history'].append(event_data)
        self._dispatch_hook('ON_DAMAGE_DEALT', event_data)

    def _perform_auto_attack(self, current_time):
        self._dispatch_hook('ON_AUTO_ATTACK_START', {'time': current_time})
        self.sim_state['is_busy'] = True
        windup = (1 / self.champion.current_stats["attack_speed"]) * self.champion.current_stats["attack_windup_percent"]
        self._schedule_event(current_time + windup, {'type': 'DAMAGE', 'source': 'AA'})
        recovery_time = 1 / self.champion.current_stats["attack_speed"]
        self.sim_state['auto_attack_timer'] = current_time + recovery_time
        self._schedule_event(current_time + windup, {'type': 'ACTION_COMPLETE'})

    def _perform_ability(self, current_time, action, modifier=None):
        self.sim_state['is_busy'] = True
        event_data = {
            'time': current_time,
            'ability': action,
            'modifier': modifier
        }
        self._dispatch_hook('ON_ABILITY_CAST', event_data)

        base_cooldown = self.champion.get_ability_cooldown(action)
        ability_haste = self.champion.current_stats.get('ability_haste', 0)
        final_cooldown = base_cooldown * (100 / (100 + ability_haste))

        self.sim_state['cooldowns'][action] = current_time + final_cooldown

        self.champion.execute_ability(self, f"{action} {modifier}" if modifier else action, current_time)
