import pytest

from backend.modules.identity.domain.email import InvalidEmailError, normalize_email


def test_normalizes_case_and_whitespace() -> None:
    assert normalize_email("  Sara.Q@Example.TEST ") == "sara.q@example.test"


@pytest.mark.parametrize("raw", ["", "no-at-sign", "a@b", "two@@example.test", "sp ace@x.test"])
def test_rejects_malformed(raw: str) -> None:
    with pytest.raises(InvalidEmailError):
        normalize_email(raw)
