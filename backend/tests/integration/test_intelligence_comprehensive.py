"""Comprehensive test for intelligence router endpoints."""
import uuid

import pytest


class TestIntelligenceRouter:
    @pytest.mark.asyncio
    async def test_all_intelligence_endpoints(self, client, auth_headers, db_session, org, facilitator):
        from app.models.models import Decision, DecisionOutcome

        for confidence, verdict, score in [
            (0.95, "correct", 1.0),
            (0.80, "partially_correct", 0.5),
            (0.60, "incorrect", 0.0),
            (0.92, "correct", 1.0),
            (0.70, "partially_correct", 0.5),
        ]:
            d = Decision(
                id=uuid.uuid4(),
                org_id=org.id,
                created_by=facilitator.id,
                title=f"Test Decision {uuid.uuid4().hex[:6]}",
                description="integration test",
                domain="product",
                team_confidence=confidence,
            )
            db_session.add(d)
            await db_session.flush()
            o = DecisionOutcome(
                decision_id=d.id,
                recorded_by=facilitator.id,
                check_in_period="30d",
                outcome_verdict=verdict,
                outcome_description="test",
                prediction_accuracy_score=score,
            )
            db_session.add(o)
        await db_session.commit()

        resp = await client.post("/api/v1/intelligence/refresh", headers=auth_headers)
        assert resp.status_code == 200
        refresh_data = resp.json()
        assert refresh_data["total_decisions_tracked"] >= 5

        resp = await client.get("/api/v1/intelligence/profile", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["total_decisions_tracked"] >= 5

        resp = await client.get("/api/v1/intelligence/patterns", headers=auth_headers)
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

        resp = await client.get("/api/v1/intelligence/domain/product", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["domain"] == "product"

        resp = await client.get("/api/v1/intelligence/calibration", headers=auth_headers)
        assert resp.status_code == 200
        cal = resp.json()
        assert len(cal["calibration_curve"]) >= 1
