from .effects.fated_ashes import FATED_ASHES_HANDLERS
from .effects.haunting_guise import HAUNTING_GUISE_HANDLERS
from .effects.liandrys_torment import LIANDRYS_HANDLERS
from .effects.lich_bane import LICH_BANE_HANDLERS
from .effects.malignance import MALIGNANCE_HANDLERS
from .effects.mejais_soulstealer import MEJAIS_HANDLERS
from .effects.nashors_tooth import NASHORS_TOOTH_HANDLERS
from .effects.riftmaker import RIFTMAKER_HANDLERS
from .effects.shadowflame import SHADOWFLAME_HANDLERS
from .effects.sheen import SHEEN_HANDLERS
from .effects.stormsurge import STORM_SURGE_HANDLERS

def merge_handlers(*handler_tuples):
    """
    Merges multiple item handler dictionaries into a single, comprehensive
    dictionary for the simulation engine.
    """
    final_handlers = {
        'damage_calculators': {},
        'event_handlers': {},
    }

    nested_keys = ['event_handlers', 'damage_calculators']

    for item_name, handler_dict in handler_tuples:
        item_specific_handlers = {}
        for key, value in handler_dict.items():
            if key in nested_keys:
                final_handlers[key].update(value)
            else:
                item_specific_handlers[key] = value

        if item_specific_handlers:
            final_handlers[item_name] = item_specific_handlers

    return final_handlers

ITEM_EFFECT_HANDLERS = merge_handlers(
    ("Fated Ashes", FATED_ASHES_HANDLERS),
    ("Haunting Guise", HAUNTING_GUISE_HANDLERS),
    ("Liandry's Torment", LIANDRYS_HANDLERS),
    ("Lich Bane", LICH_BANE_HANDLERS),
    ("Malignance", MALIGNANCE_HANDLERS),
    ("Mejai's Soulstealer", MEJAIS_HANDLERS),
    ("Nashor's Tooth", NASHORS_TOOTH_HANDLERS),
    ("Riftmaker", RIFTMAKER_HANDLERS),
    ("Shadowflame", SHADOWFLAME_HANDLERS),
    ("Sheen", SHEEN_HANDLERS),
    ("Stormsurge", STORM_SURGE_HANDLERS)
)