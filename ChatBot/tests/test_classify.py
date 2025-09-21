from app.classify import classify_text
def test_basic_rules():
    assert classify_text("ASX rises as RBA holds rates") in {"finance"}
    assert classify_text("Socceroos win friendly match") in {"sports"}
