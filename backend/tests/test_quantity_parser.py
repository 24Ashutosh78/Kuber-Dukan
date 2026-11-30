from app.services.quantity_parser import parse_quantity, extract_latest_quantity

def test_hindi_fraction_words():
    cases = [("dedh kilo chini", 1.5), ("dhai kilo chawal", 2.5),
             ("aadha kilo dal", 0.5), ("paav kilo chai", 0.25),
             ("750 gram chini", 0.75)]
    for phrase, expected in cases:
        parsed = parse_quantity(phrase)
        assert parsed is not None
        assert parsed.normalized_value == expected

def test_latest_correction_wins():
    result = extract_latest_quantity("2 kilo chini nahi, 1.5 kilo chini")
    assert result["corrected"]
    assert result["quantity"]["normalized_value"] == 1.5
    assert result["previous_quantity"]["normalized_value"] == 2.0
