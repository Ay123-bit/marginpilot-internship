"""Opt-in channel adapters. Configure secrets in environment, never in source."""
import os

def send_twilio_sms(to: str, body: str) -> str:
    from twilio.rest import Client
    client = Client(os.environ["TWILIO_ACCOUNT_SID"], os.environ["TWILIO_AUTH_TOKEN"])
    return client.messages.create(to=to, from_=os.environ["TWILIO_FROM_NUMBER"], body=body).sid

def gmail_service():
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    creds = Credentials.from_authorized_user_file(os.environ["GMAIL_TOKEN_FILE"], ["https://www.googleapis.com/auth/gmail.readonly"])
    return build("gmail", "v1", credentials=creds)
