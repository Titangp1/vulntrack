import hmac
import logging

from flask import Flask, jsonify, request
from config import Config
from database import creer_tables, get_db
from validation import GRAVITES, STATUTS, valider_creation, valider_modification


monSite = Flask(__name__)
monSite.config.from_object(Config)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

log = logging.getLogger("vulntrack")


# Requêtes SQL écrites en entier : aucune n'est construite avec ce qu'envoie le client.

SQL_UNE = """
SELECT id, titre, description, gravite, cible, statut
FROM vulns
WHERE id = ?
"""

SQL_FILTRE = """
SELECT id, titre, description, gravite, cible, statut FROM vulns
WHERE (? IS NULL OR statut = ?) AND (? IS NULL OR gravite = ?)
ORDER BY id
"""

SQL_AJOUT = """
INSERT INTO vulns (titre, description, gravite, cible)
VALUES (?, ?, ?, ?)
"""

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
        return None

    return request.get_json(silent=True)


@monSite.route("/health")
def sante():
    try:
        db = base()
        db.execute("SELECT 1")
        db.close()

    except Exception:
        log.exception("base de données injoignable")
        return jsonify({"statut": "ko"}), 503

    return jsonify({"statut": "ok"})


# ----- Lire (GET) -----

@monSite.route("/vulns", methods=["GET"])
def lister():
    statut = request.args.get("statut") or None
    gravite = request.args.get("gravite") or None

    if statut and statut not in STATUTS:
        return erreur(400, "filtre statut invalide", STATUTS)

    if gravite and gravite not in GRAVITES:
        return erreur(400, "filtre gravite invalide", GRAVITES)

    db = base()

    lignes = db.execute(
        SQL_FILTRE,
        (statut, statut, gravite, gravite)
    ).fetchall()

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
        (
            propre["titre"],
            propre["description"],
            propre["gravite"],
            propre["cible"]
        )
    )

    db.commit()

    ligne = db.execute(
        SQL_UNE,
        (curseur.lastrowid,)
    ).fetchone()

    db.close()

    log.info("vulnérabilité %s créée", ligne["id"])

    return jsonify(dict(ligne)), 201


# ----- Modifier (PATCH) -----

@monSite.route("/vulns/<int:vuln_id>", methods=["PATCH"])
def modifier(vuln_id):
    db = base()

    ligne = db.execute(
        SQL_UNE,
        (vuln_id,)
    ).fetchone()

    if ligne is None:
        db.close()
        return erreur(404, "vulnérabilité introuvable")

    propre, erreurs = valider_modification(
        lire_json(),
        ligne["statut"]
    )

    if erreurs:
        db.close()

        regle = (
            ligne["statut"] == "corrigee"
            or any("passage" in e for e in erreurs)
        )

        return erreur(
            409 if regle else 400,
            "modification refusée",
            erreurs
        )

    champs = [
        "titre",
        "description",
        "gravite",
        "cible",
        "statut"
    ]

    db.execute(
        SQL_MODIF,
        (*[propre.get(c) for c in champs], vuln_id)
    )

    db.commit()

    nouvelle = db.execute(
        SQL_UNE,
        (vuln_id,)
    ).fetchone()

    db.close()

    log.info("vulnérabilité %s modifiée", vuln_id)

    return jsonify(dict(nouvelle))


# ----- Supprimer (DELETE) -----

@monSite.route("/vulns/<int:vuln_id>", methods=["DELETE"])
def supprimer(vuln_id):
    db = base()

    curseur = db.execute(
        SQL_SUPPR,
        (vuln_id,)
    )

    db.commit()
    db.close()

    if curseur.rowcount == 0:
        return erreur(404, "vulnérabilité introuvable")

    log.info("vulnérabilité %s supprimée", vuln_id)

    return "", 204


# ----- Sécurité -----

def cle_valide():
    attendue = monSite.config["API_KEY"]
    recue = request.headers.get("X-API-Key", "")

    return (
        bool(attendue)
        and hmac.compare_digest(
            recue.encode(),
            attendue.encode()
        )
    )


@monSite.before_request
def controle_acces():
    if (
        request.method in ("POST", "PATCH", "PUT", "DELETE")
        and not cle_valide()
    ):
        log.warning("écriture refusée : clé API absente ou fausse")

        return erreur(
            401,
            "clé API manquante ou invalide (en-tête X-API-Key)"
        )

    return None


@monSite.after_request
def entetes_securite(reponse):
    reponse.headers["X-Content-Type-Options"] = "nosniff"
    reponse.headers["X-Frame-Options"] = "DENY"
    reponse.headers["Content-Security-Policy"] = "default-src 'none'"
    reponse.headers["Cache-Control"] = "no-store"

    return reponse


@monSite.errorhandler(404)
def introuvable(_e):
    return erreur(404, "ressource introuvable")


@monSite.errorhandler(405)
def methode_interdite(_e):
    return erreur(405, "méthode non autorisée")


@monSite.errorhandler(413)
def trop_gros(_e):
    return erreur(413, "requête trop volumineuse (16 Ko maximum)")


@monSite.errorhandler(500)
def erreur_interne(_e):
    return erreur(500, "erreur interne du serveur")


# ----- Initialisation de la base de données -----

creer_tables(monSite.config["DATABASE"])


# ----- Démarrage du serveur -----

if __name__ == "__main__":
    monSite.run(
        host="127.0.0.1",
        port=5000
    )