"""The growing company list lives with the user's data, seeded from the app's."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_the_company_list_grows_outside_the_program_folder(tmp_path=None):
    import json

    from sushi import config

    folder = Path(tempfile.mkdtemp(prefix="sushi-seed-"))
    seed, mine = folder / "shipped.jsonl", folder / "companies.jsonl"
    was = config.SEED_COMPANIES_PATH, config.COMPANIES_PATH
    config.SEED_COMPANIES_PATH, config.COMPANIES_PATH = seed, mine

    def write(path, *rows):
        path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")

    def names():
        rows = mine.read_text(encoding="utf-8").splitlines()
        return {r["key"]: r["name"] for r in map(json.loads, rows)}

    try:
        write(seed, {"key": "a", "name": "A"})
        config.seed_companies()
        assert names() == {"a": "A"}
        # A scan finds one; then an update ships another and renames the first.
        write(mine, {"key": "a", "name": "A probed"}, {"key": "found", "name": "F"})
        write(seed, {"key": "a", "name": "A"}, {"key": "new", "name": "N"})
        config.seed_companies()
        assert names() == {"a": "A probed", "found": "F", "new": "N"}
    finally:
        config.SEED_COMPANIES_PATH, config.COMPANIES_PATH = was
