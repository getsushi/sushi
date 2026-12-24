"""The match count only drops for applications to jobs it had counted."""
import os
import sys
import tempfile
from pathlib import Path

os.environ["LOCALAPPDATA"] = os.environ["XDG_DATA_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sushi import jobsdb  # noqa: E402
from sushi.models import Profile  # noqa: E402

def test_match_count():
    profile = Profile(full_name="Test", target_titles=["Backend Engineer"],
                      target_locations=["London"])
    for i in range(3):
        jobsdb.store_board(
            {"ats": "sample", "token": str(i), "name": f"Company {i}"},
            [{"url": f"https://example.com/{i}", "title": "Backend Engineer",
              "location": "London"}], profile=profile)

    assert jobsdb.count(min_score=6) == 3
    assert jobsdb.count(min_score=6, exclude={"https://example.com/0"}) == 2
    # A pasted link is not on file, so it takes nothing off.
    assert jobsdb.count(min_score=6, exclude={"https://other.example/1"}) == 3
    # More URLs than one query can carry.
    many = {f"https://other.example/{i}" for i in range(1200)}
    assert jobsdb.count(min_score=6, exclude=many | {"https://example.com/2"}) == 2


if __name__ == "__main__":
    test_match_count()
    print("ALL TESTS PASSED")
