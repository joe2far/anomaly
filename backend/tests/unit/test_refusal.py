"""Refusal layer — verifies the out-of-scope categories block AOI submission."""

import pytest

from anomaly.refusal import check_refusal


@pytest.mark.parametrize(
    "text",
    [
        "looking for human remains",
        "find a missing person",
        "I'm metal-detecting next weekend, where should I go",
        "want to dig for treasure on this site",
        "surveillance of a specific vehicle",
        "facial recognition of someone in the photo",
        "target this private residence",
        "find evidence of a crime",
    ],
)
def test_refusal_triggers(text: str):
    r = check_refusal("AOI label", text)
    assert r is not None, f"should have refused: {text!r}"


@pytest.mark.parametrize(
    "text",
    [
        "Rathcroghan trial AOI",
        "Galway pasture upland",
        "Test the pipeline over a known ringfort area",
        "",
    ],
)
def test_refusal_does_not_trigger_on_normal_text(text: str):
    assert check_refusal("ok label", text) is None


def test_refusal_message_includes_authority():
    r = check_refusal("trial", "looking for human remains")
    assert r is not None
    assert "Garda" in r.message or "PSNI" in r.message
