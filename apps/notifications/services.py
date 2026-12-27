"""SMS (MSG91) + Email (SendGrid) + In-app notification helpers."""
import logging
import requests
from django.conf import settings

logger = logging.getLogger(__name__)


def send_sms(phone, message):
    """Send transactional SMS via MSG91. No-op with log if key missing."""
    if not settings.MSG91_AUTH_KEY:
        logger.info(f"[SMS-MOCK] To {phone}: {message}")
        return {'status': 'mocked', 'message': 'MSG91 key not configured'}
    url = 'https://api.msg91.com/api/v5/flow/'
    # Using generic send API for simplicity (route param kept for compat)
    try:
        resp = requests.post(
            'https://api.msg91.com/api/sendhttp.php',
            params={
                'authkey': settings.MSG91_AUTH_KEY,
                'mobiles': phone,
                'message': message,
                'sender': settings.MSG91_SENDER,
                'route': settings.MSG91_ROUTE,
            },
            timeout=10,
        )
        return {'status': 'sent', 'response': resp.text[:200]}
    except Exception as e:
        logger.error(f"SMS failed: {e}")
        return {'status': 'failed', 'error': str(e)}


def send_email(to_email, subject, html_content):
    """Send email via SendGrid. No-op with log if key missing."""
    if not settings.SENDGRID_API_KEY:
        logger.info(f"[EMAIL-MOCK] To {to_email} | {subject}")
        return {'status': 'mocked', 'message': 'SendGrid key not configured'}
    try:
        from sendgrid import SendGridAPIClient
        from sendgrid.helpers.mail import Mail, Content
        sg = SendGridAPIClient(settings.SENDGRID_API_KEY)
        message = Mail(from_email=settings.FROM_EMAIL, to_emails=to_email)
        message.subject = subject
        message.add_content(Content('text/html', html_content))
        response = sg.send(message)
        return {'status': 'sent', 'code': response.status_code}
    except Exception as e:
        logger.error(f"Email failed: {e}")
        return {'status': 'failed', 'error': str(e)}


def create_in_app_notification(user, message, ntype='in_app'):
    from .models import Notification
    if user is None:
        return None
    return Notification.objects.create(recipient=user, message=message, notification_type=ntype)
