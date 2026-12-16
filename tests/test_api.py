# ---------- Fonctionnement normal (CRUD) ----------


def test_sante(client):
    reponse = client.get("/health")
    assert reponse.status_code == 200
    assert reponse.get_json() == {"statut": "ok"}


def test_liste_vide(client):
    assert client.get("/vulns").get_json() == []


def test_creer(vuln):
    assert vuln["id"] == 1
    assert vuln["statut"] == "ouverte"


def test_detail(client, vuln):
    reponse = client.get(f"/vulns/{vuln['id']}")
    assert reponse.status_code == 200
    assert reponse.get_json()["titre"] == "Injection SQL sur /login"


def test_modifier(client, auth, vuln):
    reponse = client.patch(f"/vulns/{vuln['id']}", json={"titre": "SQLi sur /login"}, headers=auth)
    assert reponse.status_code == 200
    assert reponse.get_json()["titre"] == "SQLi sur /login"


def test_cycle_de_vie(client, auth, vuln):
    url = f"/vulns/{vuln['id']}"
    assert client.patch(url, json={"statut": "en_cours"}, headers=auth).status_code == 200
    assert client.patch(url, json={"statut": "corrigee"}, headers=auth).status_code == 200


def test_supprimer(client, auth, vuln):
    assert client.delete(f"/vulns/{vuln['id']}", headers=auth).status_code == 204
    assert client.get(f"/vulns/{vuln['id']}").status_code == 404


# ---------- Règles de gestion ----------


def test_pas_de_saut_de_statut(client, auth, vuln):
    reponse = client.patch(f"/vulns/{vuln['id']}", json={"statut": "corrigee"}, headers=auth)
    assert reponse.status_code == 409


def test_corrigee_est_figee(client, auth, vuln):
    url = f"/vulns/{vuln['id']}"
    client.patch(url, json={"statut": "en_cours"}, headers=auth)
    client.patch(url, json={"statut": "corrigee"}, headers=auth)
    assert client.patch(url, json={"titre": "Nouveau titre"}, headers=auth).status_code == 409


def test_introuvable(client, auth):
    assert client.get("/vulns/999").status_code == 404
    assert client.delete("/vulns/999", headers=auth).status_code == 404
