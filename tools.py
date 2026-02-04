import os.path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build


class Tools:
    def __init__(self):
        self.SCOPES = ["https://www.googleapis.com/auth/calendar"]
        self.CREDENTIALS_FILE = "credentials.json"
        self.TOKEN_FILE = "token.json"

    def get_calendar_service(self):
        creds = None

        if os.path.exists(self.TOKEN_FILE):
            creds = Credentials.from_authorized_user_file(self.TOKEN_FILE, self.SCOPES)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists(self.CREDENTIALS_FILE):
                    raise FileNotFoundError(
                        f"Credentials file '{self.CREDENTIALS_FILE}' not found."
                    )
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.CREDENTIALS_FILE, self.SCOPES
                )
                creds = flow.run_local_server(port=0)

            with open(self.TOKEN_FILE, "w", encoding="utf-8") as f:
                f.write(creds.to_json())

        return build("calendar", "v3", credentials=creds)

    def check_availability(self, time_ini:str, time_end:str):
        print(f"Checking availability from {time_ini} to {time_end}...")
        body = {
            "timeMin": time_ini,
            "timeMax": time_end,
            "items": [{"id": "primary"}],
        }
        service = self.get_calendar_service()
        result = service.freebusy().query(body=body).execute()

        busy = result.get("calendars", {}).get("primary", {}).get("busy", [])
        return {
            "calendar_id": "primary",
            "time_ini": time_ini,
            "time_end": time_end,
            "busy": busy,
            "is_free": len(busy) == 0,
        }

    def create_event(
        self,
        summary:str,
        start:str,
        end:str,
        location:str="",
        description:str="",
    ):
        print(f"Creating event '{summary}' from {start} to {end}...")
        event = {
            "summary": summary,
            "location": location,
            "description": description,
            "start": {"dateTime": start},
            "end": {"dateTime": end},
        }
        service = self.get_calendar_service()
        created_event = service.events().insert(calendarId="primary", body=event).execute()
        return {
            "event_id": created_event.get("id"),
            "summary": summary,
            "location": location,
            "description": description,
            "start": start,
            "end": end,
            "html_link": created_event.get("htmlLink"),
        }


if __name__ == "__main__":
    tools = Tools()
    # service = tools.get_calendar_service()
    # print("Google Calendar service created successfully.")
    time_ini = "2026-02-02T10:00:00+01:00"
    time_end = "2026-02-02T11:00:00+01:00"

    availability = tools.check_availability(time_ini, time_end)
    print("Availability:", availability)
