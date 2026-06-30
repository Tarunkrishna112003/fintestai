from fintestai.generator import deterministic_ai_test_cases


def test_generated_cases_have_unique_names() -> None:
    cases = deterministic_ai_test_cases()
    names = [case.name for case in cases]
    assert len(names) == len(set(names))
    assert len(cases) >= 8
