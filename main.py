
from champions.fiddlesticks import Fiddlesticks
from champions.diana import Diana
from engine.target import Target
from engine.simulation import Simulation

if __name__ == "__main__":

    champion = Fiddlesticks(level=18, current_hp_percent=100)
    champion.equip_build(["Hextech Rocketbelt","Liandry's Torment","Sorcerer's Shoes","Zhonya's Hourglass"])
    champion.equip_runes([""])
    champion.display_stats()
    target = Target(max_hp=2500, current_hp=2500, mr=70, armor=60)
    action_sequence = ['R','Q','W','AA']
    sim = Simulation(champion, target)
    sim.run(action_sequence=action_sequence, total_duration=4)




