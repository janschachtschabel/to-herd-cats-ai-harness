"""Where Gmail is asked (plan M11 tasks 10 and 11): the API's base and the origins an
access may reach. Read at each call, so tests point both at the Gmail stub."""

BASE = "https://gmail.googleapis.com/gmail/v1"
ORIGINS: tuple[str, ...] = ("https://gmail.googleapis.com",)
