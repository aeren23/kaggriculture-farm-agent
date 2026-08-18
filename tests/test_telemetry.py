import pytest
from agent.telemetry import _count_plants_lost

def test_count_plants_lost_discriminates_thirst_vs_decay():
    # True thirst death: hour 23, unwatered=1, not watered today
    farm_before_thirst = {
        "tiles": [[{"kind": "PLANT", "crop": "WHEAT", "consecutive_unwatered": 1, "watered_today": False, "max_lifespan_step": 120}]]
    }
    farm_after_thirst = {
        "tiles": [[{"kind": "WEED"}]]
    }
    
    # Old age death: decayed, hour 10 (not day boundary) or hour 23 but watered
    farm_before_decay = {
        "tiles": [[{"kind": "PLANT", "crop": "STRAWBERRY", "consecutive_unwatered": 0, "watered_today": True, "max_lifespan_step": 60, "yield_units": 1}]]
    }
    farm_after_decay = {
        "tiles": [[{"kind": "WEED"}]]
    }
    
    # Run test against current implementation (which is broken and returns 0 for both)
    # The thirst one SHOULD return 1.
    assert _count_plants_lost(farm_before_thirst, farm_after_thirst, True) == 1, "Failed to count thirst death"
    assert _count_plants_lost(farm_before_decay, farm_after_decay, False) == 0, "Falsely counted decay death as thirst"
