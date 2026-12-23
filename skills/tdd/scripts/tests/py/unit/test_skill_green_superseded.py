"""Case for GREEN.md's Green step routing a SUPERSEDED:-only develop-green report, read as text (#2254)."""
import pathlib

GREEN_MD = pathlib.Path(__file__).resolve().parents[4] / "GREEN.md"
HEADING = "## Green — minimum implementation (developer leaf), then verify-green (blind)"


def _green():
    text = GREEN_MD.read_text(encoding="utf-8")
    return " ".join(text[text.index(HEADING):].split())


def test_2254_a_green_report_naming_a_superseded_case_alone_goes_through_wrong_test_route_to_a_free_red_contradicted_reroute():
    green = _green()
    assert "`$S/wrong-test-route.sh --spec .tdd/issue-<n>-spec.md .tdd/develop-green.out '<target-test-id>'`" in green, "Green has no wrong-test-route.sh call"
    assert "`red-contradicted`" in green, "Green lacks `red-contradicted`"
