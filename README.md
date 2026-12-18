<div align="center">

# VulnTrack

**L'API REST qui suit les failles de sécurité d'un parc informatique, de leur découverte à leur correction.**

Projet de groupe · UE DevSecOps · GCS1 · Guardia Cybersecurity School

![Version](https://img.shields.io/badge/version-0.7.0-1f6feb?style=flat-square)
![Statut](https://img.shields.io/badge/statut-en%20d%C3%A9veloppement-orange?style=flat-square)
![Avancement](https://img.shields.io/badge/avancement-~60%25-orange?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1.3-000000?style=flat-square&logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?style=flat-square&logo=sqlite&logoColor=white)
![Tests](https://img.shields.io/badge/tests-19%20r%C3%A9ussis-2ea44f?style=flat-square&logo=pytest&logoColor=white)
![Couverture](https://img.shields.io/badge/couverture-93%25-2ea44f?style=flat-square)
![Conventional Commits](https://img.shields.io/badge/Conventional%20Commits-1.0.0-FE5196?style=flat-square&logo=conventionalcommits&logoColor=white)

[Présentation](#présentation) · [Fonctionnement](#fonctionnement) · [Lancement](#lancement) · [Tests](#tests-et-qualité) · [Sécurité](#sécurité) · [Avancement](#avancement) · [Versions](#versions) · [Équipe](#équipe-et-organisation)

</div>

---

## Présentation

Quand un audit trouve une faille, il faut la noter, la confier à quelqu'un et vérifier qu'elle est bien corrigée. **VulnTrack** centralise ce suivi : on déclare une vulnérabilité dans l'API, quelqu'un la prend en charge, puis elle est marquée corrigée.

Chaque vulnérabilité a :

| Champ | Exemple | Règle |
|:--|:--|:--|
| `id` | `1` | Donné automatiquement par la base |
| `titre` | Injection SQL sur /login | Obligatoire, 3 à 100 caractères |
| `description` | Le paramètre user n'est pas filtré | Facultative, 1 000 caractères au plus |
| `gravite` | `critique` | `faible`, `moyenne`, `haute` ou `critique` |
| `cible` | intranet | Le système touché, 2 à 100 caractères |
| `statut` | `ouverte` | Suit le cycle ci-dessous |

### Le cycle des statuts

```mermaid
stateDiagram-v2
    direction LR
    [*] --> ouverte : POST /vulns
    ouverte --> en_cours : PATCH
    en_cours --> corrigee : PATCH
    corrigee --> [*]
```

- Une vulnérabilité naît toujours **`ouverte`**.
- Elle passe **`en_cours`** avant d'être **`corrigee`** : pas de saut d'étape, pas de retour en arrière.
- Une vulnérabilité **`corrigee`** est figée : plus aucune modification.

> Le projet répond au cahier des charges de l'UE3-3 (sujet libre) : une API REST en Python avec au moins un GET, un POST, un PUT ou PATCH et un DELETE, des données persistantes, des tests, Docker, et une CI avec 3 contrôles qualité et 3 contrôles sécurité.

## Fonctionnement

```mermaid
flowchart LR
    C["Client<br/>(navigateur, PowerShell, tests)"] -->|HTTP + JSON| A["app.py<br/>routes Flask"]
    A -.->|"écriture ?"| K{"Clé API<br/>X-API-Key"}
    K -->|absente ou fausse| E["401"]
    A --> V["validation.py<br/>contrôle des données"]
    A --> D["database.py<br/>requêtes SQL"]
    D --> B[("SQLite<br/>instance/vulntrack.sqlite")]
```

1. Le client envoie une requête HTTP, avec un corps JSON pour créer ou modifier. Pour écrire (`POST`, `PATCH`, `DELETE`), il doit aussi envoyer la clé API dans l'en-tête `X-API-Key`, sinon l'API répond 401 avant même de lire la requête.
2. `app.py` reçoit la requête et fait vérifier les données par `validation.py` : types, longueurs, valeurs autorisées, champs inconnus, règles de statut.
3. Si tout est bon, `database.py` exécute une requête SQL paramétrée sur la base SQLite.
4. L'API répond en JSON, avec le bon code HTTP et des en-têtes de sécurité.

### Les routes

| Méthode | Route | Rôle | Codes possibles |
|:--|:--|:--|:--|
| `GET` | `/health` | L'API et la base répondent-elles ? | 200, 503 |
| `GET` | `/vulns` | Liste, filtrable : `?statut=ouverte`, `?gravite=critique` ou les deux | 200, 400 |
| `GET` | `/vulns/<id>` | Détail d'une vulnérabilité | 200, 404 |
| `POST` 🔑 | `/vulns` | Déclarer une vulnérabilité | 201, 400, 401, 413 |
| `PATCH` 🔑 | `/vulns/<id>` | Modifier un champ ou faire avancer le statut | 200, 400, 401, 404, 409, 413 |
| `DELETE` 🔑 | `/vulns/<id>` | Supprimer | 204, 401, 404 |

🔑 : clé API obligatoire, dans l'en-tête `X-API-Key`.

| Code | Signification ici |
|:--|:--|
| **200** OK | Lecture ou modification réussie |
| **201** Created | Vulnérabilité créée : la réponse contient la fiche complète, avec son `id` |
| **204** No Content | Suppression réussie, rien à renvoyer |
| **400** Bad Request | Donnée invalide : titre trop court, gravité inconnue, champ non autorisé… |
| **401** Unauthorized | Écriture sans clé API, ou avec une mauvaise clé |
| **404** Not Found | Cet `id` ou cette route n'existe pas |
| **405** Method Not Allowed | Méthode non prévue sur cette route |
| **409** Conflict | Contraire aux règles : saut de statut, ou vulnérabilité déjà corrigée |
| **413** Payload Too Large | Requête de plus de 16 Ko |
| **503** Service Unavailable | `/health` : la base ne répond pas |

Toutes les erreurs, y compris 404, 405, 413 et 500, ont la même forme JSON (jamais de page HTML ni de trace Python) :

```json
{
  "erreur": "données invalides",
  "details": ["gravite doit valoir : faible, moyenne, haute, critique"]
}
```

### Les fichiers

```text
vulntrack/
├── app.py                 les routes de l'API
├── validation.py          le contrôle des données reçues
├── database.py            la connexion SQLite et la création de la table
├── config.py              les réglages : chemin de la base, clé API (lue dans .env), taille maximale
├── requirements.txt       la dépendance de l'application : Flask
├── requirements-dev.txt   les outils de test, de qualité et de sécurité
├── pyproject.toml         les réglages de black, pytest et bandit
├── .flake8                les réglages de flake8
├── tests/
│   ├── conftest.py        les fixtures : client de test, base neuve pour chaque test
│   ├── test_api.py        les tests des routes et des règles de gestion
│   └── test_validation.py les tests unitaires de la validation
└── instance/              la base SQLite, créée au lancement (ignorée par Git)
```

## Lancement

Il faut **Python 3.12 ou plus récent** et **Git**. Les commandes sont pour PowerShell (Windows).

```powershell
git clone https://github.com/Titangp1/vulntrack.git
cd vulntrack
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt python-dotenv
"API_KEY=une-cle-longue-et-aleatoire" | Out-File -Encoding utf8 .env
python app.py
```

L'API écoute sur <http://127.0.0.1:5000>. Ouvrir <http://127.0.0.1:5000/health> doit afficher `{"statut": "ok"}`. La base `instance/vulntrack.sqlite` est créée au premier lancement, et ses données sont gardées d'un lancement à l'autre. **Ctrl + C** arrête le serveur.

### Essayer l'API

Dans un deuxième terminal, pendant que `python app.py` tourne :

```powershell
$url = "http://127.0.0.1:5000"
$cle = @{ "X-API-Key" = "une-cle-longue-et-aleatoire" }   # la même que dans .env

# Créer
$corps = '{"titre": "Injection SQL sur /login", "gravite": "critique", "cible": "intranet"}'
Invoke-RestMethod -Method Post -Uri "$url/vulns" -ContentType "application/json" -Body $corps -Headers $cle

# Lire
Invoke-RestMethod "$url/vulns"
Invoke-RestMethod "$url/vulns/1"
Invoke-RestMethod "$url/vulns?statut=ouverte&gravite=critique"

# Faire avancer le statut
Invoke-RestMethod -Method Patch -Uri "$url/vulns/1" -ContentType "application/json" -Body '{"statut": "en_cours"}' -Headers $cle

# Supprimer
Invoke-RestMethod -Method Delete -Uri "$url/vulns/1" -Headers $cle
```

Réponse à la création :

```json
{
  "id": 1,
  "titre": "Injection SQL sur /login",
  "description": "",
  "gravite": "critique",
  "cible": "intranet",
  "statut": "ouverte"
}
```

> **Avec Docker** (version 0.8.0, branche `featur`, pas encore fusionnée dans `develop`) :
>
> ```powershell
> Copy-Item .env.example .env
> docker compose up -d --build
> ```
>
> L'API tourne alors avec **gunicorn** sur `http://127.0.0.1:5000`, sous un utilisateur sans droits root. La base SQLite est gardée dans le volume `vulntrack-data`.

## Tests et qualité

```powershell
pip install -r requirements-dev.txt
black --check .
flake8
pytest --cov=. --cov-fail-under=80
bandit -c pyproject.toml -r . -ll
pip-audit -r requirements.txt
```

| Outil | Rôle | Contrôle | Résultat actuel |
|:--|:--|:--|:--|
| **pytest** + pytest-cov | Lance les tests et mesure la part de code testée | Qualité | **19 tests réussis**, couverture **93 %** (80 % exigés). Les nouveautés de la 0.7.0 n'ont pas encore de tests |
| **black** | Formate le code toujours de la même façon | Qualité | ⚠️ 2 fichiers à reformater (`app.py`, `config.py`) |
| **flake8** | Repère les erreurs : import inutile, variable jamais utilisée… | Qualité | ⚠️ 4 remarques (lignes vides, fin de fichier) dans `app.py` et `config.py` |
| **bandit** | Cherche les failles dans le code Python (SAST) | Sécurité | *No issues identified* |
| **pip-audit** | Cherche les vulnérabilités connues (CVE) des dépendances (SCA) | Sécurité | *No known vulnerabilities found* |
| **gitleaks** | Cherche les secrets commités dans l'historique Git | Sécurité | Prévu avec la CI (0.9.0) |

**Ce que vérifient les tests :**

| Groupe | Ce qui est vérifié | Pourquoi |
|:--|:--|:--|
| CRUD (7 tests) | `/health`, liste vide, création, détail, modification, cycle complet, suppression | Une modification du code ne doit rien casser |
| Règles de gestion (3 tests) | Pas de saut de statut, une vulnérabilité corrigée reste figée, 404 sur un `id` inconnu | Ce sont les règles métier du sujet |
| Validation (9 cas) | Une création valide, 7 corps invalides refusés (champ manquant, gravité inconnue, titre trop court, mauvais type, `statut` imposé, champ `admin`…), les transitions de statut | C'est la première barrière contre les données dangereuses |

Chaque test reçoit une **base neuve et vide** dans un dossier temporaire : les tests ne touchent jamais la vraie base et ne dépendent pas les uns des autres.

## Sécurité

| Menace | Ce qui la bloque | OWASP |
|:--|:--|:--|
| Injection SQL | Requêtes écrites en entier avec des `?` (paramétrées) : une valeur reçue n'est jamais du code SQL | A03 |
| Données invalides ou piégées | `validation.py` : types, longueurs, listes blanches de valeurs | A04 |
| Affectation de masse | Les champs inconnus sont refusés : impossible d'imposer `"statut": "corrigee"` ou `"admin": true` à la création | A04 |
| Contournement des règles | Les transitions de statut sont vérifiées, et la base refuse elle aussi toute valeur interdite (`CHECK`) : défense en profondeur | A04 |
| Écriture par n'importe qui | Clé API obligatoire pour `POST`, `PATCH` et `DELETE` (401 sinon), comparée en temps constant (`hmac.compare_digest`) | A01 |
| Console de débogage exposée | Jamais `debug=True` ; le serveur n'écoute que sur `127.0.0.1` | A05 |
| Fuite d'informations | Erreurs toujours en JSON, sans trace Python ; en-têtes `X-Content-Type-Options`, `X-Frame-Options`, `Content-Security-Policy`, `Cache-Control: no-store` | A05 |
| Requêtes géantes | Taille limitée à 16 Ko (413) | A04 |
| Dépendances vulnérables | Versions épinglées, vérifiées par pip-audit | A06 |
| Secrets dans le dépôt | `.env` ignoré par Git ; gitleaks prévu dans la CI | A07 |

> **À corriger :**
> - le fichier `.env` a été commité (`fdcd469`) malgré le `.gitignore`. Il faut le retirer du dépôt (`git rm --cached .env`) et changer la clé, car elle reste dans l'historique ;
> - `python-dotenv` est utilisé par `config.py` mais absent de `requirements.txt` : une installation neuve plante au lancement ;
> - il manque les tests de la clé API, des en-têtes et des filtres.

## Monitoring

Pour vérifier que l'API fonctionne :

- **`GET /health`** essaie une requête sur la base : `{"statut": "ok"}` si tout va bien, `{"statut": "ko"}` et le code 503 si la base ne répond pas.
- **Les tentatives d'écriture refusées** sont tracées : `WARNING écriture refusée : clé API absente ou fausse`.
- **Les logs** du terminal tracent chaque action, avec la date et l'heure :

```text
2026-12-16 10:12:03,481 INFO vulnérabilité 1 créée
2026-12-16 10:12:09,127 INFO vulnérabilité 1 modifiée
2026-12-16 10:12:15,902 INFO vulnérabilité 1 supprimée
```

Avec Docker (0.8.0), un `HEALTHCHECK` appelle `/health` toutes les 30 s : `docker ps` affiche alors l'état `healthy` du conteneur, et `docker compose logs` montre les logs et chaque requête reçue.

## Programmation assistée par IA

Une partie du code a été écrite avec l'aide d'un assistant IA (Claude). Les commits concernés le disent dans leur message (`Co-Authored-By`). Le code proposé passe par les mêmes tests et les mêmes outils que le reste. L'analyse détaillée (ce que l'IA a proposé, ce qui a été vérifié ou corrigé) sera dans `docs/ia-assistee.md` (jalons 5 et 6 du cahier des charges).

## Avancement

**Le projet est fait à environ 60 %** (au 18 décembre 2026). L'API, ses tests et la sécurité sont en place, Docker est écrit (en attente de fusion) ; il reste à corriger quelques points, puis la CI/CD et les livrables finaux.

| Partie | Poids | Avancement |
|:--|:--:|:--|
| API CRUD et règles de gestion | 25 % | ██████████ 100 % |
| Tests et qualité | 15 % | ███████░░░ 70 % (reste les tests de sécurité ; black et flake8 à repasser) |
| Sécurité (clé API, en-têtes, limites) | 15 % | ████████░░ 80 % (fait ; reste à retirer `.env` du dépôt) |
| Docker | 10 % | ████████░░ 80 % (écrit sur `featur`, reste à tester et fusionner) |
| CI/CD et Docker Hub | 15 % | ░░░░░░░░░░ 0 % |
| Organisation, Git et README | 10 % | ████████░░ 80 % |
| Audit, rapport sur l'IA, soutenance | 10 % | ░░░░░░░░░░ 0 % |

> Calcul : chaque partie compte selon son poids, soit 25 + 15 × 0,7 + 15 × 0,8 + 10 × 0,8 + 10 × 0,8 ≈ 64 %, arrondi à 60 % tant que les points à corriger restent ouverts. C'est une estimation de l'équipe, pas une note.

## Versions

Le projet suit le [versionnage sémantique](https://semver.org/lang/fr/) : `MAJEUR.MINEUR.CORRECTIF`. Tant que la version est en `0.x`, l'API se construit ; la **1.0.0** sera la première version complète, fusionnée dans `main`.

| Version | Date | Contenu | Commits |
|:--|:--|:--|:--|
| ✅ **0.7.0** | 17 déc. 2026 | **Sécurité** : clé API pour les écritures, erreurs JSON, en-têtes de sécurité, limite de 16 Ko, filtres `?statut=` et `?gravite=`, `/health` qui teste la base | `fdcd469` → `4fc46f0` |
| ✅ **0.6.0** | 16 déc. 2026 | **Tests et qualité** : 19 tests, couverture 96 %, black, flake8, bandit, pip-audit | `255cba6` → `2c2328d` |
| ✅ **0.5.0** | 16 déc. 2026 | **Supprimer** : `DELETE /vulns/<id>`. Le CRUD est complet | `1f8a7d4` |
| ✅ **0.4.0** | 15 déc. 2026 | **Modifier** : `PATCH /vulns/<id>` et cycle des statuts (409 si saut de statut ou vulnérabilité corrigée) | `89026b7` |
| ✅ **0.3.0** | 14 déc. 2026 | **Créer** : `POST /vulns` et validation des entrées (`validation.py`) | `eb1304f` |
| ✅ **0.2.0** | 14 déc. 2026 | **Lire** : base SQLite, `GET /vulns` et `GET /vulns/<id>` | `edc497a` → `660ad3d` |
| ✅ **0.1.0** | 7 déc. 2026 | **Squelette** : application Flask et route `/health` | `539b327` |

**Prochaines versions :**

| Version | Prévue | Contenu | Responsable |
|:--|:--|:--|:--|
| ⏳ 0.7.1 | vacances | **Correctifs** : retirer `.env` du dépôt, ajouter `python-dotenv`, black et flake8, tests de la sécurité et des filtres | Gino, Mehdi |
| 🔄 0.8.0 | en cours | **Docker** : image sans root, gunicorn, `docker compose`, volume pour la base, healthcheck. Poussé sur la branche `featur` (`e940048`), à fusionner dans `develop` | Raphaël |
| ⏳ 0.9.0 | vacances | **CI/CD** : GitHub Actions (3 contrôles qualité, 3 contrôles sécurité), image poussée sur Docker Hub | Raphaël |
| ⏳ **1.0.0** | 7 janv. 2027 | Audit de sécurité, rapport sur l'IA, pull request `develop → main`, tag `v1.0.0` | Tous |

## Équipe et organisation

| Membre | GitHub | Responsable de |
|:--|:--|:--|
| **Tristan** | [Titangp1](https://github.com/Titangp1) | Dépôt et organisation, base de l'API, lecture et suppression (GET, DELETE), README, version finale |
| **Gino** | [grocca-dev](https://github.com/grocca-dev) | Validation, création et modification (POST, PATCH), sécurité, audit |
| **Mehdi** | [Raouchte](https://github.com/Raouchte) | Tests, qualité et sécurité du code, rapport sur l'IA |
| **Raphaël** | [rbaude-a11y](https://github.com/rbaude-a11y) | Docker, CI/CD, Docker Hub et monitoring |

**Comment on travaille :**

- **Branches** : on travaille sur `develop`. `main` ne reçoit que des versions qui marchent, par une **pull request** relue et approuvée par un autre membre.
- **`main` protégée** (règle `protection-main`) : pull request obligatoire avec 1 approbation, suppression et `push --force` interdits, fusion en mode *Merge* uniquement, pour garder tous les commits visibles.
- **Commits** au format [Conventional Commits](https://www.conventionalcommits.org/fr/v1.0.0/) : `feat(api): …`, `test: …`, `style: …`, `build: …`. Chacun commite son propre travail.
- **Suivi des tâches** : un [GitHub Project](https://github.com/users/Titangp1/projects/1) (réservé aux membres du groupe), une carte par étape, assignée à son responsable.
- **Relecture** : chacun relit le travail d'un autre (Tristan → Gino → Mehdi → Raphaël → Tristan).

## Problèmes rencontrés et solutions

| Problème | Solution |
|:--|:--|
| `fatal: not a git repository` au premier `git add` | La commande était lancée hors du dossier cloné : se placer d'abord dans le dossier, avec `cd vulntrack` |
| L'invitation au dépôt d'un membre a expiré sans être acceptée | Les invitations GitHub durent 7 jours : invitation renvoyée, et acceptée le jour même |
| Fichiers sans ligne vide finale, signalés par flake8 (W292) | Réglage *Files: Insert Final Newline* dans VS Code, et passage de black sur tout le code |
| `app.py` partagé entre deux membres : risque de conflit Git | Règle du groupe : `git pull` avant chaque séance, et un seul membre à la fois sur `app.py` |
| Les tests ne doivent pas toucher la vraie base | Une fixture pytest crée une base neuve dans un dossier temporaire pour chaque test |

## Améliorations possibles

- Ajouter une **date de création et de mise à jour** à chaque vulnérabilité.
- Garder un **historique** des actions : qui a fait quoi, et quand.
- Ajouter un **score CVSS** et une date limite de correction selon la gravité.
- **Paginer** `GET /vulns` quand la liste devient longue.
- Remplacer la clé unique par des **comptes et des rôles** (lecteur, analyste, administrateur).
- **Limiter le débit** des requêtes, contre le brute force sur la clé API.

---

<div align="center"><sub>VulnTrack v0.7.0 · Groupe 4 · GCS1 · Guardia Cybersecurity School · Projet pédagogique</sub></div>
