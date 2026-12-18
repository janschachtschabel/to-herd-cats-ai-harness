"""The documentation website's page list and its link rewriting (plan zweisprachige
Doku, decision 10; `docs/site/build.py`). The build itself runs in the Pages workflow
with the pinned tools of `docs/site/requirements.txt`; this test needs none of them."""

import importlib.util
import re
import sys
from pathlib import Path
from types import ModuleType

from tests.test_doc_languages import PAIRS

ROOT = Path(__file__).resolve().parents[2]


def _build() -> ModuleType:
    spec = importlib.util.spec_from_file_location("doc_site_build", ROOT / "docs/site/build.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look their module up by name
    spec.loader.exec_module(module)
    return module


site = _build()


def _page(slug: str) -> object:
    return next(page for page in site.PAGES if page.slug == slug)


def test_the_site_holds_every_document_pair_once() -> None:
    assert {page.en: page.de for page in site.PAGES} == PAIRS
    slugs = [page.slug for page in site.PAGES]
    assert len(slugs) == len(set(slugs))
    assert slugs[0] == "index"


def test_menu_names_have_both_languages() -> None:
    for page in site.PAGES:
        assert not page.nav or len(page.nav.split("|")) == 2
    for name, _ in site.SECTIONS.values():
        assert len(name.split("|")) == 2


def test_a_link_to_a_page_of_the_same_language_names_its_slug() -> None:
    usage = _page("usage")
    assert site.rewrite_link(usage, "en", "TOUR.md") == "tour.md"
    assert site.rewrite_link(usage, "en", "SIGN-IN.md#the-first-person") == (
        "sign-in.md#the-first-person"
    )
    assert site.rewrite_link(usage, "de", "RUNDGANG.md") == "tour.md"
    assert site.rewrite_link(_page("index"), "de", "docs/de/KI.md#ki") == "ai.md#ki"


def test_a_link_to_the_other_language_leads_into_the_other_site() -> None:
    tour, index = _page("tour"), _page("index")
    assert site.rewrite_link(tour, "en", "de/RUNDGANG.md") == "../de/tour/"
    assert site.rewrite_link(tour, "de", "../TOUR.md") == "../../tour/"
    assert site.rewrite_link(index, "en", "README.de.md") == "de/"
    assert site.rewrite_link(index, "de", "README.md") == "../"
    assert site.rewrite_link(index, "de", "docs/TOUR.md#setting-up") == "../tour/#setting-up"


def test_pictures_keep_their_place_and_the_rest_goes_to_github() -> None:
    tour, index = _page("tour"), _page("index")
    assert site.rewrite_link(tour, "en", "images/tour/en/01-setup-code.webp") == (
        "images/tour/en/01-setup-code.webp"
    )
    assert site.rewrite_link(tour, "de", "../images/tour/de/01-setup-code.webp") == (
        "images/tour/de/01-setup-code.webp"
    )
    github = f"https://github.com/{site.REPOSITORY}"
    assert site.rewrite_link(index, "en", "docker-compose.yml") == (
        f"{github}/blob/main/docker-compose.yml"
    )
    assert site.rewrite_link(index, "en", "deploy/compose") == f"{github}/tree/main/deploy/compose"
    assert site.rewrite_link(index, "en", "https://example.org/x") == "https://example.org/x"
    assert site.rewrite_link(index, "en", "#installation") == "#installation"


def test_links_inside_code_stay_as_written() -> None:
    text = "See [the tour](docs/TOUR.md).\n\n```\n[x](docs/TOUR.md)\n```\n"
    rewritten = site.rewrite(_page("index"), "en", text)
    assert "[the tour](tour.md)" in rewritten
    assert "[x](docs/TOUR.md)" in rewritten


def test_each_language_carries_only_its_own_tour_pictures() -> None:
    picture = ROOT / "docs/images/tour/de/01-setup-code.webp"
    assert site._ours(picture, "de")
    assert not site._ours(picture, "en")
    assert site._ours(ROOT / "docs/architecture/cluster.svg", "en")


def test_every_relative_link_of_every_page_finds_its_target() -> None:
    """After rewriting, a relative link names a page of the site, a page of the other
    site or a picture that is copied; everything else became an address."""
    slugs = {f"{page.slug}.md" for page in site.PAGES}
    for page in site.PAGES:
        for lang in site.LANGS:
            text = site.rewrite(page, lang, (ROOT / getattr(page, lang)).read_text("utf-8"))
            for match in site.LINK.finditer(text):
                target = match.group(3).partition("#")[0]
                where = (page.slug, lang, target)
                if not target or ":" in target:
                    continue
                if target.endswith(".md"):
                    assert target in slugs, where
                elif target.startswith(("../", "./", "de/")):
                    assert target.endswith("/"), where
                else:
                    assert (ROOT / "docs" / target).is_file(), where


def test_the_pages_workflow_runs_only_pinned_code() -> None:
    """Actions by commit, the site's tools by hash (supply chain, as in ci.yml)."""
    workflow = (ROOT / ".github/workflows/pages.yml").read_text(encoding="utf-8")
    uses = re.findall(r"uses: (\S+)", workflow)
    assert uses
    assert all(re.fullmatch(r"[\w.-]+/[\w.-]+@[0-9a-f]{40}", use) for use in uses), uses
    assert "--require-hashes" in workflow
    pins = (ROOT / "docs/site/requirements.txt").read_text(encoding="utf-8")
    packages = re.findall(r"(?m)^([\w.-]+)==\S+ \\$", pins)
    assert "mkdocs-material" in packages
    assert pins.count("==") == len(packages)
