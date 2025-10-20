from champions.base_champion import BaseChampion
from data.items import ITEM_DATA


class Evelynn(BaseChampion):
    def __init__(self, level=1, current_hp_percent=100):
        super().__init__(champion_name="evelynn", level=level, current_hp_percent=current_hp_percent)
        self.combo_started = False


        self.q_bonus_stacks = 0
        self.q_bonus_expires_at = 0.0


        self.w_shred_pending = False
        self.w_opening_combo = False
        self.q_block_until_time = 0.0
        self.w_shred_ready_time = 0.0
        self.w_shred_remove_event_id = None
        self.w_shred_amount = 0
        self.w_shred_duration = 0.0


        self.e_bonus_available = True
        self.has_sudden_impact = False
        self._stealth_damage_used = False

    def equip_runes(self, rune_name_list):
        super().equip_runes(rune_name_list)
        self.has_sudden_impact = any(rune == "Sudden Impact" for rune in (rune_name_list or []))
        self._stealth_damage_used = False

    def _maybe_apply_w_shred(self, simulation, current_time):
        if not self.w_shred_pending:
            return
        if current_time < self.w_shred_ready_time:
            return
        level_key = self._get_ability_level("W")
        level_data = self.ability_definitions["W"]["levels"][level_key]
        shred_percent = level_data["mr_shred"]
        target = simulation.target
        applied_amount = target.magic_resist * shred_percent
        if applied_amount <= 0:
            self.w_shred_pending = False
            return

        if self.w_shred_amount:
            target.magic_resist_shred = max(0.0, target.magic_resist_shred - self.w_shred_amount)

        target.magic_resist_shred += applied_amount
        self.w_shred_amount = applied_amount
        self.w_shred_duration = level_data["mr_shred_duration"]
        if self.w_shred_remove_event_id is not None:
            simulation._cancel_event(self.w_shred_remove_event_id)
        expire_time = current_time + self.w_shred_duration
        self.w_shred_remove_event_id = simulation._schedule_event(
            expire_time,
            {
                "type": "STATE_CHANGE",
                "source": "EVELYNN_REMOVE_W_SHRED",
                "target": target,
            },
        )
        print(
            f"    >>> Evelynn W charm applied (-{self.w_shred_amount:.1f} MR, {shred_percent:.1%}) at t={current_time:.2f}s <<<"
        )
        self.w_shred_pending = False

    def _consume_q_charge(self, simulation, current_time):
        if self.q_bonus_stacks <= 0:
            return
        if current_time > self.q_bonus_expires_at:
            self.q_bonus_stacks = 0
            return
        self.q_bonus_stacks -= 1
        simulation._schedule_event(current_time, {"type": "DAMAGE", "source": "Q_BONUS"})
        if self.q_bonus_stacks == 0:
            self.q_bonus_expires_at = 0.0

    def execute_ability(self, simulation, action, current_time):
        action_parts = action.split()
        ability_key = action_parts[0]
        modifier = action_parts[1] if len(action_parts) > 1 else None
        ability_def = self.ability_definitions[ability_key]
        cast_time = ability_def.get("cast_time", 0.0)
        completion_time = current_time + cast_time

        if ability_key == "Q":
            level_key = self._get_ability_level("Q")
            spike_interval = ability_def.get("spike_interval", 0.4)
            spike_count = ability_def.get("bonus_instance_count", 0)

            simulation._schedule_event(completion_time, {"type": "DAMAGE", "source": "Q_INITIAL"})
            for idx in range(spike_count):
                spike_time = completion_time + spike_interval * (idx + 1)
                simulation._schedule_event(spike_time, {"type": "DAMAGE", "source": "Q_SPIKE"})

            self.q_bonus_stacks = spike_count
            self.q_bonus_expires_at = completion_time + ability_def.get("bonus_instance_window", 0.0)

            required_spikes = 0
            if modifier:
                try:
                    required_spikes = int(modifier)
                except ValueError:
                    required_spikes = 0
            required_spikes = max(0, min(required_spikes, spike_count))
            if required_spikes > 0:
                self.q_block_until_time = completion_time + spike_interval * required_spikes
            else:
                self.q_block_until_time = 0.0

            simulation._schedule_event(completion_time, {"type": "ACTION_COMPLETE"})
        elif ability_key == "W":
            release_time = current_time if self.w_opening_combo else completion_time
            release_time = max(release_time, self.q_block_until_time)
            if not self.w_opening_combo:
                delay = ability_def.get("delayed_charm_time", 2.5)
                release_time = max(release_time, current_time + cast_time + delay)
            simulation._schedule_event(release_time, {"type": "ACTION_COMPLETE"})
            self.q_block_until_time = 0.0
            self.w_opening_combo = False
        else:
            if ability_key == "R":
                start_time = max(current_time, self.q_block_until_time)
                impact_time = start_time + cast_time
                self.q_block_until_time = 0.0
                simulation._schedule_event(impact_time, {"type": "DAMAGE", "source": ability_key})
                simulation._schedule_event(impact_time, {"type": "ACTION_COMPLETE"})
            else:
                super().execute_ability(simulation, ability_key, current_time)

    def on_ability_cast(self, simulation, event_data):
        time = event_data["time"]
        ability = event_data["ability"]
        ability_key = ability.split()[0]

        if ability_key == "R" and self.level >= 6 and self.has_sudden_impact and not self._stealth_damage_used:
            rune_state = self.active_buffs.get("Sudden Impact")
            if rune_state and rune_state.get("cooldown_until", 0) <= time:
                rune_state["is_active"] = True

        if ability_key == "W":
            is_first_action = not self.combo_started
            self.w_opening_combo = is_first_action
            if is_first_action:
                self.w_shred_ready_time = max(time, self.q_block_until_time)
            else:
                delay = self.ability_definitions["W"].get("delayed_charm_time", 2.5)
                self.w_shred_ready_time = max(time + delay, self.q_block_until_time)
            self.w_shred_pending = True
        else:
            self.w_opening_combo = False
            self._maybe_apply_w_shred(simulation, time)

        self.combo_started = True

    def on_auto_attack_hit(self, simulation, event_data):
        time = event_data["time"]
        self.combo_started = True
        self._maybe_apply_w_shred(simulation, time)

    def on_damage_dealt(self, simulation, event_data):
        source = event_data.get("source")
        if event_data.get("final_total", 0) <= 0:
            return

        if (
            self.level >= 6
            and self.has_sudden_impact
            and not self._stealth_damage_used
            and event_data.get("source") not in {"LICH_BANE_SPELLBLADE", "SHEEN_SPELLBLADE"}
        ):
            rune_state = self.active_buffs.get("Sudden Impact")
            if rune_state and rune_state.get("cooldown_until", 0) <= event_data["time"]:
                rune_state["is_active"] = True
                self._stealth_damage_used = True


        if source == "E":
            self._consume_spellblade_on_e(simulation, event_data)

        time = event_data["time"]
        if source not in {"Q_INITIAL", "Q_BONUS", "W"}:
            self._consume_q_charge(simulation, time)

    def _handle_passive_state_change(self, event):
        if event.get("source") == "EVELYNN_REMOVE_W_SHRED":
            target = event.get("target")
            if target is not None and self.w_shred_amount:
                target.magic_resist_shred = max(0.0, target.magic_resist_shred - self.w_shred_amount)
            self.w_shred_remove_event_id = None
            self.w_shred_amount = 0

    def _consume_spellblade_on_e(self, simulation, event_data):
        time = event_data["time"]
        stats_recalculated = False

        lich_state = self.active_buffs.get("Lich Bane")
        if lich_state and lich_state.get("is_active"):
            passive = ITEM_DATA["Lich Bane"]["passive"]
            base_ad = self.current_stats.get("attack_damage", 0)
            ap = self.current_stats.get("ap", 0)
            bonus_damage = base_ad * passive.get("base_ad_ratio", 0.0) + ap * passive.get("ap_ratio", 0.0)
            if bonus_damage > 0:
                simulation._schedule_event(
                    time,
                    {
                        "type": "DAMAGE",
                        "source": "LICH_BANE_SPELLBLADE",
                        "direct_damage": {"magic_raw": bonus_damage},
                        "parent_item": "Lich Bane",
                    },
                )
            lich_state["is_active"] = False
            lich_state["is_as_buff_active"] = False
            lich_state["cooldown_until"] = time + passive.get("cooldown", 1.5)
            stats_recalculated = True

        sheen_state = self.active_buffs.get("Sheen")
        if sheen_state and sheen_state.get("is_active"):
            passive = ITEM_DATA["Sheen"]["passive"]
            base_ad = self.current_stats.get("attack_damage", 0)
            bonus_damage = base_ad * passive.get("base_ad_ratio", 1.0)
            if bonus_damage > 0:
                simulation._schedule_event(
                    time,
                    {
                        "type": "DAMAGE",
                        "source": "SHEEN_SPELLBLADE",
                        "direct_damage": {"physical_raw": bonus_damage},
                        "parent_item": "Sheen",
                    },
                )
            sheen_state["is_active"] = False
            sheen_state["cooldown_until"] = time + passive.get("cooldown", 1.5) if passive.get("cooldown") else time + 1.5

        if stats_recalculated:
            self._calculate_current_stats()

    def calculate_damage(self, source, target, event=None):
        ap = self.current_stats.get("ap", 0)

        if source == "Q_INITIAL":
            level_key = self._get_ability_level("Q")
            data = self.ability_definitions["Q"]["levels"][level_key]
            return data["initial_damage"] + ap * data["initial_ap_ratio"]

        if source == "Q_SPIKE":
            level_key = self._get_ability_level("Q")
            data = self.ability_definitions["Q"]["levels"][level_key]
            return data["spike_damage"] + ap * data["spike_ap_ratio"]

        if source == "Q_BONUS":
            level_key = self._get_ability_level("Q")
            data = self.ability_definitions["Q"]["levels"][level_key]
            return data["bonus_onhit_damage"] + ap * data["bonus_onhit_ap_ratio"]

        if source == "E":
            level_key = self._get_ability_level("E")
            data = self.ability_definitions["E"]["levels"][level_key]
            if self.e_bonus_available:
                percent_component = data["bonus_percent_max_hp"] + ap * data["bonus_percent_ap_ratio"]
                self.e_bonus_available = False
                return data["bonus_damage"] + percent_component * target.max_hp
            percent_component = data["base_percent_max_hp"] + ap * data["base_percent_ap_ratio"]
            return data["base_damage"] + percent_component * target.max_hp

        if source == "R":
            level_key = self._get_ability_level("R")
            data = self.ability_definitions["R"]["levels"][level_key]
            base_damage = data["base_damage"] + ap * data["ap_ratio"]
            threshold = data.get("execute_threshold_percent", 0.3)
            if target.current_hp <= target.max_hp * threshold:
                return data.get("empowered_damage", base_damage) + ap * data.get("empowered_ap_ratio", data["ap_ratio"])
            return base_damage

        return super().calculate_damage(source, target, event)
