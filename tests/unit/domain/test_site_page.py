import pytest

from magnify_core.domain.models import SitePage


def test_site_page_keeps_slug_title_and_body():
    page = SitePage(slug="magnify-moments", title="Magnify Moments", body="Texte")

    assert page.slug == "magnify-moments"
    assert page.title == "Magnify Moments"
    assert page.body == "Texte"


@pytest.mark.parametrize("slug", ["", "Avec Espace", "accentué", "-debut"])
def test_site_page_rejects_invalid_slug(slug):
    with pytest.raises(ValueError, match="L'identifiant de la page n'est pas valide."):
        SitePage(slug=slug, title="Titre", body="")


def test_site_page_requires_title():
    with pytest.raises(ValueError, match="Le titre de la page est obligatoire."):
        SitePage(slug="page", title=" ", body="")


def test_site_page_update():
    page = SitePage(slug="page", title="Titre", body="Ancien")

    page.update(title="Nouveau", body="Corps")

    assert page.title == "Nouveau"
    assert page.body == "Corps"
