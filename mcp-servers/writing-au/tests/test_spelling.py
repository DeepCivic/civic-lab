import pytest

from writing_au.spelling import check_spelling


def _words(result):
    return {i["word"]: i for i in result["issues"]}


def test_australian_spelling_passes():
    result = check_spelling("The colour of the harbour at the centre of town.")
    assert result["ok"], result["issues"]


def test_flags_american_spelling_as_americanism():
    result = check_spelling("The color of the harbor.")
    issues = _words(result)
    assert issues["color"]["category"] == "americanism"
    assert issues["color"]["suggestions"] == ["colour"]
    assert issues["harbor"]["suggestions"] == ["harbour"]


def test_ize_suffix_rule():
    result = check_spelling("We must organize and analyze the data.")
    issues = _words(result)
    assert issues["organize"]["suggestions"] == ["organise"]
    assert issues["analyze"]["suggestions"] == ["analyse"]


def test_flags_genuine_misspelling():
    result = check_spelling("I recieve mail.")
    issues = _words(result)
    assert issues["recieve"]["category"] == "misspelling"
    assert "receive" in issues["recieve"]["suggestions"]


def test_preserves_case():
    result = check_spelling("Color is nice. ORGANIZE now.")
    issues = _words(result)
    assert issues["Color"]["suggestions"] == ["Colour"]
    assert issues["ORGANIZE"]["suggestions"] == ["ORGANISE"]


def test_ignores_numbers_and_empty():
    assert check_spelling("")["ok"]
    assert check_spelling("Meet at 3pm on level 2.")["ok"]


@pytest.mark.parametrize("text", [
    "Please check the draft before Friday.", "Good practice takes time.", "They license the software.",
    "To license a driver, the agency needs proof.", "Read the smart meter.", "Two parking meters were replaced.",
    "We must curb spending.", "Runners tire quickly.", "She won first prize.", "The prized vase.",
    "The Labor government met Dr Gray.", "This is a change to practice.",
])
def test_words_that_are_right_in_australia_are_not_flagged(text):
    assert check_spelling(text)["ok"], check_spelling(text)["issues"]


@pytest.mark.parametrize("text,word,australian", [
    ("Show your driver's license.", "license", "licence"), ("Apply for a license.", "license", "licence"),
    ("Staff must practice daily.", "practice", "practise"), ("You should not practice here.", "practice", "practise"),
    ("The wall is 5 meters long.", "meters", "metres"), ("Ten square meters.", "meters", "metres"),
    ("Change the tire.", "tire", "tyre"), ("Check your tires.", "tires", "tyres"),
    ("The labor market is gray.", "labor", "labour"), ("The labor market is gray.", "gray", "grey"),
    ("The defense of the harbor.", "defense", "defence"), ("Please realize this.", "realize", "realise"),
])
def test_american_uses_are_still_flagged(text, word, australian):
    assert _words(check_spelling(text))[word]["suggestions"] == [australian]


@pytest.mark.parametrize("text", [
    # abbreviations and coined names, by their shape
    "The GST applies in NSW.", "Two SMEs and the ATO's advice.", "GST", "Search AusTender and GrantConnect on macOS.",
    # words from each dictionary release alone, and from neither
    "It is among the enquiries.", "A lockdown and an endnote.", "Staff wellbeing and onboarding.", "The Centrelink office in Parramatta.",
    "Centrelink's timeframe.", "The CENTRELINK office.", "The tenderers read the subclause.", "Gadigal and Wurundjeri Country.",
    # a prefix or a known part on each side of a hyphen
    "A pre-approved, de-identified and ASD-approved list.",
    "See https://www.abs.gov.au/xyzzy or email jqx@agency.gov.au about plugh.pdf now.",
])
def test_correct_words_the_dictionary_lacks_are_not_flagged(text):
    assert check_spelling(text)["ok"], check_spelling(text)["issues"]


@pytest.mark.parametrize("text,word", [
    ("Staff welbeing matters.", "welbeing"), ("The Centerlink office.", "Centerlink"), ("Within this timefame.", "timefame"),
    ("Please re-cieve it.", "re-cieve"), ("A pre-aproved list.", "pre-aproved"), ("The ofice's door.", "ofice's"),
    # a name is right only with its capital, and capitals excuse neither a long word nor one in a heading
    ("The yass went by.", "yass"), ("Do not RECIEVE it.", "RECIEVE"), ("READ TEH RULES", "TEH"), ("Teh rules.", "Teh"),
    ("See www.abs.gov.au to recieve it.", "recieve"),
])
def test_misspellings_like_them_are_still_flagged(text, word):
    assert [(i["word"], i["offset"]) for i in check_spelling(text)["issues"]] == [(word, text.index(word))]


@pytest.mark.parametrize("word,australian", [
    ("strategize", "strategise"), ("customizable", "customisable"), ("weaponization", "weaponisation"), ("infantilize", "infantilise"),
])
def test_an_ize_word_only_the_newer_dictionary_has_is_still_american(word, australian):
    assert _words(check_spelling(f"We {word} it."))[word]["suggestions"] == [australian]


def test_the_word_list_holds_only_words_the_dictionaries_lack():
    from writing_au import spelling as S
    words = [w for line in (S._HERE / "australian_words.txt").read_text(encoding="utf-8").splitlines() if not line.startswith("#")
             for w in line.split()]
    assert len(words) == len(set(words))
    assert [w for w in words if any(d.lookup(w) for d in S._dictionaries())] == []


@pytest.mark.parametrize("wrong,right", [("welbeing", "wellbeing"), ("Centerlink", "Centrelink"), ("Paramatta", "Parramatta"), ("timefame", "timeframe")])
def test_the_word_list_is_suggested_from(wrong, right):
    assert _words(check_spelling(f"The {wrong} here."))[wrong]["suggestions"][0] == right


def test_a_long_hyphen_chain_is_checked_by_its_parts():
    # Hunspell alone takes twice as long for each hyphen, so this would never finish.
    assert check_spelling("state-of-" * 30 + "the-art")["ok"]
    wrong = "state-of-" * 30 + "teh-art"
    assert [(i["word"], i["suggestions"]) for i in check_spelling(wrong)["issues"]] == [(wrong, [])]


def test_a_dictionary_suggestion_is_not_displaced():
    assert _words(check_spelling("I recieve mail."))["recieve"]["suggestions"][0] == "receive"
