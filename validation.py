GRAVITES = ["faible", "moyenne", "haute", "critique"]
STATUTS = ["ouverte", "en_cours", "corrigee"]

# Seul chemin autorisé : ouverte -> en_cours -> corrigee
TRANSITIONS = {
    "ouverte": ["en_cours"],
    "en_cours": ["corrigee"],
    "corrigee": [],
}

# Champ : (longueur minimale, longueur maximale)
LONGUEURS = {
    "titre": (3, 100),
    "description": (0, 1000),
    "cible": (2, 100),
}


def verifier_texte(nom, valeur, erreurs):
    mini, maxi = LONGUEURS[nom]
    if not isinstance(valeur, str):
        erreurs.append(f"{nom} doit être un texte")
        return None
    valeur = valeur.strip()
    if len(valeur) < mini or len(valeur) > maxi:
        erreurs.append(f"{nom} doit faire entre {mini} et {maxi} caractères")
        return None
    return valeur


def verifier_gravite(valeur, erreurs):
    if valeur not in GRAVITES:
        erreurs.append("gravite doit valoir : " + ", ".join(GRAVITES))
        return None
    return valeur


def valider_creation(donnees):
    erreurs = []
    if not isinstance(donnees, dict):
        return None, ["le corps doit être un objet JSON"]

    inconnus = set(donnees) - {"titre", "description", "gravite", "cible"}
    if inconnus:
        erreurs.append("champs non autorisés : " + ", ".join(sorted(inconnus)))

    for champ in ["titre", "gravite", "cible"]:
        if champ not in donnees:
            erreurs.append(f"{champ} est obligatoire")

    if erreurs:
        return None, erreurs

    propre = {
        "titre": verifier_texte("titre", donnees["titre"], erreurs),
        "description": verifier_texte("description", donnees.get("description", ""), erreurs),
        "gravite": verifier_gravite(donnees["gravite"], erreurs),
        "cible": verifier_texte("cible", donnees["cible"], erreurs),
    }

    if erreurs:
        return None, erreurs
    return propre, []


def valider_modification(donnees, statut_actuel):
    erreurs = []
    if not isinstance(donnees, dict) or not donnees:
        return None, ["le corps doit être un objet JSON non vide"]

    if statut_actuel == "corrigee":
        return None, ["une vulnérabilité corrigée ne peut plus être modifiée"]

    inconnus = set(donnees) - {"titre", "description", "gravite", "cible", "statut"}
    if inconnus:
        erreurs.append("champs non autorisés : " + ", ".join(sorted(inconnus)))

    propre = {}
    for champ in ["titre", "description", "cible"]:
        if champ in donnees:
            propre[champ] = verifier_texte(champ, donnees[champ], erreurs)

    if "gravite" in donnees:
        propre["gravite"] = verifier_gravite(donnees["gravite"], erreurs)

    if "statut" in donnees:
        nouveau = donnees["statut"]
        if nouveau not in STATUTS:
            erreurs.append("statut doit valoir : " + ", ".join(STATUTS))
        elif nouveau != statut_actuel and nouveau not in TRANSITIONS[statut_actuel]:
            erreurs.append(f"passage interdit : {statut_actuel} -> {nouveau}")
        else:
            propre["statut"] = nouveau

    if erreurs:
        return None, erreurs
    return propre, []
