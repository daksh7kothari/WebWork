# The pinned constraint kind table from AGENT_0_CONTRACT.md. The LLM may only
# emit these kinds; params outside the listed set are rejected in validation.

KIND_SCHEMAS = {
    "no_clash_room": {"hard_only": True, "params": {}},
    "no_clash_faculty": {"hard_only": True, "params": {}},
    "no_clash_section": {"hard_only": True, "params": {}},
    "room_capacity": {"hard_only": True, "params": {}},
    "room_kind": {"hard_only": True, "params": {}},
    "lab_block": {"hard_only": True, "params": {}},
    "faculty_unavailable": {
        "hard_only": True,
        "params": {"faculty_id": str, "slots": list},
    },
    "lunch_break": {
        "hard_only": False,
        "default_weight": 40,
        "params": {"period": int},
    },
    "max_consecutive": {
        "hard_only": False,
        "default_weight": 25,
        "params": {"limit": int},
    },
    "compact_section": {"hard_only": False, "default_weight": 15, "params": {}},
    "faculty_preference": {
        "hard_only": False,
        "default_weight": 10,
        "params": {"faculty_id": str, "prefer": str},
    },
    "no_late_labs": {
        "hard_only": False,
        "default_weight": 20,
        "params": {"after_period": int},
    },
}

KIND_TABLE_TEXT = """\
no_clash_room (hard, params: none) - one class per room per slot
no_clash_faculty (hard, params: none) - a faculty member can't be in two places
no_clash_section (hard, params: none) - a section can't have two classes at once
room_capacity (hard, params: none) - room capacity >= section strength
room_kind (hard, params: none) - lab courses need lab rooms
lab_block (hard, params: none) - labs occupy 2 consecutive periods
faculty_unavailable (hard, params: faculty_id, slots: [[day,period],...]) - faculty can't teach at these exact slots
lunch_break (soft, default weight 40, params: period, default 4) - keep that period free
max_consecutive (soft, default weight 25, params: limit, default 3) - no faculty teaches more than limit periods in a row
compact_section (soft, default weight 15, params: none) - minimise idle gaps in a section's day
faculty_preference (soft, default weight 10, params: faculty_id, prefer: "morning"|"afternoon")
no_late_labs (soft, default weight 20, params: after_period, default 5) - don't schedule labs after this period
"""
