import os
import sys
import tempfile

import pytest

# Les tests importent app.py depuis la racine du projet.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Avant d'importer app.py : la base par défaut va dans un dossier temporaire.
os.environ["DATABASE"] = os.path.join(tempfile.mkdtemp(), "import.sqlite")

CLE = "cle-de-test"


@pytest.fixture
def client(tmp_path):
    """Un client HTTP de test, avec une base vide pour chaque test."""
    from app import monSite
    from database import creer_tables

    monSite.config["DATABASE"] = str(tmp_path / "test.sqlite")
    monSite.config["API_KEY"] = CLE
    creer_tables(monSite.config["DATABASE"])
    return monSite.test_client()


@pytest.fixture
def auth():
    return {"X-API-Key": CLE}


@pytest.fixture
def vuln(client, auth):
    """Crée une vulnérabilité et renvoie sa fiche."""
    corps = {"titre": "Injection SQL sur /login", "gravite": "critique", "cible": "intranet"}
    return client.post("/vulns", json=corps, headers=auth).get_json()
