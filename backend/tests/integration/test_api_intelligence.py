import pytest


class TestIntelligenceAPI:
    @pytest.mark.asyncio
    async def test_get_profile_empty(self, client, auth_headers):
        response = await client.get("/api/v1/intelligence/profile", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total_decisions_tracked"] == 0
        assert data["overall_accuracy_score"] is None

    @pytest.mark.asyncio
    async def test_get_profile_unauthorized(self, client):
        response = await client.get("/api/v1/intelligence/profile")
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_refresh_empty(self, client, auth_headers):
        response = await client.post("/api/v1/intelligence/refresh", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total_decisions_tracked"] == 0

    @pytest.mark.asyncio
    async def test_refresh_creates_profile(self, client, auth_headers):
        response = await client.post("/api/v1/intelligence/refresh", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "total_decisions_tracked" in data

    async def test_refresh_with_decisions(self, client, auth_headers, db_session, org, facilitator):
        from uuid import uuid4

        from app.models.models import Decision, DecisionOutcome

        decision = Decision(
            id=uuid4(),
            org_id=org.id,
            created_by=facilitator.id,
            title="Test Decision",
            description="desc",
            domain="eng",
        )
        db_session.add(decision)
        await db_session.flush()

        outcome = DecisionOutcome(
            decision_id=decision.id,
            recorded_by=facilitator.id,
            outcome_verdict="correct",
            prediction_accuracy_score=0.8,
            outcome_description="successful",
            check_in_period="30d",
        )
        db_session.add(outcome)
        await db_session.commit()

        response = await client.post("/api/v1/intelligence/refresh", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total_decisions_tracked"] >= 1
        assert data["overall_accuracy_score"] == 80.0

    @pytest.mark.asyncio
    async def test_refresh_unauthorized(self, client):
        response = await client.post("/api/v1/intelligence/refresh")
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_get_patterns_empty(self, client, auth_headers):
        response = await client.get("/api/v1/intelligence/patterns", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    @pytest.mark.asyncio
    async def test_get_patterns_with_data(self, client, auth_headers, db_session, org, facilitator):
        from uuid import uuid4

        from app.models.models import Decision, DecisionOutcome, GroupIntelligenceProfile

        decision = Decision(
            id=uuid4(),
            org_id=org.id,
            created_by=facilitator.id,
            title="Patterned Decision",
            description="desc",
            domain="eng",
        )
        db_session.add(decision)
        await db_session.flush()

        outcome = DecisionOutcome(
            decision_id=decision.id,
            recorded_by=facilitator.id,
            outcome_verdict="correct",
            prediction_accuracy_score=1.0,
            outcome_description="ok",
            check_in_period="30d",
        )
        db_session.add(outcome)
        await db_session.commit()

        await client.post("/api/v1/intelligence/refresh", headers=auth_headers)
        response = await client.get("/api/v1/intelligence/patterns", headers=auth_headers)
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_get_domain_intelligence(self, client, auth_headers):
        response = await client.get("/api/v1/intelligence/domain/product", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["domain"] == "product"
        assert "accuracy_score" in data

    @pytest.mark.asyncio
    async def test_get_calibration_empty(self, client, auth_headers):
        response = await client.get("/api/v1/intelligence/calibration", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "calibration_curve" in data
        assert "interpretation" in data

    @pytest.mark.asyncio
    async def test_get_calibration_with_data(self, client, auth_headers, db_session, org, facilitator):
        from uuid import uuid4

        from app.models.models import Decision, DecisionOutcome

        decision = Decision(
            id=uuid4(),
            org_id=org.id,
            created_by=facilitator.id,
            title="Cal Test",
            description="desc",
            domain="eng",
            team_confidence=0.85,
        )
        db_session.add(decision)
        await db_session.flush()

        outcome = DecisionOutcome(
            decision_id=decision.id,
            recorded_by=facilitator.id,
            outcome_verdict="correct",
            prediction_accuracy_score=0.7,
            outcome_description="ok",
            check_in_period="90d",
        )
        db_session.add(outcome)
        await db_session.commit()

        response = await client.get("/api/v1/intelligence/calibration", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data["calibration_curve"]) >= 1
        assert "overconfidence_index" in data
        assert "interpretation" in data
