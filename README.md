# Digital Banking Management System (DBMS)

API REST de gestion bancaire pour **FinBank Solutions**, conçue pour centraliser les utilisateurs, les comptes et les opérations financières tout en garantissant la cohérence des soldes et la traçabilité des transactions.

> Projet en phase de conception. L'architecture, les endpoints et les commandes ci-dessous constituent la cible d'implémentation ; ils ne décrivent pas une application déjà livrée.

## Sommaire

- [Contexte et objectifs](#contexte-et-objectifs)
- [Fonctionnalités](#fonctionnalités)
- [Règles métier](#règles-métier)
- [Technologies](#technologies)
- [Architecture](#architecture)
- [Modèle de données](#modèle-de-données)
- [Installation et démarrage](#installation-et-démarrage)
- [API REST](#api-rest)
- [Sécurité et intégrité financière](#sécurité-et-intégrité-financière)
- [Gestion des erreurs](#gestion-des-erreurs)
- [Tests](#tests)
- [Gestion du projet et livrables](#gestion-du-projet-et-livrables)

## Contexte et objectifs

FinBank Solutions utilise des fichiers Excel et des registres papier, ce qui provoque des erreurs de saisie, des écarts de solde et un manque de traçabilité. DBMS remplace cette gestion manuelle par une API modulaire connectée à PostgreSQL.

Les objectifs sont de centraliser les données, gérer les affectations client–gestionnaire, sécuriser les dépôts, retraits et virements, conserver un historique immuable et proposer une API documentée avec recherche, filtrage, tri et pagination.

## Fonctionnalités

| Fonctionnalité | Client | Gestionnaire | Administrateur |
| --- | --- | --- | --- |
| Consulter les utilisateurs | Son profil | Clients affectés | Tous |
| Modifier les informations d'un client | — | Clients affectés | À définir |
| Créer des utilisateurs et gérer les affectations | — | — | Oui |
| Consulter les comptes et soldes | Ses comptes | Clients affectés | Tous |
| Créer, bloquer ou débloquer un compte | — | Clients affectés | — |
| Déposer, retirer et virer | Ses comptes | — | — |
| Consulter les transactions | Les siennes | Clients affectés | Toutes |
| Bloquer ou débloquer un utilisateur | — | — | Oui |

Les droits non spécifiés ne sont pas accordés par défaut.

## Règles métier

### Utilisateurs et affectations

- Email unique, un seul rôle (`CLIENT`, `GESTIONNAIRE`, `ADMIN`) par utilisateur.
- Un client est affecté à exactement un gestionnaire non bloqué ; un gestionnaire peut gérer plusieurs clients.
- Un utilisateur `BLOQUE` ne peut effectuer aucune action métier. Son historique est conservé.
- Le blocage d'un gestionnaire ne doit pas laisser de clients affectés à un gestionnaire bloqué : prévoir une réaffectation préalable ou atomique (politique à valider).

### Comptes

- Seuls les clients peuvent posséder des comptes : au maximum un compte `COURANT` et un compte `EPARGNE` chacun.
- Numéro unique généré automatiquement, solde initial `0.00 MAD`, propriétaire et type immuables.
- Statuts : `ACTIF`, `BLOQUE`. Un compte bloqué ne reçoit ni n'émet d'opération.
- Aucun découvert ; aucun endpoint de modification directe du solde.

### Plafonds de retrait

| Type de compte | Par opération | Par jour |
| --- | ---: | ---: |
| Courant | 2 000 MAD | 5 000 MAD |
| Épargne | 500 MAD | 1 000 MAD |

Seuls les retraits réussis entrent dans le cumul journalier du compte. Les dépôts et les virements sont exclus. Les limites sont centralisées dans le code métier et non dispersées dans les routers. Le jour bancaire est proposé en fuseau `Africa/Casablanca`, à valider.

### Transactions

- Montant strictement positif, avec précision monétaire en centimes ; solde toujours positif ou nul.
- Un dépôt crédite un compte ; un retrait débite un compte sous réserve du solde et des plafonds.
- Un virement débite et crédite deux comptes distincts, actifs, du même client ; il apparaît dans les deux historiques mais ne représente qu'une transaction.
- Chaque opération est atomique : les écritures de solde et d'historique sont validées ensemble ou annulées ensemble.
- Les transactions et leurs détails ne peuvent être ni modifiés ni supprimés via l'API.

## Technologies

| Technologie | Rôle |
| --- | --- |
| Python | Langage backend, POO et ABC |
| FastAPI | API REST, injection de dépendances, OpenAPI |
| Pydantic 2 / pydantic-settings | Validation et configuration |
| SQLAlchemy 2 | ORM, sessions et transactions |
| PostgreSQL | Persistance et contraintes d'intégrité |
| Alembic | Migrations versionnées |
| uv | Gestion des dépendances et environnement |
| logging | Logs techniques |
| pytest (proposé) | Tests unitaires et d'intégration |
| PlantUML | Diagramme de classes |
| Git / GitHub / Jira | Versionnement et planification |

## Architecture

Monolithe modulaire par fonctionnalité. Chaque module expose un service abstrait et une implémentation concrète.

```mermaid
flowchart LR
    H[Client HTTP] --> R[Router]
    R --> S[Service ABC]
    S -. implémenté par .-> I[ServiceImpl]
    I --> P[Repository]
    P --> DB[(PostgreSQL)]
    I --> O[Contrat d'un autre service]
    R --> M[Mapper / Schéma Pydantic]
```

Structure cible :

```text
BankPulse/
├── src/
│   └── bankpulse/
│       ├── __init__.py
│       ├── main.py
│       ├── core/
│       │   ├── __init__.py
│       │   ├── config.py
│       │   ├── database.py
│       │   ├── exceptions.py
│       │   ├── exception_handlers.py
│       │   ├── logging.py
│       │   └── pagination.py
│       ├── roles/
│       ├── users/
│       ├── assignments/
│       ├── accounts/
│       └── transactions/
├── alembic/
│   ├── versions/
│   ├── env.py
│   └── script.py.mako
├── tests/
├── docs/
│   └── class_diagram.puml
├── .env
├── .env.example
├── .gitignore
├── .python-version
├── alembic.ini
├── pyproject.toml
├── uv.lock
└── README.md
```

Chaque module contient :

```text
models.py          # Entités SQLAlchemy
schemas.py         # Schémas Pydantic (entrée/sortie)
mapper.py          # Mapping explicite ORM → schéma
repository.py      # Accès aux données
service.py         # Contrat abstrait (ABC)
service_impl.py    # Règles métier et orchestration
exceptions.py      # Exceptions métier du module
dependencies.py    # Construction via Depends()
router.py          # Endpoints REST
```

Les routers dépendent des contrats de services. Les services communiquent entre modules uniquement via leurs contrats, jamais via leurs repositories. La session SQLAlchemy, les repositories et les services sont construits par requête ; tous les services participant à une opération atomique partagent la même session. Les repositories ne réalisent pas de `commit` autonome.

## Modèle de données

```mermaid
erDiagram
    ROLE ||--o{ USER : attribue
    USER ||--o| AFFECTATION : client
    USER ||--o{ AFFECTATION : gestionnaire
    USER ||--o{ COMPTE : possede
    TRANSACTION ||--o| DEPOT : detail
    TRANSACTION ||--o| RETRAIT : detail
    TRANSACTION ||--o| VIREMENT : detail
    COMPTE ||--o{ DEPOT : recoit
    COMPTE ||--o{ RETRAIT : debite
    COMPTE ||--o{ VIREMENT : source
    COMPTE ||--o{ VIREMENT : destination
```

| Entité | Attributs métier |
| --- | --- |
| Role | id, nom |
| User | id, nom, prénom, email, statut, id_role |
| Affectation | id, idclient, idgestionnaire, date_affectation |
| Compte | id, numerocompte, solde, typecompte, statut, dateouverture, iduser |
| Transaction | id, type, montant, date, motif |
| Depot | idtransaction, idcompte |
| Retrait | idtransaction, idcompte |
| Virement | idtransaction, idcomptesource, idcompte_destination |

Contraintes à prévoir : clés étrangères, unicité de l'email, du numéro de compte, de l'affectation client et du couple (iduser, typecompte), vérification du solde et des montants, comptes distincts pour les virements. Chaque transaction possède exactement un détail correspondant à son type ; cette invariance inter-tables doit être garantie par le service transactionnel et testée, éventuellement renforcée par des contraintes différées ou triggers.

## Installation et démarrage

Prérequis : Python compatible avec le `pyproject.toml` (Python 3.12 proposé), uv, PostgreSQL et Git.

Une fois le dépôt initialisé :

```bash
uv sync
```

Créer une base PostgreSQL `dbms`, puis copier `.env.example` en `.env` :

```bash
cp .env.example .env
```

Sous PowerShell : `Copy-Item .env.example .env`.

Exemple de configuration cible (adapter les identifiants et ne pas committer `.env`) :

```dotenv
APP_NAME=DBMS
APP_ENV=development
DATABASE_URL=postgresql+psycopg://dbms_user:change_me@localhost:5432/dbms
LOG_LEVEL=INFO
BANK_TIMEZONE=Africa/Casablanca
```

Le pilote `psycopg` doit être déclaré dans les dépendances. La méthode d'authentification n'étant pas imposée, le contrat d'authentification et ses variables de configuration seront précisés lors du cadrage. Une authentification réelle et des contrôles de rôle/propriété côté serveur sont indispensables.

Appliquer les migrations puis lancer l'API :

```bash
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

Documentation : [Swagger UI](http://127.0.0.1:8000/docs), [ReDoc](http://127.0.0.1:8000/redoc), [OpenAPI JSON](http://127.0.0.1:8000/openapi.json).

Pour une nouvelle évolution du schéma :

```bash
uv run alembic revision --autogenerate -m "description de la migration"
uv run alembic upgrade head
```

Relire les migrations générées avant application. `alembic/env.py` charge l'URL depuis la configuration `.env` ; ne pas utiliser `create_all()` comme mécanisme de migration en exploitation.

## API REST

Proposition de routes sous `/api/v1` (à implémenter). Les listes appliquent systématiquement le périmètre d'accès du demandeur.

| Méthode | Route | Accès / résultat |
| --- | --- | --- |
| GET | `/me` | Utilisateur connecté, 200 |
| POST | `/users` | Admin, création client ou gestionnaire, 201 |
| GET | `/users` | Admin, ou gestionnaire limité à ses clients, 200 |
| GET | `/users/{id}` | Admin ou gestionnaire autorisé, 200 |
| PATCH | `/users/{id}` | Gestionnaire : informations du client affecté, 200 |
| PATCH | `/users/{id}/status` | Admin, 200 |
| PUT | `/assignments/{client_id}` | Admin, affectation/réaffectation, 201/200 |
| GET | `/assignments` | Admin ou gestionnaire (son périmètre), 200 |
| POST | `/accounts` | Gestionnaire autorisé, 201 |
| GET | `/accounts` | Client / gestionnaire / admin, 200 |
| GET | `/accounts/{id}` | Selon périmètre, 200 |
| PATCH | `/accounts/{id}/status` | Gestionnaire autorisé, 200 |
| POST | `/transactions/deposits` | Client, 201 |
| POST | `/transactions/withdrawals` | Client, 201 |
| POST | `/transactions/transfers` | Client, 201 |
| GET | `/transactions` | Selon périmètre, 200 |
| GET | `/transactions/{id}` | Selon périmètre, 200 |

La création d'un client doit prendre en compte son gestionnaire afin de préserver l'invariant d'affectation, idéalement dans une même transaction de base de données.

### Recherche, filtres et pagination

Exemple : `GET /api/v1/transactions?account_id=12&type=RETRAIT&date_from=2026-12-01&date_to=2026-12-14&min_amount=100&max_amount=500&page=1&size=20&sort=-date`.

Recherche `q` sur nom, email ou numéro de compte selon la ressource. Filtres par rôle, statut, type de compte ou transaction, dates et montants. Valider les champs de tri autorisés ; ajouter un identifiant comme critère secondaire stable. Taille par défaut 20, maximum 100 (proposition).

```json
{
  "items": [],
  "page": 1,
  "size": 20,
  "total": 0,
  "total_pages": 0
}
```

### Exemple de virement

`POST /api/v1/transactions/transfers`

```json
{
  "source_account_id": 12,
  "destination_account_id": 13,
  "amount": "250.00",
  "reason": "Épargne mensuelle"
}
```

Les montants sont représentés en chaînes décimales dans les exemples JSON pour éviter les approximations binaires.

## Sécurité et intégrité financière

- Authentification et vérification du statut à chaque requête ; autorisations par rôle et ownership au niveau service.
- `Decimal` en Python, `Numeric(precision, 2)` en PostgreSQL ; précision maximale à définir selon les besoins métier. Refuser les montants non finis, non positifs ou avec plus de deux décimales.
- Unité de travail unique (`Session.begin()` ou frontière transactionnelle équivalente) pour chaque opération, avec rollback en cas d'exception.
- Verrouiller les comptes concernés avec `SELECT ... FOR UPDATE` avant vérifications et écritures ; pour un virement, verrouiller dans un ordre déterministe. Lire le cumul journalier après verrouillage. Les opérations concurrentes de blocage doivent respecter la même discipline.
- Pour les affectations et blocages d'utilisateurs, protéger également les invariants de rôle et de statut sous concurrence.
- Ne jamais exposer les secrets ou données sensibles dans les logs. Les transactions financières ne sont pas des logs techniques.
- Idempotence des requêtes financières recommandée pour une mise en production (hors périmètre obligatoire).

## Gestion des erreurs

`DBMSException` est la classe de base des exceptions métier. Chaque module définit ses exceptions spécialisées. Les services lèvent ces exceptions ; les handlers globaux de `core/exception_handlers.py` construisent les réponses HTTP standardisées. Les exceptions techniques sont journalisées sans renvoyer de stack trace au client. Les erreurs de validation FastAPI/Pydantic sont normalisées également.

```json
{
  "error": {
    "code": "INSUFFICIENT_BALANCE",
    "message": "Le solde disponible est insuffisant."
  }
}
```

| HTTP | Utilisation proposée |
| --- | --- |
| 400 | Règle métier invalide : comptes identiques, par exemple |
| 401 | Authentification absente ou invalide |
| 403 | Accès interdit ou utilisateur bloqué |
| 404 | Ressource introuvable ou masquée hors périmètre |
| 409 | Conflit métier : doublon, compte bloqué, solde insuffisant ou plafond dépassé |
| 422 | Données d'entrée invalides |
| 500 | Erreur interne générique, détails dans les logs |

## Tests

```bash
uv run pytest -q
```

Stratégie cible : tests unitaires pour les services et les règles métier ; tests d'intégration sur une base PostgreSQL dédiée pour les contraintes, migrations, autorisations, verrous et rollback. Tester notamment les valeurs aux plafonds et juste au-dessus, le cumul quotidien, les comptes bloqués, les montants invalides, les virements interdits, les doubles opérations concurrentes et l'absence d'écriture partielle après échec simulé. Vérifier également l'historique des deux comptes et la pagination stable.

## Gestion du projet et livrables

Planification Jira proposée en deux sprints de cinq jours ouvrés (à ajuster à la durée et à la capacité réelles) :

- Sprint 1 : socle technique, identité, affectations et comptes.
- Sprint 2 : transactions, consultation, tests et livraison.
- Bonus : journal d'audit des actions administratives et de gestion après validation du MVP.

Workflow proposé : **To Do → In Progress → Code Review → Testing → Done**. Une tâche est terminée si ses critères d'acceptation sont satisfaits, les tests passent, la PR est relue, la documentation est à jour et les migrations nécessaires sont versionnées.

Livrables attendus : dépôt Git, README.md, `.env.example`, `alembic/`, diagramme de classes PlantUML. Les tests automatisés et la documentation OpenAPI font partie de la validation technique.

Le bonus `AuditLog` conserve id, iduser, action, entite, identite, details, date pour les créations/modifications d'utilisateur, affectations, créations de compte et blocages/déblocages. Prévoir une écriture automatique atomique avec l'action auditée, sans secrets dans `details`.

## Journalisation technique

Les logs sont envoyés à la console et à `LOG_DIR/app.log` (par défaut `logs/app.log`).
Configurer `LOG_LEVEL` avec `DEBUG`, `INFO` (défaut), `WARNING`, `ERROR` ou `CRITICAL`.
Le fichier effectue une rotation à 5 Mio avec cinq sauvegardes. Le dossier doit être accessible en écriture.
Les créations et modifications sont journalisées après validation de la transaction.
Les rejets métier sont journalisés au niveau WARNING ; les erreurs inattendues au niveau ERROR,
avec les emplacements de la trace mais sans les valeurs des exceptions (qui peuvent contenir des paramètres SQL).
Les logs ne contiennent ni corps de requête, ni secrets, ni soldes ou montants.
Ces fichiers techniques ne remplacent pas l’historique financier en base de données.

## Assistant bancaire

`POST /assistant/chat` est accessible aux utilisateurs actifs authentifiés
(`CLIENT`, `GESTIONNAIRE`, `ADMIN`) avec un jeton Bearer.
Envoyer `{"question": "Comment fonctionne un compte épargne ?"}` ; la réponse
est `{"answer": "..."}`. La question doit contenir de 3 à 1000 caractères après
suppression des espaces de début et de fin. Les champs supplémentaires sont refusés.

Configurer `API_URL` (URL complète du endpoint de chat compatible OpenAI),
`API_KEY` et `MODEL` dans `.env`, selon `.env.example`.
Sans configuration, cet endpoint renvoie `503` ; le reste de l'application reste
disponible. Une erreur réseau, HTTP ou une réponse fournisseur invalide renvoie
`502` sans exposer les détails du fournisseur. L'assistant fournit des informations
générales ; il ne dispose d'aucun outil pour consulter les comptes ou exécuter des opérations.
