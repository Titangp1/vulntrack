import pytest

from validation import valider_creation, valider_modification

BON = {"titre": "XSS stockée", "gravite": "haute", "cible": "blog"}


def test_creation_valide():
    propre, erreurs = valider_creation(BON)
    assert erreurs == []
    assert propre["description"] == ""


@pytest.mark.parametrize(
    "corps",
    [
        None,
        {"gravite": "haute", "cible": "blog"},
        {**BON, "gravite": "extreme"},
        {**BON, "titre": "ab"},
        {**BON, "cible": 42},
        {**BON, "statut": "corrigee"},
        {**BON, "admin": True},
    ],
)
def test_creation_refusee(corps):
    propre, erreurs = valider_creation(corps)
    assert propre is None and erreurs


def test_transitions():
    assert valider_modification({"statut": "en_cours"}, "ouverte")[1] == []
    assert valider_modification({"statut": "corrigee"}, "en_cours")[1] == []
    assert valider_modification({"statut": "corrigee"}, "ouverte")[1]
    assert valider_modification({"statut": "ouverte"}, "en_cours")[1]
