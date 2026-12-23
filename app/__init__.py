"""MarginPilot application package."""
from dotenv import load_dotenv

# Load local project settings before modules create DB clients or read provider keys.
load_dotenv()
