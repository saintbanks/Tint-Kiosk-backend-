import os
from twilio.rest import Client

class SMSService:
    def __init__(self):
        self.account_sid = os.getenv("TWILIO_ACCOUNT_SID")
        self.auth_token = os.getenv("TWILIO_AUTH_TOKEN")
        self.from_number = os.getenv("TWILIO_PHONE_NUMBER")
        
        if self.account_sid and self.auth_token:
            self.client = Client(self.account_sid, self.auth_token)
        else:
            self.client = None

    def send_intake_confirmation(self, phone: str, customer_name: str, order_id: int, total: float):
        message_body = (
            f"Hi {customer_name}, thanks for checking in at Apex Tint & Wrap! "
            f"Your Work Order #{order_id} (Total: ${total:.2f}) has been received. "
            f"We will text you when your vehicle is ready for pickup!"
        )
        
        if self.client and self.from_number:
            try:
                message = self.client.messages.create(
                    body=message_body,
                    from_=self.from_number,
                    to=phone
                )
                return message.sid
            except Exception as e:
                print(f"Failed to send SMS via Twilio: {e}")
                return None
        else:
            print(f"[MOCK SMS TO {phone}]: {message_body}")
            return "mock_sid_12345"

sms_service = SMSService()
