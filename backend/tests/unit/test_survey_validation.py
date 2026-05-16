import pytest
from pydantic import ValidationError

from app.schemas.schemas import (
    SurveyDesignerOutput,
    SurveyQuestion,
    SurveyResponseItem,
    SurveySubmit,
)


class TestSurveySchemas:
    def test_valid_survey_output(self):
        output = SurveyDesignerOutput(
            questions=[
                SurveyQuestion(
                    id="q1",
                    text="How confident are you?",
                    type="scale_1_10",
                    include_confidence_rating=True,
                ),
                SurveyQuestion(
                    id="q2",
                    text="What are your concerns?",
                    type="open_text",
                    include_confidence_rating=False,
                ),
                SurveyQuestion(
                    id="q3",
                    text="What worries you?",
                    type="open_text",
                    include_confidence_rating=False,
                ),
                SurveyQuestion(
                    id="q4",
                    text="Would you change your mind?",
                    type="open_text",
                    include_confidence_rating=False,
                ),
            ],
            design_rationale="Testing",
            watch_for=["Item 1"],
        )
        assert len(output.questions) >= 4

    def test_question_types_validated(self):
        with pytest.raises(ValidationError):
            SurveyQuestion(
                id="q1",
                text="Test",
                type="invalid_type",
                include_confidence_rating=False,
            )

    def test_submit_with_empty_responses(self):
        submit = SurveySubmit(
            token="token123",
            responses=[],
        )
        assert len(submit.responses) == 0

    def test_confidence_rating_range(self):
        with pytest.raises(ValidationError):
            SurveyResponseItem(
                question_id="q1",
                answer=8,
                confidence=15,
            )

    def test_confidence_rating_min(self):
        with pytest.raises(ValidationError):
            SurveyResponseItem(
                question_id="q1",
                answer=8,
                confidence=0,
            )

    def test_valid_response_item(self):
        item = SurveyResponseItem(
            question_id="q1",
            answer=8,
            confidence=5,
        )
        assert item.question_id == "q1"
        assert item.answer == 8
        assert item.confidence == 5

    def test_response_item_optional_confidence(self):
        item = SurveyResponseItem(
            question_id="q1",
            answer="Some text",
        )
        assert item.confidence is None
