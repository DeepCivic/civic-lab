import pytest

from writing_au.grammar import check_grammar


def _rules(result):
    return {i["rule"] for i in result["issues"]}


def _by_rule(result, rule):
    return [i for i in result["issues"] if i["rule"] == rule]


def test_clean_sentence_passes():
    assert check_grammar("The cat sat on the mat. It was warm.")["ok"]


def test_repeated_word():
    assert "repeated_word" in _rules(check_grammar("This is the the end."))


def test_modal_of():
    issue = _by_rule(check_grammar("I could of gone."), "modal_of")[0]
    assert issue["suggestion"] == "could have"


def test_spacing_and_punctuation():
    rules = _rules(check_grammar("Hello ,world.Next  one"))
    assert "space_before_punctuation" in rules
    assert "missing_space_after_punctuation" in rules
    assert "multiple_spaces" in rules


def test_sentence_capitalisation():
    assert "sentence_capitalisation" in _rules(check_grammar("the dog barked. it ran."))


def test_decimal_not_flagged():
    assert "missing_space_after_punctuation" not in _rules(check_grammar("Pi is about 3.14 today."))


# --- Indefinite article (ported from Harper) ---

def test_a_an_basic():
    suggestions = {i["suggestion"] for i in _by_rule(check_grammar("a elephant and an dog"), "a_an")}
    assert suggestions == {"an", "a"}


def test_a_before_consonant_sound_word():
    # "university" / "one" start with a consonant sound despite vowel letters.
    assert "a_an" not in _rules(check_grammar("She attends a university for a one-off event."))


def test_an_before_initialism():
    # "HTML"/"LLM" are spelled out, starting with a vowel sound -> "an".
    suggestions = [i["suggestion"] for i in _by_rule(check_grammar("a HTML page using a LLM"), "a_an")]
    assert suggestions == ["an", "an"]


def test_a_before_acronym():
    # "NASA"/"REST" are read as words starting with a consonant sound -> "a".
    assert "a_an" not in _rules(check_grammar("a NASA mission with a REST API"))


def test_an_herb_flagged_in_australian():
    # Australian English pronounces the "h" in herb, so "an herb" is wrong.
    assert _by_rule(check_grammar("an herb garden"), "a_an")[0]["suggestion"] == "a"


def test_either_sound_not_flagged():
    # "SQL" can be "an SQL" or "a SQL"; neither is flagged.
    assert "a_an" not in _rules(check_grammar("an SQL query and a SQL table"))


# --- Phrase corrections (ported from Harper) ---

def test_phrase_one_to_one():
    issue = _by_rule(check_grammar("And now, without further adieu."), "phrase")[0]
    assert issue["suggestion"] == "further ado"


def test_phrase_eggcorn_payed():
    assert _by_rule(check_grammar("He payed the bill."), "phrase")[0]["suggestion"] == "paid"


def test_phrase_many_to_many_alternatives():
    issue = _by_rule(check_grammar("This is a whole entire thing."), "phrase")[0]
    assert issue["suggestion"] == "a whole"  # "a whole entire" -> "a whole" / "an entire"


def test_phrase_preserves_case():
    issue = _by_rule(check_grammar("Payed in full."), "phrase")[0]
    assert issue["suggestion"] == "Paid"


def test_phrase_word_boundary():
    # "stdin" maps to "standard input"; must not fire inside a longer token.
    assert "phrase" not in _rules(check_grammar("The stdinx variable is unrelated."))


@pytest.mark.parametrize("text,suggestion", [
    ("For all intensive purposes, it is done.", "all intents and purposes"), ("This is a case and point.", "a case in point"),
    ("They are one in the same.", "one and the same"), ("A deep-seeded fear.", "deep-seated"), ("We must tow the line.", "toe the line"),
    ("She towed the line.", "toed the line"), ("TOWED THE LINE", "TOED THE LINE"), ("They are towing the line.", "toeing the line"),
    ("She tows the line on tax.", "toes the line"), ("It peaked my interest.", "piqued my interest"),
    ("We wait with baited breath.", "bated breath"), ("Baited breath.", "Bated breath"),
    ("They rose the question.", "raised the question"), ("The holy grale.", "holy grail"), ("Now a days it rains.", "Nowadays"),
])
def test_common_wrong_phrases_are_flagged(text, suggestion):
    assert [i["suggestion"] for i in _by_rule(check_grammar(text), "phrase")] == [suggestion]


@pytest.mark.parametrize("text", [
    "To all intents and purposes, it is done.", "Take this case and point out the error.", "List a case and point out the error.", "Pick a case and point to the clause.",
    "Tugs tow the line of barges.", "He towed the line behind the boat.", "When rates peaked our interest costs fell.", "They live one in the same street.",
    "Her fear is deep-seated.", "We toe the line.", "They tow the boat.", "Interest peaked in May.", "The hook was baited.",
    "It is now a day late.", "Then arose the question whether costs follow.", "There has arisen the question of costs.",
    "They raised the question.",
])
def test_phrases_that_only_look_wrong_are_not_flagged(text):
    assert "phrase" not in _rules(check_grammar(text)), check_grammar(text)["issues"]


@pytest.mark.parametrize("text", [
    "A unanimous vote.", "It passed by a unanimously agreed motion.", "Sign an MOU today.", "They signed an MOU and a contract.",
    "She is an SES officer.", "He runs an HIV clinic.", "Lodge an FOI request.", "Drive an SUV.", "Read a FAQ or an FAQ.",
    "An unable or unaware person.", "It is a NASA and a NAIDOC Week event.", "A FEE APPLIES.", "A SEA CHANGE.",
])
def test_correct_articles_are_not_flagged(text):
    assert "a_an" not in _rules(check_grammar(text)), check_grammar(text)["issues"]


@pytest.mark.parametrize("text,article", [
    ("It was an unanimous vote.", "a"), ("They signed a MOU.", "an"), ("They filed a FOI request.", "an"),
    ("She is a SES officer.", "an"), ("He was a unable helper.", "an"), ("It is an NASA mission.", "a"),
])
def test_wrong_articles_are_still_flagged(text, article):
    assert [i["suggestion"] for i in _by_rule(check_grammar(text), "a_an")] == [article]


@pytest.mark.parametrize("text", [
    "Visit www.abs.gov.au for the data.", "See https://www.abs.gov.au/census?a=b;c,d for more.", "Go to abs.gov.au today.",
    "Email jo.smith@agency.gov.au today.", "Open file.txt and Annual-Report.v2.pdf now.", "Save the .pdf version.",
    "Section 4.a applies.", "See clause 12.3.b of the Act.", "Bring identification, e.g. a passport.",
    "The U.S. office opens at 9 a.m. daily.", "It uses node.js and ASP.NET today.",
])
def test_punctuation_inside_names_and_addresses_is_not_flagged(text):
    assert check_grammar(text)["ok"], check_grammar(text)["issues"]


@pytest.mark.parametrize("text,rule", [
    ("It ended.Next came rain.", "missing_space_after_punctuation"), ("It ended.next came rain.", "missing_space_after_punctuation"),
    ("Apples,pears and plums.", "missing_space_after_punctuation"), ("Stop!Go now.", "missing_space_after_punctuation"),
    ("In 2024.A new rule began.", "missing_space_after_punctuation"), ("See www.abs.gov.au today.Then call.", "missing_space_after_punctuation"),
    ("It ended .", "space_before_punctuation"), ("It ended. then it rained.", "sentence_capitalisation"),
])
def test_real_punctuation_errors_are_still_flagged(text, rule):
    assert rule in _rules(check_grammar(text))
