import streamlit as st
import json
from pathlib import Path
import matplotlib.pyplot as plt

from champions.diana import Diana
from champions.fiddlesticks import Fiddlesticks
from champions.ekko import Ekko
from champions.evelynn import Evelynn
from engine.target import Target
from engine.simulation import Simulation

st.set_page_config(page_title="LOL Damage Simulator", layout="wide")


CHAMPION_CLASSES = {"Diana": Diana, "Evelynn": Evelynn, "Fiddlesticks": Fiddlesticks, "Ekko": Ekko}
ITEMS = json.loads(Path("data/items.json").read_text())
RUNES = json.loads(Path("data/runes.json").read_text())
ABILITIES = json.loads(Path("data/abilities.json").read_text())
CHAMPION_INFO = {
    "Evelynn": "For Eve you can use Q and then follow it with the number of Hate spikes you want for example Q 3,R. This will ensure that 3 hate spikes will be performed before R is cast. Pressing W at the start of a combo makes the charm instant while using W in the middle of a combo makes you wait 2.5 seconds where you cannot do anything.",
    "Fiddlesticks": "If you want your passive to Fear type the ability and follow it up with \"Fear\" for example R Fear,Q,W will make your Ult fear first giving your Q double damage. Using R at the start makes the R cast instant while using it inbetween will make it have a cast time."
}

ITEM_CONFIGURATION_FIELDS = {
    "Mejai's Soulstealer": {
        "stacks": {
            "label": "Mejai's Soulstealer Stacks",
            "min": 0,
            "max": 25,
            "default": 0,
        }
    }
}

RUNE_CONFIGURATION_FIELDS = {
    "Legend: Alacrity": {
        "stacks": {
            "label": "Legend: Alacrity Stacks",
            "min": 0,
            "max": RUNES["Legend: Alacrity"]["max_stacks"],
            "default": 0,
        }
    },
    "Legend: Haste": {
        "stacks": {
            "label": "Legend: Haste Stacks",
            "min": 0,
            "max": RUNES["Legend: Haste"]["max_stacks"],
            "default": 0,
        }
    },
    "Conqueror": {
        "stacks": {
            "label": "Conqueror Stacks",
            "min": 0,
            "max": RUNES["Conqueror"]["max_stacks"],
            "default": 0,
        }
    },
    "Lethal Tempo": {
        "stacks": {
            "label": "Lethal Tempo Stacks",
            "min": 0,
            "max": RUNES["Lethal Tempo"]["max_stacks"],
            "default": 0,
        }
    },
    "Dark Harvest": {
        "souls": {
            "label": "Dark Harvest Souls",
            "min": 0,
            "max": 200,
            "default": 0,
        }
    },
    "Gathering Storm": {
        "minutes": {
            "label": "Game Minutes Elapsed",
            "min": 0,
            "max": 60,
            "default": 0,
        }
    },
}


if "comparison_builds" not in st.session_state:
    st.session_state["comparison_builds"] = []
if "current_result" not in st.session_state:
    st.session_state["current_result"] = None
if "current_summary" not in st.session_state:
    st.session_state["current_summary"] = None
if "feedback" not in st.session_state:
    st.session_state["feedback"] = None
if "show_champion_info" not in st.session_state:
    st.session_state["show_champion_info"] = False


def _build_damage_timeline(damage_events, total_damage):
    cumulative = 0.0
    timeline = []
    for event in damage_events:
        delta = event.get("damage", 0)
        if delta <= 0:
            continue
        cumulative += delta
        timeline.append({"time": event["time"], "cumulative_damage": cumulative})
    if not timeline and total_damage > 0:
        timeline.append({"time": 0.0, "cumulative_damage": total_damage})
    return timeline


def run_simulation(
    champion_name,
    level,
    current_hp_percent,
    items,
    runes,
    ability_levels,
    action_sequence,
    duration,
    target_stats,
    item_configurations=None,
    rune_configurations=None,
):
    champion_cls = CHAMPION_CLASSES[champion_name]
    champion = champion_cls(level=level, current_hp_percent=current_hp_percent)
    champion.set_ability_levels(ability_levels)

    if items:
        champion.equip_build(items)
        for item_name, config in (item_configurations or {}).items():
            if config:
                champion.configure_item(item_name, config)
    if runes:
        champion.equip_runes(runes)
        for rune_name, config in (rune_configurations or {}).items():
            if config:
                champion.configure_rune(rune_name, config)
    champion._calculate_current_stats()

    target = Target(
        max_hp=target_stats["max_hp"],
        current_hp=target_stats["current_hp"],
        mr=target_stats["mr"],
        armor=target_stats["armor"],
    )

    sim = Simulation(champion, target)
    sim.run(action_sequence=action_sequence, total_duration=duration)

    damage_events = sim.damage_events
    return {
        "total_damage": sim.total_damage,
        "target_remaining_hp": target.current_hp,
        "damage_timeline": _build_damage_timeline(damage_events, sim.total_damage),
    }


def build_label(champion_name, items, runes, total_damage):
    return f"{champion_name} ({total_damage:.0f} dmg)"


def build_description(champion_name, items, runes, total_damage):
    items_text = ", ".join(items) if items else "No Items"
    runes_text = ", ".join(runes) if runes else "No Runes"
    return f"{champion_name} | Items: {items_text} | Runes: {runes_text} ({total_damage:.0f} dmg)"


def plot_series(series):
    fig, ax = plt.subplots(figsize=(10, 5))
    plotted = False

    for entry in series:
        timeline = entry["timeline"]
        if not timeline:
            continue
        times = [0.0] + [point["time"] for point in timeline]
        damage = [0.0] + [point["cumulative_damage"] for point in timeline]
        ax.plot(
            times,
            damage,
            marker="o",
            linewidth=2,
            markersize=4,
            label=entry["label"],
        )
        plotted = True

    ax.set_title("Damage Over Time Comparison")
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Total Damage")
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)
    ax.margins(x=0, y=0)
    ax.grid(True, which="both", linestyle="--", linewidth=0.5, alpha=0.4)
    if plotted:
        ax.legend(
            loc="upper center",
            bbox_to_anchor=(0.5, -0.15),
            ncol=1,
            frameon=False,
        )
        fig.tight_layout(rect=[0, 0.05, 1, 1])
    return fig, plotted


with st.sidebar:
    st.header("Configuration")
    champion_name = st.selectbox("Champion", list(CHAMPION_CLASSES.keys()))
    champion_key = champion_name.lower()
    champion_ability_data = ABILITIES[champion_key]
    has_champion_info = bool(CHAMPION_INFO.get(champion_name))
    if not has_champion_info:
        st.session_state["show_champion_info"] = False
    if st.button("Champion Info", use_container_width=True, key="open_champion_info"):
        if has_champion_info:
            st.session_state["show_champion_info"] = True
    champion_info_container = st.container()
    if st.session_state["show_champion_info"]:
        with champion_info_container:
            st.markdown(f"**{champion_name} Overview**")
            st.info(CHAMPION_INFO.get(champion_name, ""))
            if st.button("Hide Info", key="close_champion_info", use_container_width=True):
                st.session_state["show_champion_info"] = False
    else:
        champion_info_container.empty()

    level = st.slider("Champion Level", 1, 18, 13)
    items_selected = st.multiselect("Select Items", list(ITEMS.keys()))

    expanded_items = []
    multi_stackable = {"Amplifying Tome", "Glowing Mote", "Needlessly Large Rod", "Fiendish Codex"}
    for item_name in items_selected:
        if item_name in multi_stackable:
            quantity = st.number_input(
                f"{item_name} copies",
                min_value=1,
                max_value=6,
                value=1,
                step=1,
                key=f"qty_{item_name}",
            )
        else:
            quantity = 1
        expanded_items.extend([item_name] * quantity)

    runes_selected = st.multiselect("Select Runes", list(RUNES.keys()))
    expanded_runes = []
    multi_stackable_runes = {"9 Adaptive Force"}
    for rune_name in runes_selected:
        if rune_name in multi_stackable_runes:
            quantity = st.number_input(
                f"{rune_name} copies",
                min_value=1,
                max_value=6,
                value=1,
                step=1,
                key=f"rune_qty_{rune_name}",
            )
        else:
            quantity = 1
        expanded_runes.extend([rune_name] * quantity)

    if "Last Stand" in expanded_runes:
        current_hp_percent = st.slider("Champion Current HP (%)", 1, 100, 100, key="current_hp_percent_slider")
    else:
        current_hp_percent = 100

    item_configurations = {}
    configurable_items = [item for item in items_selected if item in ITEM_CONFIGURATION_FIELDS]
    if configurable_items:
        st.subheader("Item Configuration")
        for item_name in configurable_items:
            item_configurations[item_name] = {}
            for field, meta in ITEM_CONFIGURATION_FIELDS[item_name].items():
                widget_key = f"cfg_item_{item_name}_{field}"
                value = st.number_input(
                    meta["label"],
                    min_value=meta["min"],
                    max_value=meta["max"],
                    value=meta["default"],
                    step=1,
                    key=widget_key,
                )
                item_configurations[item_name][field] = int(value)

    rune_configurations = {}
    configurable_runes = [rune for rune in runes_selected if rune in RUNE_CONFIGURATION_FIELDS]
    if configurable_runes:
        st.subheader("Rune Configuration")
        for rune_name in configurable_runes:
            rune_configurations[rune_name] = {}
            for field, meta in RUNE_CONFIGURATION_FIELDS[rune_name].items():
                widget_key = f"cfg_rune_{rune_name}_{field}"
                value = st.number_input(
                    meta["label"],
                    min_value=meta["min"],
                    max_value=meta["max"],
                    value=meta["default"],
                    step=1,
                    key=widget_key,
                )
                rune_configurations[rune_name][field] = int(value)

    st.subheader("Ability Levels")
    q_max = len(champion_ability_data["Q"]["levels"])
    w_max = len(champion_ability_data["W"]["levels"])
    e_max = len(champion_ability_data["E"]["levels"])
    r_max = len(champion_ability_data["R"]["levels"])

    q_level = st.slider("Q Level", 1, q_max, q_max)
    w_level = st.slider("W Level", 1, w_max, w_max)
    e_level = st.slider("E Level", 1, e_max, e_max)
    r_level = st.slider("R Level", 1, r_max, r_max)

    st.subheader("Target Stats")
    target_max_hp = st.number_input("Target Max HP", min_value=1, max_value=100000, value=2300)
    target_current_hp = st.number_input(
        "Target Current HP", min_value=1, max_value=100000, value=2300
    )
    target_mr = st.number_input("Target Magic Resist", min_value=0, max_value=1000, value=40)
    target_armor = st.number_input("Target Armor", min_value=0, max_value=1000, value=60)

ability_levels = {"Q": q_level, "W": w_level, "E": e_level, "R": r_level}


st.title("LOL Damage Simulator")

action_sequence_input = st.text_input("Action Sequence", "AA,Q,E,W,R")
duration = st.number_input(
    "Simulation Duration (seconds)",
    min_value=0.25,
    max_value=120.0,
    value=20.0,
    step=0.25,
    format="%.2f",
)

col_simulate, col_add, col_clear = st.columns(3)
simulate_clicked = col_simulate.button("Simulate Current Build", use_container_width=True)
add_clicked = col_add.button("Add Build to Comparison", use_container_width=True)
clear_clicked = col_clear.button("Clear Comparison Data", use_container_width=True)

action_sequence = [step.strip() for step in action_sequence_input.split(",") if step.strip()]
target_stats = {
    "max_hp": target_max_hp,
    "current_hp": target_current_hp,
    "mr": target_mr,
    "armor": target_armor,
}


def perform_simulation():
    return run_simulation(
        champion_name,
        level,
        current_hp_percent,
        expanded_items,
        expanded_runes,
        ability_levels,
        action_sequence,
        duration,
        target_stats,
        item_configurations=item_configurations,
        rune_configurations=rune_configurations,
    )


if simulate_clicked:
    results = perform_simulation()
    label = build_label(champion_name, expanded_items, expanded_runes, results["total_damage"])
    description = build_description(champion_name, expanded_items, expanded_runes, results["total_damage"])
    entry = {
        "label": label,
        "timeline": results["damage_timeline"],
        "total_damage": results["total_damage"],
        "description": description,
    }
    st.session_state["current_result"] = entry
    st.session_state["current_summary"] = {
        "total_damage": results["total_damage"],
        "target_remaining_hp": results["target_remaining_hp"],
    }
    st.session_state["feedback"] = None

if add_clicked:
    results = perform_simulation()
    label = build_label(champion_name, expanded_items, expanded_runes, results["total_damage"])
    description = build_description(champion_name, expanded_items, expanded_runes, results["total_damage"])
    entry = {
        "label": label,
        "timeline": results["damage_timeline"],
        "total_damage": results["total_damage"],
        "description": description,
    }
    st.session_state["current_result"] = entry
    st.session_state["current_summary"] = {
        "total_damage": results["total_damage"],
        "target_remaining_hp": results["target_remaining_hp"],
    }
    if entry["timeline"]:
        st.session_state["comparison_builds"].append(entry)
        st.session_state["feedback"] = ("success", "Added build to comparison!")
    else:
        st.session_state["feedback"] = ("warning", "No damage dealt; build not added.")

if clear_clicked:
    st.session_state["comparison_builds"] = []
    st.session_state["feedback"] = ("info", "Comparison data cleared.")

feedback = st.session_state.get("feedback")
if feedback:
    message_type, message_text = feedback
    getattr(st, message_type)(message_text)

summary = st.session_state.get("current_summary")
if summary:
    c1, c2 = st.columns(2)
    c1.metric("Total Damage", f"{summary['total_damage']:.2f}")
    c2.metric("Target Remaining HP", f"{summary['target_remaining_hp']:.2f}")

st.subheader("Build Comparison Graphs")
series_to_plot = list(st.session_state["comparison_builds"])
current_result = st.session_state.get("current_result")
if current_result and current_result not in series_to_plot:
    series_to_plot.append(current_result)

if series_to_plot:
    fig, plotted = plot_series(series_to_plot)
    if plotted:
        st.pyplot(fig)
        plt.close(fig)
        descriptions = [entry.get("description") for entry in series_to_plot if entry.get("description")]
        if descriptions:
            st.markdown("**Build Details**")
            for text in descriptions:
                st.caption(text)
    else:
        st.write("No damage events to plot yet.")
else:
    st.write("Run a simulation to view damage graphs.")
