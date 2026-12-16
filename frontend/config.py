"""Settings. Change with environment variables, no code edits needed."""
import os

API_URL = os.environ.get("LINELIFT_API", "http://127.0.0.1:5000/api").rstrip("/")   # the Flask backend
SHOW_DEMO = os.environ.get("LINELIFT_SHOW_DEMO", "1") == "1"                        # demo accounts note on sign-in
POLL_SECONDS = float(os.environ.get("LINELIFT_POLL", "3"))                          # how often the live parts refresh
VIEW = os.environ.get("LINELIFT_VIEW", "app")                                       # "app" = desktop window, "web" = browser
PORT = int(os.environ.get("LINELIFT_PORT", "8550"))                                 # port when VIEW=web
