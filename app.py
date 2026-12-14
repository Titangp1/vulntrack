import logging

from flask import Flask, jsonify

from config import Config
from database import creer_tables, get_db

monSite = Flask(__name__)
monSite.config.from_object(Config)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("vulntrack")

SQL_UNE = "SELECT id, titre, description, gravite, cible, statut FROM vulns WHERE id = ?"
SQL_TOUTES = "SELECT id, titre, description, gravite, cible, statut FROM vulns ORDER BY id"


def base():
    return get_db(monSite.config["DATABASE"])


def erreur(code, message, details=None):
    corps = {"erreur": message}
    if details:
        corps["details"] = details
    return jsonify(corps), code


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


creer_tables(monSite.config["DATABASE"])

if __name__ == "__main__":
    monSite.run(host="127.0.0.1", port=5000)
