
class Target:
    """Represents the entity being attacked."""
    def __init__(self, max_hp=2000, current_hp=None, armor=100, mr=100):
        self.max_hp = max_hp


        if current_hp is None:
            self.current_hp = self.max_hp
        else:

            self.current_hp = min(current_hp, self.max_hp)

        self.initial_hp = self.current_hp
        self.armor = armor
        self.magic_resist = mr
        self.magic_resist_shred = 0
        self.active_debuffs = set()

    def reset(self):
        """Resets the target's current HP to its initial value for the test."""
        self.current_hp = self.initial_hp
        self.magic_resist_shred = 0
        self.active_debuffs = set()
