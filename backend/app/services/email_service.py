import logging
from datetime import datetime
from typing import Literal

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class EmailService:
    def __init__(self):
        self._sendgrid = None
        self._initialized = False

    async def _ensure_initialized(self):
        if self._initialized:
            return
        if settings.SENDGRID_API_KEY:
            try:
                import sendgrid

                self._sendgrid = sendgrid.SendGridAPIClient(api_key=settings.SENDGRID_API_KEY)
                self._initialized = True
            except Exception as e:
                logger.warning("SendGrid initialization failed, falling back to logging: %s", e)
        else:
            logger.info("No SENDGRID_API_KEY configured, emails will be logged only")

    async def send_survey_invitation(
        self,
        to_email: str,
        meeting_title: str,
        facilitator_name: str,
        survey_url: str,
        deadline: datetime,
    ) -> bool:
        await self._ensure_initialized()
        if self._sendgrid is None:
            logger.info(
                "[EMAIL] Survey invitation to %s for '%s' (deadline: %s, url: %s)",
                to_email,
                meeting_title,
                deadline.isoformat(),
                survey_url,
            )
            return True
        try:
            from sendgrid.helpers.mail import Email, Mail, To

            message = Mail(
                from_email=Email(settings.SENDGRID_FROM_EMAIL, settings.SENDGRID_FROM_NAME),
                to_emails=To(to_email),
                subject=f"Survey: {meeting_title}",
                html_content=f"""
                <p>Hi,</p>
                <p>{facilitator_name} has invited you to participate in the pre-meeting survey for <strong>{meeting_title}</strong>.</p>
                <p>Your responses are completely anonymous. Please complete the survey before <strong>{deadline.strftime("%B %d, %Y at %I:%M %p")}</strong>.</p>
                <p><a href="{survey_url}" style="display:inline-block;padding:12px 24px;background:#6C5CE7;color:#fff;text-decoration:none;border-radius:8px;">Complete Anonymous Survey</a></p>
                <p style="color:#928EA0;font-size:12px;">No login required • Your responses cannot be traced back to you</p>
                <p style="color:#928EA0;font-size:10px;"><a href="{settings.APP_URL}/unsubscribe">Unsubscribe</a></p>
                """,
            )
            response = self._sendgrid.send(message)
            logger.info(
                "Survey invitation sent to %s via SendGrid: %s", to_email, response.status_code
            )
            return response.status_code in (200, 201, 202)
        except Exception as e:
            logger.error("Failed to send survey invitation to %s: %s", to_email, e)
            return False

    async def send_survey_reminder(
        self,
        to_email: str,
        meeting_title: str,
        survey_url: str,
        deadline: datetime,
        reminder_type: Literal["50_pct", "90_pct"],
    ) -> bool:
        await self._ensure_initialized()
        if self._sendgrid is None:
            logger.info(
                "[EMAIL] Survey reminder (%s) to %s for '%s' (url: %s)",
                reminder_type,
                to_email,
                meeting_title,
                survey_url,
            )
            return True
        try:
            from sendgrid.helpers.mail import Email, Mail, To

            urgency = (
                "The deadline is approaching soon!"
                if reminder_type == "90_pct"
                else "Half the time remains!"
            )
            message = Mail(
                from_email=Email(settings.SENDGRID_FROM_EMAIL, settings.SENDGRID_FROM_NAME),
                to_emails=To(to_email),
                subject=f"Reminder: Survey for {meeting_title} closes soon",
                html_content=f"""
                <p>Hi,</p>
                <p>This is a reminder to complete the anonymous survey for <strong>{meeting_title}</strong>.</p>
                <p>{urgency} Deadline: <strong>{deadline.strftime("%B %d, %Y at %I:%M %p")}</strong></p>
                <p><a href="{survey_url}" style="display:inline-block;padding:12px 24px;background:#6C5CE7;color:#fff;text-decoration:none;border-radius:8px;">Complete Survey</a></p>
                <p style="color:#928EA0;font-size:10px;"><a href="{settings.APP_URL}/unsubscribe">Unsubscribe</a></p>
                """,
            )
            response = self._sendgrid.send(message)
            return response.status_code in (200, 201, 202)
        except Exception as e:
            logger.error("Failed to send survey reminder: %s", e)
            return False

    async def send_facilitator_brief_ready(
        self,
        to_email: str,
        meeting_title: str,
        brief_url: str,
        response_rate: float,
    ) -> bool:
        await self._ensure_initialized()
        if self._sendgrid is None:
            logger.info(
                "[EMAIL] Facilitator brief ready for '%s' sent to %s (rate: %.0f%%, url: %s)",
                meeting_title,
                to_email,
                response_rate * 100,
                brief_url,
            )
            return True
        try:
            from sendgrid.helpers.mail import Email, Mail, To

            message = Mail(
                from_email=Email(settings.SENDGRID_FROM_EMAIL, settings.SENDGRID_FROM_NAME),
                to_emails=To(to_email),
                subject=f"Facilitator Brief Ready: {meeting_title}",
                html_content=f"""
                <p>Hi,</p>
                <p>Your facilitator brief for <strong>{meeting_title}</strong> is ready.</p>
                <p>Response rate: <strong>{response_rate * 100:.0f}%</strong></p>
                <p><a href="{brief_url}" style="display:inline-block;padding:12px 24px;background:#6C5CE7;color:#fff;text-decoration:none;border-radius:8px;">View Facilitator Brief</a></p>
                <p style="color:#928EA0;font-size:10px;"><a href="{settings.APP_URL}/unsubscribe">Unsubscribe</a></p>
                """,
            )
            response = self._sendgrid.send(message)
            return response.status_code in (200, 201, 202)
        except Exception as e:
            logger.error("Failed to send facilitator brief notification: %s", e)
            return False

    async def send_outcome_checkin(
        self,
        to_email: str,
        decision_title: str,
        check_in_period: str,
        checkin_url: str,
        key_assumptions: list[str],
    ) -> bool:
        await self._ensure_initialized()
        if self._sendgrid is None:
            logger.info(
                "[EMAIL] Outcome check-in (%s) for '%s' sent to %s (url: %s)",
                check_in_period,
                decision_title,
                to_email,
                checkin_url,
            )
            return True
        try:
            from sendgrid.helpers.mail import Email, Mail, To

            assumptions_html = (
                "".join(f"<li>{a}</li>" for a in key_assumptions)
                if key_assumptions
                else "<li>None recorded</li>"
            )
            message = Mail(
                from_email=Email(settings.SENDGRID_FROM_EMAIL, settings.SENDGRID_FROM_NAME),
                to_emails=To(to_email),
                subject=f"Decision Check-in: {decision_title} ({check_in_period})",
                html_content=f"""
                <p>Hi,</p>
                <p>It's time for the <strong>{check_in_period}</strong> outcome check-in on <strong>{decision_title}</strong>.</p>
                <p>Key assumptions to review:</p>
                <ul>{assumptions_html}</ul>
                <p><a href="{checkin_url}" style="display:inline-block;padding:12px 24px;background:#6C5CE7;color:#fff;text-decoration:none;border-radius:8px;">Record Outcome</a></p>
                <p style="color:#928EA0;font-size:10px;"><a href="{settings.APP_URL}/unsubscribe">Unsubscribe</a></p>
                """,
            )
            response = self._sendgrid.send(message)
            return response.status_code in (200, 201, 202)
        except Exception as e:
            logger.error("Failed to send outcome check-in: %s", e)
            return False

    async def send_magic_link(self, to_email: str, survey_url: str) -> bool:
        await self._ensure_initialized()
        if self._sendgrid is None:
            logger.info("[EMAIL] Magic link sent to %s (url: %s)", to_email, survey_url)
            return True
        try:
            from sendgrid.helpers.mail import Email, Mail, To

            message = Mail(
                from_email=Email(settings.SENDGRID_FROM_EMAIL, settings.SENDGRID_FROM_NAME),
                to_emails=To(to_email),
                subject="Your Quorum Survey Link",
                html_content=f"""
                <p>Hi,</p>
                <p>Click the link below to access your anonymous survey:</p>
                <p><a href="{survey_url}" style="display:inline-block;padding:12px 24px;background:#6C5CE7;color:#fff;text-decoration:none;border-radius:8px;">Open Survey</a></p>
                <p style="color:#928EA0;font-size:10px;"><a href="{settings.APP_URL}/unsubscribe">Unsubscribe</a></p>
                """,
            )
            response = self._sendgrid.send(message)
            return response.status_code in (200, 201, 202)
        except Exception as e:
            logger.error("Failed to send magic link: %s", e)
            return False


email_service = EmailService()
