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


def test_reading_level_never_tries_the_network_or_writes_to_the_home_directory(tmp_path):
    """Working with no network is not enough: textstat swallows a failed download, so count the attempts."""
    setup = ("import nltk\n"
             "tried = []\n"
             "nltk.download = lambda *a, **k: tried.append(a)\n"
             "def _record(*a, **k):\n"
             "    tried.append(a)\n"
             "    raise OSError('network disabled for this test')\n"
             "socket.socket.connect = socket.create_connection = socket.getaddrinfo = _record\n"
             "import atexit; atexit.register(lambda: print('tried', tried))\n")
    r = _run_offline(tmp_path, setup)
    assert r.returncode == 0, r.stderr
    assert r.stdout.split("\n")[:2] == ["12", "tried []"]
    assert not (tmp_path / "nltk_data").exists()


def test_a_dictionary_in_the_home_directory_does_not_change_the_result(tmp_path):
    planted = tmp_path / "no-nltk-data" / "corpora" / "cmudict"  # on NLTK's search path, through NLTK_DATA
    planted.mkdir(parents=True)
    (planted / "cmudict").write_text("CAT 1 K AE1 T AH0 T AH0 T AH0\n", encoding="utf-8")
    assert _run_offline(tmp_path).stdout.strip() == "12"


def test_nltk_is_put_back_for_the_rest_of_the_process():
    import nltk.corpus

    before = (nltk.corpus.cmudict, nltk.download)
    get_reading_level("The cat sat on the mat.")
    assert (nltk.corpus.cmudict, nltk.download) == before


def test_without_the_bundled_dictionary_it_fails_and_does_not_guess(tmp_path):
    """The other direction: point the module at a missing dictionary, and the count fails, where the bundled copy
    counts 12 syllables."""
    setup = ("import pathlib, writing_au.readability as R\n"
             "R._CMUDICT_ZIP = pathlib.Path(sys.argv[1], 'cmudict.zip')\n")
    r = _run_offline(tmp_path, setup)
    assert r.returncode != 0 and "FileNotFoundError" in r.stderr and "cmudict" in r.stderr
    assert _run_offline(tmp_path).stdout.strip() == "12"
