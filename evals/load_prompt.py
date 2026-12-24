"""
load_prompt.py -- Promptfoo prompt loader for Intercede Now.

Reads SYSTEM_PROMPT directly from backend/prayer_service.py via AST so the eval
always exercises the exact production prompt without instantiating the OpenAI
client at import time.
"""

import ast
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
_PRAYER_SERVICE_PATH = _REPO_ROOT / "backend" / "prayer_service.py"


def _load_system_prompt() -> str:
    source = _PRAYER_SERVICE_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(_PRAYER_SERVICE_PATH))
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "SYSTEM_PROMPT":
                    return ast.literal_eval(node.value)
    raise RuntimeError(f"SYSTEM_PROMPT not found in {_PRAYER_SERVICE_PATH}")


def get_prompt(context: dict) -> list[dict]:
    """Build the exact OpenAI chat messages array used by generate_prayers()."""
    vars_dict = context.get("vars", {})
    headlines = vars_dict.get("headlines", [])
    if isinstance(headlines, str):
        headlines = [h.strip() for h in headlines.splitlines() if h.strip()]

    headline_list = "\n".join(
        f"{i + 1}. {h}" for i, h in enumerate(headlines)
    )
    user_message = (
        f"Please write intercessory prayers for these {len(headlines)} news headlines:\n\n"
        f"{headline_list}"
    )

    return [
        {"role": "system", "content": _load_system_prompt()},
        {"role": "user", "content": user_message},
    ]
