import logging

from flask import Flask, jsonify, request

from config import Config
from database import creer_tables, get_db
from validation import valider_creation, valider_modification

monSite = Flask(__name__)
monSite.config.from_object(Config)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("vulntrack")

SQL_UNE = "SELECT id, titre, description, gravite, cible, statut FROM vulns WHERE id = ?"
SQL_TOUTES = "SELECT id, titre, description, gravite, cible, statut FROM vulns ORDER BY id"
SQL_AJOUT = "INSERT INTO vulns (titre, description, gravite, cible) VALUES (?, ?, ?, ?)"
SQL_MODIF = """
    UPDATE vulns SET
        titre = COALESCE(?, titre),
        description = COALESCE(?, description),
        gravite = COALESCE(?, gravite),
        cible = COALESCE(?, cible),
        statut = COALESCE(?, statut)
    WHERE id = ?
"""
SQL_SUPPR = "DELETE FROM vulns WHERE id = ?"


def base():
    return get_db(monSite.config["DATABASE"])


def erreur(code, message, details=None):
    corps = {"erreur": message}
    if details:
        corps["details"] = details
    return jsonify(corps), code


def lire_json():
    if not request.is_json:
        return {}
    return request.get_json(silent=True)


@monSite.route("/health")
def sante():
    return jsonify({"statut": "ok"})


# ----- Lire (GET) -----
@monSite.route("/vulns", methods=["GET"])
def lister():
    db = base()
    lignes = db.execute(SQL_TOUTES).fetchall()
    db.close()
    return jsonify([dict(ligne) for ligne in lignes])


@monSite.route("/vulns/<int:vuln_id>", methods=["GET"])
def detail(vuln_id):
    db = base()
    ligne = db.execute(SQL_UNE, (vuln_id,)).fetchone()
    db.close()
    if ligne is None:
        return erreur(404, "vulnérabilité introuvable")
    return jsonify(dict(ligne))


# ----- Créer (POST) -----
@monSite.route("/vulns", methods=["POST"])
def creer():
    propre, erreurs = valider_creation(lire_json())
    if erreurs:
        return erreur(400, "données invalides", erreurs)
    db = base()
    curseur = db.execute(
        SQL_AJOUT,
        (propre["titre"], propre["description"], propre["gravite"], propre["cible"]),
    )
    db.commit()
    ligne = db.execute(SQL_UNE, (curseur.lastrowid,)).fetchone()
    db.close()
    log.info("vulnérabilité %s créée", ligne["id"])
    return jsonify(dict(ligne)), 201


# ----- Modifier (PATCH) -----
@monSite.route("/vulns/<int:vuln_id>", methods=["PATCH"])
def modifier(vuln_id):
    db = base()
    ligne = db.execute(SQL_UNE, (vuln_id,)).fetchone()
    if ligne is None:
        db.close()
        return erreur(404, "vulnérabilité introuvable")

    propre, erreurs = valider_modification(lire_json(), ligne["statut"])
    if erreurs:
        db.close()
        regle = ligne["statut"] == "corrigee" or any("passage" in e for e in erreurs)
        return erreur(409 if regle else 400, "modification refusée", erreurs)

    champs = ["titre", "description", "gravite", "cible", "statut"]
    db.execute(SQL_MODIF, (*[propre.get(c) for c in champs], vuln_id))
    db.commit()
    nouvelle = db.execute(SQL_UNE, (vuln_id,)).fetchone()
    db.close()
    log.info("vulnérabilité %s modifiée", vuln_id)
    return jsonify(dict(nouvelle))


# ----- Supprimer (DELETE) -----
@monSite.route("/vulns/<int:vuln_id>", methods=["DELETE"])
def supprimer(vuln_id):
    db = base()
    curseur = db.execute(SQL_SUPPR, (vuln_id,))
    db.commit()
    db.close()
    if curseur.rowcount == 0:
        return erreur(404, "vulnérabilité introuvable")
    log.info("vulnérabilité %s supprimée", vuln_id)
    return "", 204


creer_tables(monSite.config["DATABASE"])

if __name__ == "__main__":
    monSite.run(host="127.0.0.1", port=5000)
