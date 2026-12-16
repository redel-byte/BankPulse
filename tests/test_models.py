"""Model relationships and ERD constraints, without touching the configured DB."""

import os
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, create_mock_engine, event
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.orm import Session, configure_mappers

# Configuration is required at import time; this URL is never connected to.
os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg://unused:unused@localhost/unused"
)

from bankpulse import (
    Affectation,
    Compte,
    Depot,
    Retrait,
    Role,
    Transaction,
    User,
    Virement,
)
from bankpulse.compte.compte_model import StatutCompte, TypeCompte
from bankpulse.core.database import Base
from bankpulse.role.role_model import RoleName
from bankpulse.transaction.transaction_model import Type
from bankpulse.user.user_model import UserStatus


@pytest.fixture
def session():
    engine = create_engine("sqlite+pysqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


def make_user(email, role):
    return User(
        first_name="Test",
        last_name="User",
        email=email,
        password_hash="already-hashed-by-authentication-service",
        role=role,
    )


@pytest.fixture
def accounts(session):
    client = make_user("client@example.test", Role(name=RoleName.CLIENT))
    manager = make_user("manager@example.test", Role(name=RoleName.GESTIONNAIRE))
    assignment = Affectation(client=client, gestionnaire=manager)
    source = Compte(
        numerocompte="SOURCE",
        typecompte=TypeCompte.COURANT,
        statut=StatutCompte.ACTIF,
        user=client,
    )
    destination = Compte(
        numerocompte="DESTINATION",
        typecompte=TypeCompte.EPARGNE,
        statut=StatutCompte.ACTIF,
        user=client,
    )
    session.add_all([assignment, source, destination])
    session.commit()
    return source, destination


def test_bidirectional_relationships_round_trip(session, accounts):
    source, destination = accounts
    source_id, destination_id = source.id, destination.id
    deposit = Transaction(type=Type.DEPOT, montant=Decimal("100.00"))
    deposit.depot = Depot(compte=source)
    withdrawal = Transaction(type=Type.RETRAIT, montant=Decimal("10.00"))
    withdrawal.retrait = Retrait(compte=source)
    transfer = Transaction(type=Type.VIREMENT, montant=Decimal("20.00"))
    transfer.virement = Virement(compte_source=source, compte_destination=destination)
    session.add_all([deposit, withdrawal, transfer])
    session.commit()
    ids = deposit.id, withdrawal.id, transfer.id
    session.expunge_all()

    source, destination = (
        session.get(Compte, source_id),
        session.get(Compte, destination_id),
    )
    client = source.user
    assignment = client.affectation_client
    assert assignment.client is client
    assert assignment in assignment.gestionnaire.affectations_gerees
    assert client in client.role.users
    assert set(client.comptes) == {source, destination}
    assert client.status is UserStatus.ACTIF
    assert source.solde == Decimal("0.00")
    assert source.dateouverture is not None
    assert assignment.date_affectation is not None
    assert source.depots[0].transaction is session.get(Transaction, ids[0])
    assert source.retraits[0].transaction is session.get(Transaction, ids[1])
    detail = source.virements_envoyes[0]
    assert detail is destination.virements_recus[0]
    assert detail.transaction is session.get(Transaction, ids[2])
    assert detail.compte_source is source
    assert detail.compte_destination is destination
    assert detail.transaction.date is not None
    assert detail.transaction.depot is None
    assert detail.transaction.retrait is None


@pytest.mark.parametrize("amount", ["0.00", "-0.01"])
def test_transaction_amount_must_be_positive(session, amount):
    session.add(Transaction(type=Type.DEPOT, montant=Decimal(amount)))
    with pytest.raises(IntegrityError):
        session.flush()


def test_transaction_requires_explicit_amount(session):
    session.add(Transaction(type=Type.DEPOT))
    with pytest.raises(IntegrityError):
        session.flush()


def test_account_balance_cannot_be_negative(session, accounts):
    accounts[0].solde = Decimal("-0.01")
    with pytest.raises(IntegrityError):
        session.flush()


def test_transfer_accounts_must_differ(session, accounts):
    source, _ = accounts
    session.add(
        Virement(
            transaction=Transaction(type=Type.VIREMENT, montant=Decimal("1.00")),
            compte_source=source,
            compte_destination=source,
        )
    )
    with pytest.raises(IntegrityError):
        session.flush()


@pytest.mark.parametrize(
    "detail",
    [
        lambda account: Depot(id_transaction=9999, compte=account),
        lambda account: Retrait(idtransaction=9999, compte=account),
        lambda account: Virement(
            idtransaction=9999, compte_source=account, idcompte_destination=9999
        ),
    ],
)
def test_details_require_existing_transaction(session, accounts, detail):
    session.add(detail(accounts[0]))
    with pytest.raises(IntegrityError):
        session.flush()


@pytest.mark.parametrize(
    "detail",
    [
        lambda: Depot(id_compte=9999),
        lambda: Retrait(idcompte=9999),
        lambda: Virement(idcomptesource=9998, idcompte_destination=9999),
    ],
)
def test_details_require_existing_accounts(session, detail):
    record = detail()
    record.transaction = Transaction(type=Type.DEPOT, montant=Decimal("1.00"))
    session.add(record)
    with pytest.raises(IntegrityError):
        session.flush()


@pytest.mark.parametrize(
    "duplicate", ["email", "role", "account_number", "account_type", "assignment"]
)
def test_unique_constraints(session, accounts, duplicate):
    source, destination = accounts
    if duplicate == "email":
        session.add(make_user(source.user.email, source.user.role))
    elif duplicate == "role":
        session.add(Role(name=RoleName.CLIENT))
    elif duplicate == "account_number":
        destination.numerocompte = source.numerocompte
    elif duplicate == "account_type":
        destination.typecompte = source.typecompte
    else:
        assignment = source.user.affectation_client
        session.add(
            Affectation(
                id_client=assignment.id_client, idgestionnaire=assignment.idgestionnaire
            )
        )
    with pytest.raises(IntegrityError):
        session.flush()


@pytest.mark.parametrize(
    "model,values",
    [
        (Role, {"name": "unknown"}),
        (Transaction, {"type": "unknown", "montant": Decimal("1.00")}),
    ],
)
def test_invalid_enums_are_rejected(session, model, values):
    session.add(model(**values))
    with pytest.raises(StatementError):
        session.flush()


def test_postgresql_schema_compiles_with_erd_names_and_types():
    configure_mappers()
    statements = []

    def collect(sql, *args, **kwargs):
        statements.append(str(sql.compile(dialect=engine.dialect)))

    engine = create_mock_engine("postgresql+psycopg://", collect)
    Base.metadata.create_all(engine, checkfirst=False)
    ddl = "\n".join(statements)
    assert set(Base.metadata.tables) == {
        "roles",
        "users",
        "affectations",
        "comptes",
        "transactions",
        "depots",
        "retraits",
        "virements",
    }
    for expected in (
        "CREATE TYPE enum_role",
        "nom enum_role",
        "prenom VARCHAR(100)",
        "email VARCHAR(255)",
        "statut enum_statut_user",
        "UNIQUE (idclient)",
        "UNIQUE (iduser, typecompte)",
        "TIMESTAMP WITH TIME ZONE",
        "NUMERIC(18, 2)",
    ):
        assert expected in ddl
    for table_name in ("depots", "retraits", "virements"):
        column = Base.metadata.tables[table_name].c.idtransaction
        assert column.primary_key
        assert not column.autoincrement
        assert {fk.target_fullname for fk in column.foreign_keys} == {"transactions.id"}
    for table in Base.metadata.tables.values():
        for column in table.columns:
            if column.name != "motif":
                assert not column.nullable
            if column.name in ("date", "dateouverture", "date_affectation"):
                assert column.type.timezone
