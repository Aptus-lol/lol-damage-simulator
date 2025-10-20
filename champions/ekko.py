
from champions.base_champion import BaseChampion


class Ekko(BaseChampion):
    def __init__(self, level=1, current_hp_percent=100):
        super().__init__(champion_name="ekko", level=level, current_hp_percent=current_hp_percent)
        self.z_drive_stacks = 0
        self.e_empowered_expires = 0.0
        self.e_empowered_ready = False
        self.passive_stack_cooldown_until = 0.0
        self.pending_passive_damage = {}

    def _trigger_passive(self, simulation, event_time):
        passive_def = self.ability_definitions["P"]
        base_damage = passive_def["base_damage_by_level"][self.level - 1]
        ap = self.current_stats.get("ap", 0)
        bonus_damage = base_damage + ap * passive_def.get("ap_ratio", 0)
        time_key = round(event_time, 4)
        self.pending_passive_damage[time_key] = self.pending_passive_damage.get(time_key, 0.0) + bonus_damage
        self.passive_stack_cooldown_until = event_time + 5.0
        simulation._schedule_event(
            event_time,
            {
                "type": "DAMAGE",
                "source": "EKKO_PASSIVE",
                "direct_damage": {"magic_raw": bonus_damage},
            },
        )

    def on_damage_dealt(self, simulation, event_data):
        source = event_data.get("source")
        if event_data.get("final_total", 0) <= 0:
            return
        if source == "EKKO_PASSIVE":
            time_key = round(event_data["time"], 4)
            self.pending_passive_damage.pop(time_key, None)
            return
        if source in {"EKKO_W_PASSIVE", "EKKO_E_EMPOWERED"}:
            return

        current_time = event_data["time"]

        if current_time >= self.passive_stack_cooldown_until and source in {"AA", "Q_OUT", "Q_RETURN", "R"}:
            self.z_drive_stacks += 1
            if self.z_drive_stacks >= 3:
                self.z_drive_stacks = 0
                self._trigger_passive(simulation, current_time)
        if source == "AA":
            self._maybe_trigger_w_passive(simulation, event_data)

    def execute_ability(self, simulation, action, current_time):
        ability_key = action.split()[0]
        ability_def = self.ability_definitions[ability_key]
        cast_time = ability_def.get("cast_time", 0.0)
        completion_time = current_time + cast_time

        if ability_key == "Q":
            level_key = self._get_ability_level("Q")
            outgoing_time = completion_time
            return_time = completion_time + ability_def.get("return_delay", 2.0)
            simulation._schedule_event(outgoing_time, {"type": "DAMAGE", "source": "Q_OUT"})
            simulation._schedule_event(return_time, {"type": "DAMAGE", "source": "Q_RETURN"})
            simulation._schedule_event(completion_time, {"type": "ACTION_COMPLETE"})
        elif ability_key == "E":
            self.e_empowered_ready = True
            self.e_empowered_expires = current_time + ability_def.get("empowered_window", 3.0)
            simulation._schedule_event(completion_time, {"type": "ACTION_COMPLETE"})
        elif ability_key == "R":
            simulation._schedule_event(completion_time, {"type": "DAMAGE", "source": "R"})
            simulation._schedule_event(completion_time, {"type": "ACTION_COMPLETE"})
        else:
            super().execute_ability(simulation, ability_key, current_time)

    def on_auto_attack_hit(self, simulation, event_data):
        target = simulation.target
        time = event_data["time"]


        if self.e_empowered_ready:
            if time <= self.e_empowered_expires:
                data = self.ability_definitions["E"]["levels"][self._get_ability_level("E")]
                ap = self.current_stats.get("ap", 0)
                bonus_damage = data["base_empowered_damage"] + ap * data["ap_ratio"]
                simulation._schedule_event(
                    time,
                    {
                        "type": "DAMAGE",
                        "source": "EKKO_E_EMPOWERED",
                        "direct_damage": {"magic_raw": bonus_damage},
                    },
                )
            self.e_empowered_ready = False



    def _maybe_trigger_w_passive(self, simulation, event_data):
        w_def = self.ability_definitions["W"]
        threshold = w_def["passive"]["threshold_percent"]
        target = simulation.target
        time = event_data["time"]

        if target.max_hp <= 0:
            return

        pre_event_hp = min(target.max_hp, target.current_hp + event_data.get("final_total", 0.0))

        magic_damage = event_data.get("final_magic", 0.0)
        true_damage = event_data.get("final_true", 0.0)

        time_key = round(time, 4)
        passive_raw = self.pending_passive_damage.get(time_key, 0.0)
        passive_final = simulation._get_mitigated_magic_damage(passive_raw) if passive_raw else 0.0

        future_hp = max(0.0, pre_event_hp - (magic_damage + true_damage + passive_final))

        if future_hp / target.max_hp > threshold:
            return

        level_key = self._get_ability_level("W")
        level_data = w_def["levels"][level_key]
        missing_hp = target.max_hp - future_hp
        ap = self.current_stats.get("ap", 0)
        bonus_percent = level_data["passive_missing_hp_percent"] + (ap * level_data["ap_ratio_per_ap"])
        bonus_damage = missing_hp * max(0.0, bonus_percent)
        if bonus_damage <= 0:
            return

        simulation._schedule_event(
            time,
            {
                "type": "DAMAGE",
                "source": "EKKO_W_PASSIVE",
                "direct_damage": {"magic_raw": bonus_damage},
            },
        )

    def calculate_damage(self, source, target, event=None):
        ap = self.current_stats.get("ap", 0)

        if source == "Q_OUT":
            q_data = self.ability_definitions["Q"]["levels"][self._get_ability_level("Q")]
            return q_data["outgoing_damage"] + ap * q_data["outgoing_ap_ratio"]

        if source == "Q_RETURN":
            q_data = self.ability_definitions["Q"]["levels"][self._get_ability_level("Q")]
            return q_data["return_damage"] + ap * q_data["return_ap_ratio"]

        if source == "R":
            r_data = self.ability_definitions["R"]["levels"][self._get_ability_level("R")]
            return r_data["base_damage"] + ap * r_data["ap_ratio"]

        return super().calculate_damage(source, target, event)
