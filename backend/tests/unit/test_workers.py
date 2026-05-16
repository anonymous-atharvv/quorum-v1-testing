class TestSurveyTasks:
    def test_generate_survey_questions_task(self):
        from app.workers.tasks.survey_tasks import generate_survey_questions_task

        result = generate_survey_questions_task("meeting-1")
        assert result["status"] == "completed"
        assert result["meeting_id"] == "meeting-1"

    def test_generate_tension_map_task(self):
        from app.workers.tasks.survey_tasks import generate_tension_map_task

        result = generate_tension_map_task("meeting-1")
        assert result["status"] == "completed"
        assert result["meeting_id"] == "meeting-1"


class TestIntelligenceTasks:
    def test_run_pattern_detection_task_callable(self):
        from app.workers.tasks.intelligence_tasks import run_pattern_detection_task

        assert callable(run_pattern_detection_task)

    def test_cleanup_expired_data_task_callable(self):
        from app.workers.tasks.intelligence_tasks import cleanup_expired_data_task

        assert callable(cleanup_expired_data_task)

    def test_run_outcome_check_in_task_callable(self):
        from app.workers.tasks.intelligence_tasks import run_outcome_check_in_task

        assert callable(run_outcome_check_in_task)
