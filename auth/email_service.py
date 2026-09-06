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
