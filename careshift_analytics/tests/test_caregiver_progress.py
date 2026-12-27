"""Caregiver progress aggregates, executed on an in-memory SQLite database.

The DDL mirrors the tables created by the careshift_app migrations (only the columns the query needs).
"""

import asyncio
from types import SimpleNamespace

import pytest
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from components.visit import repository as visit_repository

ARCHIVED = "2026-01-01 00:00:00"

DDL = (
    "CREATE TABLE users (id INTEGER PRIMARY KEY, role VARCHAR(20))",
    "CREATE TABLE duties (id INTEGER PRIMARY KEY, name VARCHAR(100), archived_stamp TIMESTAMP)",
    "CREATE TABLE visits (id INTEGER PRIMARY KEY, caregiver_id INTEGER NOT NULL REFERENCES users(id),"
    " patient_id INTEGER NOT NULL REFERENCES users(id), status VARCHAR(20) NOT NULL, archived_stamp TIMESTAMP)",
    "CREATE TABLE visits_duties (id INTEGER PRIMARY KEY, visit_id INTEGER NOT NULL REFERENCES visits(id),"
    " duty_id INTEGER NOT NULL REFERENCES duties(id), UNIQUE (visit_id, duty_id))",
    "CREATE TABLE duty_results (id INTEGER PRIMARY KEY, visit_id INTEGER NOT NULL REFERENCES visits(id),"
    " duty_id INTEGER NOT NULL REFERENCES duties(id), status VARCHAR(20) NOT NULL, archived_stamp TIMESTAMP)",
)

CAREGIVER, OTHER_CAREGIVER, IDLE_CAREGIVER, PATIENT = 1, 2, 3, 4
D1, D2, D3 = 1, 2, 3


class SyncConnAsAsync:
    """Minimal stand-in for AsyncSession.execute over a synchronous connection."""

    def __init__(self, conn):
        self.conn = conn

    async def execute(self, query):
        return self.conn.execute(query)


class Data:
    def __init__(self, conn):
        self.conn = conn
        self.next_visit_id = 1

    def visit(self, caregiver, status, duties, results=(), archived=None):
        visit_id = self.next_visit_id
        self.next_visit_id += 1
        self.conn.execute(
            sa.text("INSERT INTO visits VALUES (:id, :caregiver, :patient, :status, :archived)"),
            {"id": visit_id, "caregiver": caregiver, "patient": PATIENT, "status": status, "archived": archived},
        )
        for duty in duties:
            self.conn.execute(
                sa.text("INSERT INTO visits_duties (visit_id, duty_id) VALUES (:visit, :duty)"),
                {"visit": visit_id, "duty": duty},
            )
        for duty, result_status, result_archived in results:
            self.conn.execute(
                sa.text(
                    "INSERT INTO duty_results (visit_id, duty_id, status, archived_stamp)"
                    " VALUES (:visit, :duty, :status, :archived)"
                ),
                {"visit": visit_id, "duty": duty, "status": result_status, "archived": result_archived},
            )
        return visit_id


@pytest.fixture
def db():
    engine = sa.create_engine("sqlite://")
    with engine.connect() as conn:
        for statement in DDL:
            conn.execute(sa.text(statement))
        for user_id, role in (
            (CAREGIVER, "caregiver"),
            (OTHER_CAREGIVER, "caregiver"),
            (IDLE_CAREGIVER, "caregiver"),
            (PATIENT, "patient"),
        ):
            conn.execute(sa.text("INSERT INTO users VALUES (:id, :role)"), {"id": user_id, "role": role})
        for duty in (D1, D2, D3):
            conn.execute(sa.text("INSERT INTO duties (id, name) VALUES (:id, :name)"), {"id": duty, "name": f"d{duty}"})
        yield conn
    engine.dispose()


def progress(conn, caregiver_id):
    repo = visit_repository.VisitRepository.get()
    return asyncio.run(
        repo.get_analytics_by_caregiver(conn=SyncConnAsAsync(conn), caregiver=SimpleNamespace(id=caregiver_id))
    )


def test_full_data_set(db):
    data = Data(db)
    # counted: scheduled visit without results -> 3 remaining duties
    data.visit(CAREGIVER, "scheduled", [D1, D2, D3])
    # counted: partially done in_progress visit -> D2 (not_done) and D3 (no result) remain
    data.visit(CAREGIVER, "in_progress", [D1, D2, D3], results=[(D1, "done", None), (D2, "not_done", None)])
    # counted: duty with several results counts once; archived done result does not close a duty
    data.visit(
        CAREGIVER,
        "in_progress",
        [D1, D2],
        results=[(D1, "not_done", None), (D1, "not_done", None), (D2, "done", ARCHIVED), (D2, "not_done", None)],
    )
    # counted: fully done but still in_progress -> 0 remaining duties
    data.visit(CAREGIVER, "in_progress", [D1], results=[(D1, "done", None), (D1, "not_done", None)])
    # not counted: closed statuses and archived visits
    data.visit(CAREGIVER, "completed", [D1, D2], results=[(D1, "done", None), (D2, "done", None)])
    data.visit(CAREGIVER, "canceled", [D1, D2, D3])
    data.visit(CAREGIVER, "missed", [D1, D2], results=[(D1, "not_done", None)])
    data.visit(CAREGIVER, "scheduled", [D1, D2, D3], archived=ARCHIVED)
    data.visit(CAREGIVER, "in_progress", [D1], results=[(D1, "not_done", None)], archived=ARCHIVED)
    # other caregiver
    data.visit(OTHER_CAREGIVER, "scheduled", [D1])
    data.visit(OTHER_CAREGIVER, "in_progress", [D1, D2], results=[(D1, "done", None)])
    data.visit(OTHER_CAREGIVER, "completed", [D3], results=[(D3, "done", None)])

    assert progress(db, CAREGIVER) == {"visit_count": 4, "duty_count": 3 + 2 + 2 + 0}
    assert progress(db, OTHER_CAREGIVER) == {"visit_count": 2, "duty_count": 1 + 1}


def test_caregiver_without_visits_gets_zeros(db):
    Data(db).visit(CAREGIVER, "scheduled", [D1, D2])
    assert progress(db, IDLE_CAREGIVER) == {"visit_count": 0, "duty_count": 0}


def test_empty_database_gives_zeros(db):
    assert progress(db, CAREGIVER) == {"visit_count": 0, "duty_count": 0}


@pytest.mark.parametrize("status", ["completed", "canceled", "missed"])
def test_closed_visit_is_not_counted(db, status):
    Data(db).visit(CAREGIVER, status, [D1, D2, D3])
    assert progress(db, CAREGIVER) == {"visit_count": 0, "duty_count": 0}


@pytest.mark.parametrize("status", ["scheduled", "in_progress"])
def test_archived_open_visit_is_not_counted(db, status):
    Data(db).visit(CAREGIVER, status, [D1, D2], archived=ARCHIVED)
    assert progress(db, CAREGIVER) == {"visit_count": 0, "duty_count": 0}


def test_duty_with_several_results_counts_once(db):
    Data(db).visit(CAREGIVER, "in_progress", [D1], results=[(D1, "not_done", None)] * 3)
    assert progress(db, CAREGIVER) == {"visit_count": 1, "duty_count": 1}


def test_done_result_of_other_visit_does_not_close_duty(db):
    data = Data(db)
    data.visit(CAREGIVER, "scheduled", [D1])
    data.visit(CAREGIVER, "completed", [D1], results=[(D1, "done", None)])
    assert progress(db, CAREGIVER) == {"visit_count": 1, "duty_count": 1}


def test_query_uses_app_tables():
    sql = str(
        visit_repository.build_caregiver_progress_query(7).compile(
            dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}
        )
    )
    for fragment in ("visits_duties", "duty_results", "visits.archived_stamp IS NULL", "NOT (EXISTS"):
        assert fragment in sql
    assert "'scheduled'" in sql and "'in_progress'" in sql
