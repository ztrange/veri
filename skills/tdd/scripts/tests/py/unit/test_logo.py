"""veri's mark, docs/logo.svg."""
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[6]
LOGO = ROOT / "docs" / "logo.svg"

SOURCE = """\
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" role="img" aria-label="veri">
  <rect width="32" height="32" rx="7" fill="#171a20"/>
  <path d="M7.5 9 14.5 23.5" fill="none" stroke="#f87171" stroke-width="4.5" stroke-linecap="round"/>
  <path d="M14.5 23.5 24.5 7.5" fill="none" stroke="#4ade80" stroke-width="4.5" stroke-linecap="round"/>
</svg>"""


def test_the_logo_is_the_given_self_contained_svg():
    assert LOGO.is_file()
    text = LOGO.read_bytes().decode()
    assert text.removesuffix("\n") == SOURCE
    root = ElementTree.fromstring(text)
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
    assert root.get("viewBox") == "0 0 32 32"
    references = [(name, value) for element in root.iter() for name, value in element.attrib.items()
                  if name.endswith(("href", "src")) or "url(" in value or "://" in value]
    assert references == []
