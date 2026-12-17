"""Check operation inputs and serialization of the corresponding ORM records."""

import os
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg://unused:unused@localhost/unused"
)

from bankpulse import Affectation, Compte, Depot, Retrait, Transaction, Virement
from bankpulse.affictation.affictation_schema import (
    AffectationRead,
    CreateAffectation,
    UpdateAffectation,
)
from bankpulse.compte.compte_schema import (
    CompteRead,
    CompteStatusUpdate,
    CreateCompte,
)
from bankpulse.depot.depot_schema import CreateDepot, DepotRead
from bankpulse.retrait.retrait_schema import CreateRetrait, RetraitRead
from bankpulse.transaction.transaction_schema import TransactionRead
from bankpulse.virement.virement_schema import CreateVirement, VirementRead


@pytest.mark.parametrize(
    "schema,accounts",
    [
        (CreateDepot, {"id_compte": 1}),
        (CreateRetrait, {"idcompte": 1}),
        (CreateVirement, {"idcomptesource": 1, "idcompte_destination": 2}),
    ],
)
def test_operation_inputs_validate_money(schema, accounts):
    assert schema(montant="10.25", **accounts).montant == Decimal("10.25")
    for amount in ("0", "-1", "1.001", "NaN", "Infinity", "10000000000000000"):
        with pytest.raises(ValidationError):
            schema(montant=amount, **accounts)
    with pytest.raises(ValidationError):
        schema(montant="1", date="2026-12-17T00:00:00Z", **accounts)
    for name in accounts:
        with pytest.raises(ValidationError):
            schema(montant="1", **(accounts | {name: 0}))


def test_transfer_requires_distinct_accounts():
    with pytest.raises(ValidationError):
        CreateVirement(montant="1", idcomptesource=1, idcompte_destination=1)


def test_account_and_assignment_inputs():
    assert CreateCompte(iduser=1, typecompte="courant").iduser == 1
    assert CompteStatusUpdate(statut="bloque").statut.value == "bloque"
    assert CreateAffectation(id_client=1, idgestionnaire=2).id_client == 1
    assert UpdateAffectation(idgestionnaire=3).idgestionnaire == 3
    for schema, values in (
        (CreateCompte, {"iduser": 0, "typecompte": "courant"}),
        (CreateCompte, {"iduser": 1, "typecompte": "unknown"}),
        (CreateCompte, {"iduser": 1, "typecompte": "courant", "solde": "100"}),
        (CreateAffectation, {"id_client": 1, "idgestionnaire": 0}),
        (UpdateAffectation, {"idgestionnaire": 2, "id_client": 3}),
    ):
        with pytest.raises(ValidationError):
            schema(**values)


def test_read_schemas_match_orm_attributes():
    now = datetime.now(UTC)
    assignment = Affectation(id=1, id_client=2, idgestionnaire=3, date_affectation=now)
    assert AffectationRead.model_validate(assignment).id_client == 2

    account = Compte(
        id=1,
        iduser=2,
        typecompte="courant",
        numerocompte="ACCOUNT-1",
        solde=Decimal("0.00"),
        statut="actif",
        dateouverture=now,
    )
    assert CompteRead.model_validate(account).solde == Decimal("0.00")

    for kind, model, schema, values in (
        ("depot", Depot, DepotRead, {"id_transaction": 1, "id_compte": 1}),
        ("retrait", Retrait, RetraitRead, {"idtransaction": 1, "idcompte": 1}),
        (
            "virement",
            Virement,
            VirementRead,
            {"idtransaction": 1, "idcomptesource": 1, "idcompte_destination": 2},
        ),
    ):
        transaction = Transaction(
            id=1,
            type=kind,
            montant=Decimal("10.25"),
            date=now,
            motif=None,
        )
        detail = model(transaction=transaction, **values)
        response = schema.model_validate(detail)
        assert response.transaction.montant == Decimal("10.25")
        assert response.transaction.type.value == kind
        assert TransactionRead.model_validate(transaction).date == now
