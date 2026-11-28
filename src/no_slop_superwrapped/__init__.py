from dotenv import load_dotenv

load_dotenv()  # before submodules read NOSLOP_* / FAL_KEY at import time

from .cli import main  # noqa: E402

__all__ = ["main"]
