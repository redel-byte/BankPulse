"""Exercise the repositories with a disposable database, including rollback."""

import os
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg://unused:unused@localhost/unused"
)

from bankpulse.affictation.affictation_repository import AffectationRepository
from bankpulse.affictation.affictation_schema import (
    CreateAffectation,
    UpdateAffectation,
)
from bankpulse.compte.compte_repository import CompteRepository
from bankpulse.compte.compte_schema import CompteStatusUpdate, CreateCompte
from bankpulse.core.database import Base
from bankpulse.depot.depot_repository import DepotRepository
from bankpulse.depot.depot_schema import CreateDepot, DepotRead
from bankpulse.retrait.retrait_repository import RetraitRepository
from bankpulse.retrait.retrait_schema import CreateRetrait, RetraitRead
from bankpulse.role.role_model import RoleName
from bankpulse.role.role_repository import RoleRepository
from bankpulse.role.role_schema import RoleCreate
from bankpulse.transaction.transaction_model import Type
from bankpulse.transaction.transaction_repository import TransactionRepository
from bankpulse.user.user_repository import UserRepository
from bankpulse.user.user_schema import (
    CreateUser,
    UpdateUser,
    UserRead,
    UserStatusUpdate,
)
from bankpulse.virement.virement_repository import VirementRepository
from bankpulse.virement.virement_schema import CreateVirement, VirementRead


@pytest.fixture
def db():
    engine = create_engine("sqlite+pysqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


def create_user(repository, role, email):
    data = CreateUser(
        first_name="Sara",
        last_name="Amrani",
        email=email,
        password="example-password",
        id_role=role.id,
    )
    return repository.create(data, "already-hashed-password")


def test_users_roles_and_rollback(db):
    roles = RoleRepository(db)
    users = UserRepository(db)
    role = roles.create(RoleCreate(name="gestionnaire"))
    user = create_user(users, role, "sara@example.com")
    user_id, role_id = user.id, role.id

    assert roles.get_by_id(role.id) is role
    assert roles.get_by_name(RoleName.GESTIONNAIRE) is role
    assert roles.list_roles() == [role]
    assert users.get_by_id(user.id) is user
    assert users.get_by_email("sara@example.com") is user
    assert users.list_users() == [user]
    assert users.list_users(offset=1) == []
    assert user.password_hash == "already-hashed-password"

    users.update(user, UpdateUser(first_name="Nadia", email="nadia@example.com"))
    users.update_status(user, UserStatusUpdate(status="bloque"))
    assert user.last_name == "Amrani"
    assert users.get_by_email("nadia@example.com") is user
    assert users.get_by_email("sara@example.com") is None
    assert UserRead.model_validate(user).status.value == "bloque"

    db.rollback()
    assert users.get_by_id(user_id) is None
    assert roles.get_by_id(role_id) is None


def test_assignments_accounts_and_committed_updates(db):
    roles, users = RoleRepository(db), UserRepository(db)
    client_role = roles.create(RoleCreate(name="client"))
    manager_role = roles.create(RoleCreate(name="gestionnaire"))
    client = create_user(users, client_role, "client@example.com")
    manager = create_user(users, manager_role, "manager@example.com")
    other_manager = create_user(users, manager_role, "other@example.com")
    assignments, accounts = AffectationRepository(db), CompteRepository(db)
    assignment = assignments.create(
        CreateAffectation(
            id_client=client.id,
            idgestionnaire=manager.id,
        )
    )
    account = accounts.create(
        CreateCompte(iduser=client.id, typecompte="courant"), "ACCOUNT1"
    )
    assert assignments.get_by_client(client.id) is assignment
    assert assignments.list_affectations() == [assignment]
    assert accounts.get_by_number("ACCOUNT1") is account
    assert accounts.list_by_user(client.id) == [account]
    assert accounts.list_by_user(manager.id) == []
    assert account.solde == Decimal("0.00")

    assignments.update(assignment, UpdateAffectation(idgestionnaire=other_manager.id))
    accounts.update_status(account, CompteStatusUpdate(statut="bloque"))
    accounts.update_balance(account, Decimal("10.25"))
    assignment_id, account_id, manager_id = assignment.id, account.id, other_manager.id
    db.commit()
    db.expunge_all()
    assert assignments.get_by_id(assignment_id).idgestionnaire == manager_id
    assert assignments.get_by_id(assignment_id).date_affectation is not None
    assert accounts.get_by_id(account_id).statut.value == "bloque"
    assert accounts.get_by_id(account_id).solde == Decimal("10.25")


def test_operation_details_histories_and_atomic_rollback(db):
    roles, users = RoleRepository(db), UserRepository(db)
    role = roles.create(RoleCreate(name="client"))
    user = create_user(users, role, "client@example.com")
    accounts = CompteRepository(db)
    source = accounts.create(
        CreateCompte(iduser=user.id, typecompte="courant"), "SOURCE"
    )
    destination = accounts.create(
        CreateCompte(iduser=user.id, typecompte="epargne"), "DEST"
    )
    source_id, destination_id = source.id, destination.id
    db.commit()

    transactions = TransactionRepository(db)
    repositories = [DepotRepository(db), RetraitRepository(db), VirementRepository(db)]
    operations = [
        (CreateDepot(montant="10", id_compte=source_id), Type.DEPOT, DepotRead),
        (CreateRetrait(montant="5", idcompte=source_id), Type.RETRAIT, RetraitRead),
        (
            CreateVirement(
                montant="2",
                idcomptesource=source_id,
                idcompte_destination=destination_id,
            ),
            Type.VIREMENT,
            VirementRead,
        ),
    ]
    transaction_ids = []
    for repository, (data, kind, schema) in zip(repositories, operations):
        transaction = transactions.create(data, kind)
        detail = repository.create(data, transaction.id)
        transaction_ids.append(transaction.id)
        assert transactions.get_by_id(transaction.id) is transaction
        assert repository.get_by_id(transaction.id) is detail
        assert repository.list_by_compte(source_id) == [detail]
        assert repository.list_by_compte(source_id, offset=1) == []
        assert schema.model_validate(detail).transaction.type is kind

    assert len(transactions.list_transactions()) == 3
    assert len(transactions.list_transactions(offset=1, limit=1)) == 1
    assert len(repositories[2].list_by_compte(destination_id)) == 1
    assert repositories[0].list_by_compte(destination_id) == []

    accounts.update_balance(accounts.get_by_id(source_id), Decimal("3.00"))
    db.rollback()
    assert accounts.get_by_id(source_id).solde == Decimal("0.00")
    assert transactions.list_transactions() == []
    for repository, transaction_id in zip(repositories, transaction_ids):
        assert repository.get_by_id(transaction_id) is None
