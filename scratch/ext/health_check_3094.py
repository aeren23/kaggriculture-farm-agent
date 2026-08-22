import sys, os
sys.path.insert(0, os.path.abspath("."))
from kaggle_environments import make
from agent import telemetry

def check(seed):
    env = make("kaggriculture", configuration={"episodeSteps":720,"seed":seed,"townCenterSellInterval":24}, debug=False)
    env.run(["scratch/ext/decoded/main_3094.py", "starter"])
    m = telemetry.collect_episode_metrics(env, 0, "3094", "starter")
    print(f"seed={seed} final=${env.state[0].reward:,.0f} vs starter=${env.state[1].reward:,.0f} "
          f"plost={m.plants_lost_unwatered} alost={m.animals_lost_unfed} "
          f"idle={m.idle_turns} worst_turn_ms={m.turn_ms_percentile(100):.1f}")

for s in (1, 2, 3, 7000):
    check(s)
