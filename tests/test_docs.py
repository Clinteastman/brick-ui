"""The docs stay true: snippets match the examples, links resolve, every public name is in the API reference, and
no page uses an em dash."""

import importlib
import inspect
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PAGES = sorted([ROOT / "README.md", ROOT / "CONTRIBUTING.md", ROOT / "CHANGELOG.md", ROOT / "llms.txt"] +
               list((ROOT / "docs").glob("*.md")))
MODULES = ["dots", "fonts", "hold", "inputs", "keyboard", "looks", "looks.base", "looks.vfd", "looks.dotmatrix",
           "pacer", "painter", "parts", "pictures", "pixelfont", "settings", "style", "screen", "gpu", "ontop", "glass",
           "live", "native"]


def test_the_pages_are_there():
    names = {page.name for page in PAGES}
    for name in ("api.md", "cookbook.md", "design-rules.md", "llm-guide.md", "looks.md", "colour.md", "dimmer.md",
                 "settings.md", "parts.md", "inputs.md", "dots.md", "pictures.md", "pacer.md", "glass.md",
                 "speed-and-battery.md", "llms.txt", "CONTRIBUTING.md", "CHANGELOG.md"):
        assert name in names


def snippets(page: Path):
    """(file, code) for every code block marked <!-- from examples/x.py --> just above it."""
    text = page.read_text(encoding="utf-8")
    return re.findall(r"<!-- from (\S+) -->\n```python\n(.*?)```", text, re.S)


MARKED = [(page, src, code) for page in PAGES for src, code in snippets(page)]


def test_some_snippets_are_checked():
    assert len(MARKED) >= 5


@pytest.mark.parametrize("page, src, code", MARKED, ids=lambda v: v.name if isinstance(v, Path) else str(v)[:20])
def test_snippet_is_copied_from_its_example(page, src, code):
    assert code in (ROOT / src).read_text(encoding="utf-8"), "%s: the snippet from %s no longer matches" % (
        page.name, src)


def slug(heading: str) -> str:
    """The anchor GitHub makes for a heading."""
    heading = re.sub(r"[`*]", "", heading.strip().lower())
    return re.sub(r"[^\w\- ]", "", heading).replace(" ", "-")


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.name)
def test_links_resolve(page):
    text = page.read_text(encoding="utf-8")
    for target in re.findall(r"\]\(([^)\s]+)\)", text):
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        path, _, anchor = target.partition("#")
        dest = (page.parent / path).resolve() if path else page
        assert dest.exists(), "%s links to %s, which is not there" % (page.name, target)
        if anchor and dest.suffix == ".md":
            heads = re.findall(r"^#+ (.+)$", dest.read_text(encoding="utf-8"), re.M)
            assert anchor in {slug(h) for h in heads}, "%s links to #%s in %s" % (page.name, anchor, dest.name)


@pytest.mark.parametrize("page", PAGES + sorted((ROOT / "examples").glob("*.py")), ids=lambda page: page.name)
def test_no_em_dash(page):
    assert chr(0x2014) not in page.read_text(encoding="utf-8")


def public_names():
    for name in MODULES:
        module = importlib.import_module("brick_ui." + name)
        for attr, obj in vars(module).items():
            if attr.startswith("_") or not (inspect.isfunction(obj) or inspect.isclass(obj)):
                continue
            if obj.__module__ != module.__name__:
                continue
            yield name, attr
            if inspect.isclass(obj):
                for member, value in vars(obj).items():  # methods and properties, not data fields
                    if not member.startswith("_") and isinstance(value, (property, classmethod, staticmethod)) or \
                            inspect.isfunction(value) and not member.startswith("_"):
                        yield name, "%s.%s" % (attr, member)


def test_every_public_name_is_in_the_api_reference():
    api = (ROOT / "docs" / "api.md").read_text(encoding="utf-8")
    missing = []
    for module, name in public_names():
        short = name.split(".")[-1]
        if not re.search(r"`%s[(`]" % re.escape(short), api) and "`%s`" % short not in api:
            missing.append("%s.%s" % (module, name))
    assert not missing, "not in docs/api.md: " + ", ".join(missing)


def test_pages_name_the_current_version():
    from brick_ui import __version__
    assert '`brick_ui.__version__` is `"%s"`' % __version__ in (ROOT / "docs" / "api.md").read_text(encoding="utf-8")
    for page in (ROOT / "llms.txt", ROOT / "docs" / "README.md"):
        assert __version__ in page.read_text(encoding="utf-8"), page.name
