import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_gitignore_covers_private_files():
    lines = (ROOT / ".gitignore").read_text().split()
    for needed in (".venv/", ".env", "instance/", "*.db", "uploads/", "__pycache__/"):
        assert needed in lines, f"{needed} missing from .gitignore"


def test_env_example_has_only_placeholders():
    text = (ROOT / ".env.example").read_text()
    key = re.search(r"SECRET_KEY=(.*)", text).group(1).strip()
    assert key.startswith("change-me") and len(key) < 60  # not a real key


def test_release_files_exist():
    for name in ("README.md", "LICENSE", "requirements.txt", ".env.example"):
        assert (ROOT / name).exists(), name


def test_dark_mode_button_rule_comes_after_base_button_rule():
    css = (ROOT / "app" / "static" / "css" / "style.css").read_text()
    base = css.index("button{padding")
    dark = css.index("button{color:#0b1218")
    assert dark > base  # otherwise the base rule wins and button text is unreadable
