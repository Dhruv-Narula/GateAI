import smtplib
from email.message import EmailMessage


class EmailService:
    def __init__(
        self,
        email_address: str,
        app_password: str,
    ):
        self.email_address = email_address
        self.app_password = app_password

    def send_password_reset_code(
        self,
        email: str,
        code: str,
        expires_minutes: int = 10,
    ):
        message = EmailMessage()

        message["Subject"] = (
            "GateAI password reset code"
        )

        message["From"] = (
            self.email_address
        )

        message["To"] = email

        message.set_content(
            "Your GateAI password reset code is:\n\n"
            f"{code}\n\n"
            f"This code expires in "
            f"{expires_minutes} minutes.\n\n"
            "If you did not request this, "
            "you can ignore this email."
        )

        with smtplib.SMTP(
            "smtp.gmail.com",
            587,
            timeout=10,
        ) as server:
            server.starttls()

            server.login(
                self.email_address,
                self.app_password,
            )

            server.send_message(
                message
            )

    def send_family_invite(
        self,
        email: str,
        invite_url: str,
        invited_by: str,
        expires_hours: int = 24,
    ):
        message = EmailMessage()

        message["Subject"] = "You're invited to GateAI"
        message["From"] = self.email_address
        message["To"] = email

        message.set_content(
            f"{invited_by} invited you to join their GateAI system.\n\n"
            f"Open this link to join:\n\n"
            f"{invite_url}\n\n"
            f"This invite expires in {expires_hours} hours "
            "and can only be used once.\n\n"
            "If you were not expecting this invite, "
            "you can ignore this email."
        )

        with smtplib.SMTP(
            "smtp.gmail.com",
            587,
            timeout=10,
        ) as server:
            server.starttls()
            server.login(
                self.email_address,
                self.app_password,
            )
            server.send_message(message)
