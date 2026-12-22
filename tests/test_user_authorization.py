import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from bankpulse.affictation.affictation_model import Affectation
from bankpulse.compte.compte_model import Compte, StatutCompte, TypeCompte
from bankpulse.core import database
from bankpulse.core.config import settings
from bankpulse.core.security import create_access_token
from bankpulse.depot.depot_model import Depot
from bankpulse.main import app
from bankpulse.retrait.retrait_model import Retrait
from bankpulse.role.role_model import Role, RoleName
from bankpulse.transaction.transaction_model import Transaction, Type
from bankpulse.user.user_model import User, UserStatus
from bankpulse.virement.virement_model import Virement


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(
        settings, "jwt_secret_key", "test-only-secret-key-at-least-32-bytes-long"
    )
    engine = create_engine(f"sqlite:///{(tmp_path / 'rbac.db').as_posix()}")
    database.Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine)
    monkeypatch.setattr(database, "SessionLocal", sessions)
    with sessions.begin() as db:
        for role_id, name in enumerate(RoleName, start=1):
            db.add(Role(id=role_id, name=name))
            db.add(
                User(
                    id=role_id,
                    first_name="Existing",
                    last_name="User",
                    email=f"{name.value}@example.com",
                    password_hash="unused-in-bearer-authentication",
                    id_role=role_id,
                )
            )
        ids = {name: index for index, name in enumerate(RoleName, start=1)}
    try:
        with TestClient(app) as http:
            yield http, engine, ids
    finally:
        engine.dispose()


def user_body(client_role_id):
    return {
        "first_name": "New",
        "last_name": "Client",
        "email": "new@example.com",
        "password": "correct password",
        "id_role": client_role_id,
    }


def authorization(user_id):
    token = create_access_token(user_id)["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.parametrize("role", [RoleName.ADMIN, RoleName.GESTIONNAIRE])
def test_allowed_roles_create_user_and_commit(client, role):
    http, engine, ids = client
    response = http.post(
        "/users/",
        json=user_body(ids[RoleName.CLIENT]),
        headers=authorization(ids[role]),
    )
    assert response.status_code == 201, response.text
    assert response.json()["email"] == "new@example.com"
    with Session(engine) as db:
        created = db.scalar(select(User).where(User.email == "new@example.com"))
        assert created is not None
        assert created.id == response.json()["id"]
        assert created.password_hash != "correct password"


@pytest.mark.parametrize("role,expected", [(None, 401), (RoleName.CLIENT, 403)])
def test_create_user_rejects_unauthorized_requests_without_writing(
    client, role, expected
):
    http, engine, ids = client
    headers = {} if role is None else authorization(ids[role])
    response = http.post(
        "/users/", json=user_body(ids[RoleName.CLIENT]), headers=headers
    )
    assert response.status_code == expected
    if expected == 401:
        assert response.headers["www-authenticate"] == "Bearer"
    with Session(engine) as db:
        assert db.scalar(select(User).where(User.email == "new@example.com")) is None


def test_blocked_admin_cannot_create_user(client):
    http, engine, ids = client
    with Session(engine) as db, db.begin():
        db.get(User, ids[RoleName.ADMIN]).status = UserStatus.BLOQUE
    response = http.post(
        "/users/",
        json=user_body(ids[RoleName.CLIENT]),
        headers=authorization(ids[RoleName.ADMIN]),
    )
    assert response.status_code == 403
    with Session(engine) as db:
        assert db.scalar(select(User).where(User.email == "new@example.com")) is None


def test_allowed_request_rolls_back_on_invalid_role(client):
    http, engine, ids = client
    response = http.post(
        "/users/", json=user_body(999), headers=authorization(ids[RoleName.ADMIN])
    )
    assert response.status_code == 400
    with Session(engine) as db:
        assert db.scalar(select(User).where(User.email == "new@example.com")) is None


@pytest.fixture
def resources(client):
    _, engine, ids = client
    with Session(engine) as db, db.begin():
        db.add_all(
            [
                User(
                    id=4,
                    first_name="Other",
                    last_name="Client",
                    email="other@example.com",
                    password_hash="unused",
                    id_role=ids[RoleName.CLIENT],
                ),
                User(
                    id=5,
                    first_name="Other",
                    last_name="Manager",
                    email="manager2@example.com",
                    password_hash="unused",
                    id_role=ids[RoleName.GESTIONNAIRE],
                ),
            ]
        )
        db.flush()
        db.add_all(
            [
                Affectation(
                    id_client=ids[RoleName.CLIENT],
                    idgestionnaire=ids[RoleName.GESTIONNAIRE],
                ),
                Affectation(id_client=4, idgestionnaire=5),
            ]
        )
        for account_id, owner, kind in [
            (10, ids[RoleName.CLIENT], TypeCompte.COURANT),
            (11, ids[RoleName.CLIENT], TypeCompte.EPARGNE),
            (20, 4, TypeCompte.COURANT),
        ]:
            db.add(
                Compte(
                    id=account_id,
                    iduser=owner,
                    typecompte=kind,
                    numerocompte=f"account-{account_id}",
                    solde=100,
                    statut=StatutCompte.ACTIF,
                )
            )
        db.add_all(
            [
                Transaction(id=101, type=Type.DEPOT, montant=10),
                Transaction(id=102, type=Type.RETRAIT, montant=10),
                Transaction(id=103, type=Type.VIREMENT, montant=10),
            ]
        )
        db.flush()
        db.add_all(
            [
                Depot(id_transaction=101, id_compte=10),
                Retrait(idtransaction=102, idcompte=20),
                Virement(idtransaction=103, idcomptesource=10, idcompte_destination=11),
            ]
        )
    return client


@pytest.mark.parametrize(
    "path",
    [
        "/users/",
        "/comptes/",
        "/transactions/",
        "/roles/",
        "/affectations/",
        "/depots/?compte_id=10",
        "/retraits/?compte_id=10",
        "/virements/?compte_id=10",
    ],
)
def test_business_routes_require_authentication(resources, path):
    http, _, _ = resources
    response = http.get(path)
    assert response.status_code == 401


@pytest.mark.parametrize("role", [RoleName.CLIENT, RoleName.GESTIONNAIRE])
def test_lists_are_scoped_before_pagination(resources, role):
    http, _, ids = resources
    headers = authorization(ids[role])
    assert [u["id"] for u in http.get("/users/", headers=headers).json()] == [
        ids[RoleName.CLIENT]
    ]
    response = http.get("/comptes/?offset=1&limit=1", headers=headers)
    assert response.status_code == 200
    assert [a["id"] for a in response.json()] == [11]
    assert http.get("/comptes/?user_id=4", headers=headers).json() == []
    response = http.get("/transactions/", headers=headers)
    assert response.status_code == 200
    assert [t["id"] for t in response.json()] == [101, 103]


@pytest.mark.parametrize("role", [RoleName.CLIENT, RoleName.GESTIONNAIRE])
@pytest.mark.parametrize(
    "path",
    [
        "/users/4",
        "/comptes/20",
        "/transactions/102",
        "/retraits/102",
        "/depots/?compte_id=20",
        "/retraits/?compte_id=20",
        "/virements/?compte_id=20",
    ],
)
def test_unrelated_resources_are_hidden(resources, role, path):
    http, _, ids = resources
    assert http.get(path, headers=authorization(ids[role])).status_code == 404


@pytest.mark.parametrize(
    "path",
    ["/users/1", "/comptes/10", "/transactions/101", "/depots/101", "/virements/103"],
)
def test_assigned_manager_can_read_client_resources(resources, path):
    http, _, ids = resources
    response = http.get(path, headers=authorization(ids[RoleName.GESTIONNAIRE]))
    assert response.status_code == 200, response.text


def test_admin_lists_all_data(resources):
    http, _, ids = resources
    headers = authorization(ids[RoleName.ADMIN])
    assert len(http.get("/users/", headers=headers).json()) == 5
    assert len(http.get("/comptes/", headers=headers).json()) == 3
    assert len(http.get("/transactions/", headers=headers).json()) == 3
    assert http.get("/roles/", headers=headers).status_code == 200
    assert http.get("/affectations/", headers=headers).status_code == 200


@pytest.mark.parametrize("role", [RoleName.CLIENT, RoleName.GESTIONNAIRE])
def test_role_and_assignment_administration_is_admin_only(resources, role):
    http, _, ids = resources
    headers = authorization(ids[role])
    assert http.get("/roles/", headers=headers).status_code == 403
    assert http.get("/affectations/", headers=headers).status_code == 403
    assert (
        http.patch(
            "/users/4/status", json={"status": "bloque"}, headers=headers
        ).status_code
        == 403
    )


@pytest.mark.parametrize("role", [RoleName.ADMIN, RoleName.GESTIONNAIRE])
def test_non_clients_cannot_move_money(resources, role):
    http, engine, ids = resources
    headers = authorization(ids[role])
    for path, body in [
        ("/depots/", {"id_compte": 10}),
        ("/retraits/", {"idcompte": 10}),
        ("/virements/", {"idcomptesource": 10, "idcompte_destination": 11}),
    ]:
        response = http.post(path, json={**body, "montant": "10.00"}, headers=headers)
        assert response.status_code == 403
    with Session(engine) as db:
        assert db.get(Compte, 10).solde == 100
        assert len(db.scalars(select(Transaction)).all()) == 3


def test_client_deposit_checks_owner_and_commits(resources):
    http, engine, ids = resources
    headers = authorization(ids[RoleName.CLIENT])
    assert (
        http.post(
            "/depots/", json={"id_compte": 20, "montant": "10"}, headers=headers
        ).status_code
        == 404
    )
    response = http.post(
        "/depots/", json={"id_compte": 10, "montant": "10"}, headers=headers
    )
    assert response.status_code == 201, response.text
    with Session(engine) as db:
        assert db.get(Compte, 10).solde == 110
        assert db.get(Compte, 20).solde == 100


def test_manager_updates_only_assigned_client(resources):
    http, _, ids = resources
    headers = authorization(ids[RoleName.GESTIONNAIRE])
    assert (
        http.patch(
            "/users/1", json={"first_name": "Updated"}, headers=headers
        ).status_code
        == 200
    )
    assert (
        http.patch(
            "/users/4", json={"first_name": "Forbidden"}, headers=headers
        ).status_code
        == 404
    )
    assert (
        http.patch(
            "/comptes/10/status", json={"statut": "bloque"}, headers=headers
        ).status_code
        == 200
    )
    assert (
        http.patch(
            "/comptes/20/status", json={"statut": "bloque"}, headers=headers
        ).status_code
        == 404
    )


def test_manager_cannot_create_privileged_user(resources):
    http, engine, ids = resources
    response = http.post(
        "/users/",
        json=user_body(ids[RoleName.ADMIN]),
        headers=authorization(ids[RoleName.GESTIONNAIRE]),
    )
    assert response.status_code == 403
    with Session(engine) as db:
        assert db.scalar(select(User).where(User.email == "new@example.com")) is None


def test_client_cannot_transfer_from_or_to_unrelated_account(resources):
    http, engine, ids = resources
    for source, destination in [(20, 10), (10, 20)]:
        response = http.post(
            "/virements/",
            json={
                "idcomptesource": source,
                "idcompte_destination": destination,
                "montant": "10",
            },
            headers=authorization(ids[RoleName.CLIENT]),
        )
        assert response.status_code == 404
    with Session(engine) as db:
        assert db.get(Compte, 10).solde == db.get(Compte, 20).solde == 100


def test_all_business_operations_advertise_and_require_authentication(resources):
    http, _, _ = resources
    for path, operations in app.openapi()["paths"].items():
        if path.startswith("/auth/") or path == "/health":
            continue
        for method, operation in operations.items():
            assert operation.get("security"), (method, path)
            concrete = path.replace("{user_id}", "1").replace("{compte_id}", "10")
            concrete = concrete.replace("{transaction_id}", "101")
            concrete = concrete.replace("{role_id}", "1").replace(
                "{affectation_id}", "1"
            )
            response = http.request(method, concrete, json={})
            assert response.status_code == 401, (method, path, response.text)


def test_reassignment_removes_previous_managers_access(resources):
    http, engine, ids = resources
    headers = authorization(ids[RoleName.GESTIONNAIRE])
    assert http.get("/comptes/10", headers=headers).status_code == 200
    with Session(engine) as db, db.begin():
        assignment = db.scalar(
            select(Affectation).where(Affectation.id_client == ids[RoleName.CLIENT])
        )
        assignment.idgestionnaire = 5
    assert http.get("/comptes/10", headers=headers).status_code == 404
    assert http.get("/transactions/", headers=headers).json() == []


def test_role_change_applies_to_existing_token(resources):
    http, engine, ids = resources
    headers = authorization(ids[RoleName.ADMIN])
    assert http.get("/roles/", headers=headers).status_code == 200
    with Session(engine) as db, db.begin():
        db.get(User, ids[RoleName.ADMIN]).id_role = ids[RoleName.CLIENT]
    assert http.get("/roles/", headers=headers).status_code == 403
