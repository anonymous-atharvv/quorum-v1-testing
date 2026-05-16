import sys

from app.intelligence.mock_ai import MockAI

EVAL_TESTS = [
    {"name": "has_consensus_areas", "fn": lambda o: len(o.consensus_areas) > 0},
    {"name": "has_tension_areas", "fn": lambda o: len(o.tension_areas) > 0},
    {"name": "has_facilitator_question", "fn": lambda o: len(o.facilitator_opening_question) > 0},
    {"name": "has_missing_sections", "fn": lambda o: len(o.missing_from_conversation) > 0},
    {"name": "has_watch_list", "fn": lambda o: len(o.watch_list) > 0},
    {
        "name": "scores_in_range",
        "fn": lambda o: (
            all(0 <= c.agreement_score <= 1 for c in o.consensus_areas)
            and all(0 <= t.tension_score <= 1 for t in o.tension_areas)
        ),
    },
]


async def evaluate():
    output = await MockAI.generate_tension_map([])

    passed = 0
    for test in EVAL_TESTS:
        try:
            if test["fn"](output):
                print(f"  PASS: {test['name']}")
                passed += 1
            else:
                print(f"  FAIL: {test['name']}")
        except Exception as e:
            print(f"  FAIL: {test['name']} ({e})")

    score = passed / len(EVAL_TESTS)
    print(f"\nScore: {score:.2f} ({passed}/{len(EVAL_TESTS)} passed)")
    return score


if __name__ == "__main__":
    import asyncio

    score = asyncio.run(evaluate())
    sys.exit(0 if score >= 0.85 else 1)
