import sqlalchemy
import sqlalchemy as sa

from components.core import database


class Visit(database.Base):
    __tablename__ = "visits"

    id = sqlalchemy.Column(sqlalchemy.Integer, primary_key=True, autoincrement=True)
    number = sqlalchemy.Column(sqlalchemy.String(10))
    caregiver_id = sa.Column(sa.Integer, sa.ForeignKey("users.id"), nullable=False)
    patient = sa.Column(sa.Integer, sa.ForeignKey("users.id"), nullable=False)
    status = sqlalchemy.Column(sqlalchemy.String(20), nullable=False)
    archived_stamp = sa.Column(sa.DateTime(timezone=True), nullable=True)


class VisitDuty(database.Base):
    """Link between a visit and its duties (Django ``Visit.duties`` many-to-many table)."""

    __tablename__ = "visits_duties"

    id = sa.Column(sa.Integer, primary_key=True, autoincrement=True)
    visit_id = sa.Column(sa.Integer, sa.ForeignKey("visits.id"), nullable=False)
    duty_id = sa.Column(sa.Integer, sa.ForeignKey("duties.id"), nullable=False)
