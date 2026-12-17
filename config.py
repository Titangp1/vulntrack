import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    DATABASE = os.environ.get(
        "DATABASE",
        os.path.join(
            os.path.abspath(os.path.dirname(__file__)),
            "instance",
            "vulntrack.sqlite"
        ),
    )

    API_KEY = os.environ.get("API_KEY", "")

    MAX_CONTENT_LENGTH = 16 * 1024