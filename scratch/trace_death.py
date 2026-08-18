import sys
import os
sys.path.append(os.getcwd())

from kaggle_environments import make
from agent.telemetry import EpisodeMetrics
from docs.research.sim_strawberry_portfolio import CANDIDATES
from agent.routing import route_turn, RouterState, default_intent
from agent.state import parse_observation
from agent import actions

def run_all():
    intent = CANDIDATES[4].decide # S15 no carrot
    for seed in range(1, 9):
        env = make("kaggriculture", configuration={"randomSeed": seed, "episodeSteps": 720})
        metrics = EpisodeMetrics("test", "random", 0)
        router = RouterState()
        
        def agent_fn(obs, conf):
            nonlocal router
            parsed = parse_observation(obs)
            current_intent = intent(parsed)
            act, router = route_turn(parsed, current_intent, metrics, router)
            return act

        env.run([agent_fn, agent_fn])
        print(f"Seed {seed}: Plants lost: {metrics.plants_lost_unwatered}")

if __name__ == "__main__":
    run_all()
