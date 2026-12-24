"""What the user is told after a form is filled in two passes."""
import os
import sys
import tempfile
from pathlib import Path

os.environ["LOCALAPPDATA"] = os.environ["XDG_DATA_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sushi.autofill import (FillResult, _agent_failure, _scoped_sensitive,  # noqa: E402
                            merge_passes)
from sushi.models import Profile  # noqa: E402

first = FillResult(ok=True, submitted=False, message="Filled 6 field(s).",
                   unanswered=["Notice period"], guessed=[("Onsite?", "Yes")])


def test_guesses_survive_the_second_pass():
    second = FillResult(ok=True, submitted=False, message="STATUS: filled",
                        unanswered=[], guessed=[("Start date", "1 March")])
    both = merge_passes(first, second)
    assert both.guessed == [("Onsite?", "Yes"), ("Start date", "1 March")]
    assert both.unanswered == []


def test_unfinished_second_pass_keeps_the_first_report():
    second = FillResult(ok=False, submitted=False,
                        message="No report returned.", unanswered=[])
    both = merge_passes(first, second)
    assert both.unanswered == ["Notice period"]
    assert both.message.startswith("Filled 6 field(s).")


def test_usage_limit_is_named():
    class History:
        def errors(self):
            return ["Error code: 502 - Free usage limit reached."] * 6

    assert "usage limit" in _agent_failure(History())


def test_plain_http_job_site_gets_the_values():
    profile = Profile(full_name="Test Person", email="t@example.com")
    assert "http://127.0.0.1" in _scoped_sensitive(profile, "http://127.0.0.1:80/")
    assert not any(k.startswith("http://") for k in
                   _scoped_sensitive(profile, "https://jobs.example.com/1"))


if __name__ == "__main__":
    test_guesses_survive_the_second_pass()
    test_unfinished_second_pass_keeps_the_first_report()
    test_usage_limit_is_named()
    test_plain_http_job_site_gets_the_values()
    print("ALL TESTS PASSED")
