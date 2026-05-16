import sys

from app.intelligence.agents.survey_designer import SurveyDesignerAgent

EVAL_TESTS = [
    {"name": "minimum_questions", "fn": lambda o: len(o.questions) >= 4},
    {"name": "maximum_questions", "fn": lambda o: len(o.questions) <= 6},
    {
        "name": "has_concern_question",
        "fn": lambda o: any(
            "worried" in q.text.lower() or "concern" in q.text.lower() for q in o.questions
        ),
    },
    {
        "name": "has_falsifiability_question",
        "fn": lambda o: any(
            "change your mind" in q.text.lower() or "wrong" in q.text.lower() for q in o.questions
        ),
    },
    {
        "name": "confidence_on_opinion",
        "fn": lambda o: all(
            q.include_confidence_rating
            for q in o.questions
            if q.type in ("scale_1_10", "multiple_choice")
        ),
    },
    {"name": "has_design_rationale", "fn": lambda o: len(o.design_rationale) > 0},
    {"name": "has_watch_for", "fn": lambda o: len(o.watch_for) > 0},
]


async def evaluate():
    mock = SurveyDesignerAgent.__new__(SurveyDesignerAgent)
    mock.llm_client = None
    mock.max_retries = 2

    from app.intelligence.mock_ai import MockAI

    output = await MockAI.generate_survey("Test Meeting", "Description")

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
