"""Builds the prompts. Profile files are used verbatim (SPEC section 5)."""
import json
from pathlib import Path

from .schemas import format_instructions

ROOT = Path(__file__).resolve().parents[2]
PROMPT_DIR = ROOT / "prompts"
DEFAULT_SHEET = ROOT / "data" / "charge_sheet_TRB-JS-001.json"

ADVOCATES = ["jon", "tyrion", "daenerys", "grey_worm"]
JUDGES = ["judge_a", "judge_b", "judge_c"]
SIDES = {"jon": "Defence", "tyrion": "Defence", "daenerys": "Prosecution", "grey_worm": "Prosecution"}

COMMON_RULES = (
    "Evidence rules: use only the agreed facts in the charge sheet and what happens in the HBO TV series "
    "(up to Season 8, Episode 6). Label any guess about the future, or any 'what if', clearly as a guess. "
    "Do not use events found only in the novels, interviews, fan theories or real-world criminal law."
)


def load_default_sheet():
    return json.loads(DEFAULT_SHEET.read_text(encoding="utf-8"))


def profile(agent_id):
    return (PROMPT_DIR / f"{agent_id}.md").read_text(encoding="utf-8")


def sheet_text(sheet):
    return json.dumps(sheet, indent=2, ensure_ascii=False)


def advocate_prompt(agent_id, sheet):
    system = f"{profile(agent_id)}\n\n{COMMON_RULES}\n\n{format_instructions('advocate')}"
    user = f"CHARGE SHEET\n{sheet_text(sheet)}\n\nWrite your argument now."
    return system, user


def judge_prompt(agent_id, sheet, advocate_outputs):
    """advocate_outputs: {advocate_id: validated output}. Nothing from any other judge is accepted."""
    parts = []
    for aid in ADVOCATES:
        parts.append(f"ARGUMENT OF {aid.upper()} ({SIDES[aid]})\n"
                     f"{json.dumps(advocate_outputs[aid], indent=2, ensure_ascii=False)}")
    system = f"{profile(agent_id)}\n\n{COMMON_RULES}\n\n{format_instructions('judge')}"
    user = f"CHARGE SHEET\n{sheet_text(sheet)}\n\n" + "\n\n".join(parts) + "\n\nGive your ruling now."
    return system, user
