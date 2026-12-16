from writing_au.readability import get_reading_level


def test_empty_text():
    result = get_reading_level("   ")
    assert result["australian_year_level"] is None


def test_simple_text_low_year_level():
    result = get_reading_level("The cat sat. The dog ran. We had fun.")
    assert result["flesch_kincaid_grade"] is not None
    assert result["australian_year_level"].startswith(("Foundation", "Year"))


def test_complex_text_higher_grade():
    simple = get_reading_level("I see a cat. It is fun. We run.")
    complex_ = get_reading_level(
        "The epistemological ramifications of phenomenological inquiry "
        "necessitate rigorous methodological reconsideration throughout."
    )
    assert complex_["flesch_kincaid_grade"] > simple["flesch_kincaid_grade"]


def test_deterministic():
    text = "Australia is a large country with diverse ecosystems."
    assert get_reading_level(text) == get_reading_level(text)


def test_reading_age_present():
    result = get_reading_level("The quick brown fox jumps over the lazy dog.")
    assert isinstance(result["reading_age_years"], int)


_OFFLINE = r"""
import socket, sys
def _no_network(*a, **k):
    raise OSError("network disabled for this test")
socket.socket.connect = _no_network
socket.create_connection = _no_network
import nltk
nltk.data.path[:] = [p for p in nltk.data.path if "writing_au" in p or p == sys.argv[1]]
{setup}
from writing_au.readability import get_reading_level
print(get_reading_level("The cat sat on the mat. It was a sunny day.")["metrics"]["syllables"])
"""


def _run_offline(tmp_path, setup=""):
    import os
    import subprocess
    import sys

    empty = tmp_path / "no-nltk-data"
    empty.mkdir(exist_ok=True)
    env = {**os.environ, "HOME": str(tmp_path), "NLTK_DATA": str(empty)}
    code = _OFFLINE.replace("{setup}", setup)
    return subprocess.run([sys.executable, "-c", code, str(empty)], capture_output=True, text=True, env=env)


def test_reading_level_works_with_no_network_from_the_bundled_dictionary(tmp_path):
    r = _run_offline(tmp_path)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "12"


def test_without_the_bundled_dictionary_it_would_reach_for_the_network(tmp_path):
    """The other direction: drop the bundled path once the module has added it, and with no network the count fails
    (NLTK cannot download the corpus and raises LookupError), where the bundled copy counts 12 syllables."""
    setup = ("import writing_au.readability as R, nltk\n"
             "nltk.data.path[:] = [p for p in nltk.data.path if 'writing_au' not in p]\n")
    r = _run_offline(tmp_path, setup)
    assert r.returncode != 0 and "LookupError" in r.stderr and "cmudict" in r.stderr
    assert _run_offline(tmp_path).stdout.strip() == "12"
