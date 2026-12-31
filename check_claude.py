"""One opt-in Claude request with a fictional fixture, no project documents."""
import os
from pathlib import Path

from dotenv import load_dotenv

from brief import generate_warning


def main():
    load_dotenv(Path(__file__).with_name(".env"))
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise SystemExit("Set ANTHROPIC_API_KEY locally before running this check.")
    os.environ["CHIEF_PROVIDER"] = "anthropic"
    payload = {
        "task_id": "T10", "task": "Steel erection", "delay_days": 5,
        "direct": ["T11"], "affected_count": 1,
        "evidence": {"site.txt": "Roof decking is on hold until steel arrives."},
    }
    try:
        note = generate_warning(payload)
    except Exception as exc:
        raise SystemExit(f"Claude check failed ({type(exc).__name__}). Check model, credentials and connectivity.") from None
    if "[site.txt:" not in note:
        raise SystemExit("Claude responded without selecting a source.")
    print("Claude returned a briefing with a verified excerpt from site.txt.")


if __name__ == "__main__":
    main()
