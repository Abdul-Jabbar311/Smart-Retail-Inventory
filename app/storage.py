"""SQLAlchemy storage for the local and hosted inventory."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import BigInteger, Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String
from sqlalchemy import create_engine, event, select
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship
from sqlalchemy.orm import selectinload, sessionmaker

from app.products import PRODUCTS
from model.detector_config import ROOT

DEFAULT_DATABASE = ROOT / "outputs" / "day4" / "inventory.db"
DEFAULT_SHELF_ID = "shelf-1"
DEFAULT_THRESHOLD = 3


class UnknownShelf(ValueError):
    """The requested shelf is not configured."""


class ScanConflict(ValueError):
    """A previously approved scan cannot be reused with different data."""


class InventoryStorageError(RuntimeError):
    """The inventory database could not read or persist inventory."""


@dataclass(frozen=True)
class Shelf:
    id: str
    name: str


@dataclass(frozen=True)
class ShelfProduct:
    id: str
    name: str
    threshold: int


@dataclass(frozen=True)
class ScanCount:
    product_id: str
    predicted: int
    approved: int


@dataclass(frozen=True)
class Snapshot:
    scan_id: str
    shelf_id: str
    approved_at: datetime
    model_version: str
    empty_shelf_confirmed: bool
    counts: tuple[ScanCount, ...]


class _Base(DeclarativeBase):
    pass


class _Product(_Base):
    __tablename__ = "products"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    position: Mapped[int]


class _Shelf(_Base):
    __tablename__ = "shelves"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))


class _Assignment(_Base):
    __tablename__ = "shelf_products"
    __table_args__ = (CheckConstraint("threshold >= 1"),)
    shelf_id: Mapped[str] = mapped_column(ForeignKey("shelves.id"), primary_key=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), primary_key=True)
    threshold: Mapped[int]


class _Scan(_Base):
    __tablename__ = "scans"
    sequence: Mapped[int] = mapped_column(Integer, primary_key=True)
    scan_id: Mapped[str] = mapped_column(String(36), unique=True)
    shelf_id: Mapped[str] = mapped_column(ForeignKey("shelves.id"), index=True)
    approved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    model_version: Mapped[str] = mapped_column(String(100))
    empty_shelf_confirmed: Mapped[bool] = mapped_column(Boolean)
    counts: Mapped[list["_Count"]] = relationship(order_by="_Count.product_id")


class _Count(_Base):
    __tablename__ = "scan_counts"
    __table_args__ = (CheckConstraint("predicted >= 0"), CheckConstraint("approved >= 0"))
    scan_sequence: Mapped[int] = mapped_column(ForeignKey("scans.sequence"), primary_key=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), primary_key=True)
    predicted: Mapped[int] = mapped_column(BigInteger)
    approved: Mapped[int] = mapped_column(BigInteger)


class InventoryStore:
    def __init__(self, database: Path | URL = DEFAULT_DATABASE, *, initialize: bool = False):
        if isinstance(database, URL):
            if database.drivername != "postgresql+psycopg":
                raise InventoryStorageError("The hosted database must use PostgreSQL.")
            self._insert = postgres_insert
            self._engine = create_engine(
                database, pool_pre_ping=True, pool_size=3, max_overflow=0, pool_timeout=10,
                connect_args={"connect_timeout": 10, "prepare_threshold": None},
            )
        else:
            path = Path(database)
            path.parent.mkdir(parents=True, exist_ok=True)
            self._insert = sqlite_insert
            self._engine = create_engine(URL.create("sqlite+pysqlite", database=str(path)))
            event.listen(self._engine, "connect", self._enable_foreign_keys)
            initialize = True
        self._sessions = sessionmaker(self._engine)
        if initialize:
            self._initialize()

    def _initialize(self) -> None:
        """Create the initial schema and seed the demo shelf."""
        try:
            with self._sessions.begin() as session:
                _Base.metadata.create_all(session.connection())
                session.execute(self._insert(_Product).on_conflict_do_nothing(index_elements=["id"]), [
                    {"id": product.id, "name": product.name, "position": position}
                    for position, product in enumerate(PRODUCTS)
                ])
                session.execute(self._insert(_Shelf).values(
                    id=DEFAULT_SHELF_ID, name="Demo shelf",
                ).on_conflict_do_nothing(index_elements=["id"]))
                session.execute(self._insert(_Assignment).on_conflict_do_nothing(
                    index_elements=["shelf_id", "product_id"],
                ), [
                    {"shelf_id": DEFAULT_SHELF_ID, "product_id": product.id, "threshold": DEFAULT_THRESHOLD}
                    for product in PRODUCTS
                ])
        except SQLAlchemyError:
            self.close()
            raise InventoryStorageError("The inventory database could not initialize.") from None

    @staticmethod
    def _enable_foreign_keys(connection, _record):
        cursor = connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys = ON")
        finally:
            cursor.close()

    def close(self) -> None:
        self._engine.dispose()

    def shelves(self) -> tuple[Shelf, ...]:
        with self._sessions() as session:
            return tuple(Shelf(shelf.id, shelf.name) for shelf in session.scalars(select(_Shelf).order_by(_Shelf.id)))

    def products_for(self, shelf_id: str) -> tuple[ShelfProduct, ...]:
        with self._sessions() as session:
            self._require_shelf(session, shelf_id)
            rows = session.execute(
                select(_Product.id, _Product.name, _Assignment.threshold)
                .join(_Assignment, _Assignment.product_id == _Product.id)
                .where(_Assignment.shelf_id == shelf_id)
                .order_by(_Product.position)
            )
            return tuple(ShelfProduct(product_id, name, threshold) for product_id, name, threshold in rows)

    @staticmethod
    def _require_shelf(session: Session, shelf_id: str) -> None:
        if session.get(_Shelf, shelf_id) is None:
            raise UnknownShelf("Choose a configured shelf.")

    def latest(self, shelf_id: str) -> Snapshot | None:
        with self._sessions() as session:
            self._require_shelf(session, shelf_id)
            scan = session.scalar(self._ordered_scans(shelf_id).limit(1))
            return self._snapshot(scan) if scan else None

    def history(self, shelf_id: str) -> tuple[Snapshot, ...]:
        with self._sessions() as session:
            self._require_shelf(session, shelf_id)
            return tuple(self._snapshot(scan) for scan in session.scalars(self._ordered_scans(shelf_id)))

    @staticmethod
    def _ordered_scans(shelf_id: str):
        return (
            select(_Scan).where(_Scan.shelf_id == shelf_id)
            .options(selectinload(_Scan.counts)).order_by(_Scan.sequence.desc())
        )

    @staticmethod
    def _snapshot(scan: _Scan) -> Snapshot:
        timestamp = scan.approved_at
        timestamp = timestamp.astimezone(timezone.utc) if timestamp.tzinfo else timestamp.replace(tzinfo=timezone.utc)
        return Snapshot(
            scan.scan_id, scan.shelf_id, timestamp,
            scan.model_version, scan.empty_shelf_confirmed,
            tuple(ScanCount(row.product_id, row.predicted, row.approved) for row in scan.counts),
        )

    def save_approved(
        self, *, scan_id: str, shelf_id: str, model_version: str, predicted: Mapping[str, int],
        approved: Mapping[str, int], empty_shelf_confirmed: bool,
    ) -> Snapshot:
        """Insert the scan once and save all counts in the same transaction."""
        timestamp = datetime.now(timezone.utc)
        counts = tuple(ScanCount(product_id, predicted[product_id], approved[product_id])
                       for product_id in sorted(approved))
        try:
            with self._sessions.begin() as session:
                # The unique key settles competing writes before either can add counts.
                sequence = session.execute(
                    self._insert(_Scan).values(
                        scan_id=scan_id, shelf_id=shelf_id, model_version=model_version,
                        approved_at=timestamp, empty_shelf_confirmed=empty_shelf_confirmed,
                    ).on_conflict_do_nothing(index_elements=["scan_id"]).returning(_Scan.sequence)
                ).scalar_one_or_none()

                if sequence is None:
                    previous = self._snapshot(session.scalars(
                        select(_Scan).where(_Scan.scan_id == scan_id).options(selectinload(_Scan.counts))
                    ).one())
                    if (previous.shelf_id, previous.model_version, previous.empty_shelf_confirmed, previous.counts) != (
                        shelf_id, model_version, empty_shelf_confirmed, counts,
                    ):
                        raise ScanConflict("This scan was already approved with different data.")
                    return previous

                assigned = set(session.scalars(
                    select(_Assignment.product_id).where(_Assignment.shelf_id == shelf_id)
                ))
                if assigned != set(approved) or assigned != set(predicted):
                    raise ScanConflict("The shelf products changed. Start a fresh review.")

                session.add_all(_Count(scan_sequence=sequence, product_id=row.product_id,
                                       predicted=row.predicted, approved=row.approved) for row in counts)
                return Snapshot(scan_id, shelf_id, timestamp, model_version, empty_shelf_confirmed, counts)
        except SQLAlchemyError:
            raise InventoryStorageError("The scan could not be saved. Inventory was left unchanged.") from None
