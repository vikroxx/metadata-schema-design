"""SQLModel table models for the DVH_ADMIN Oracle 18c schema.

SQLModel is the application-facing model layer. SQLAlchemy column constructs
are used only where Oracle-specific DDL is required (identity columns, CLOB
JSON, emulated enums/booleans, named constraints, and explicit indexes).
"""

import enum
import json
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Enum as SAEnum,
    ForeignKey,
    Identity,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.oracle import CLOB, TIMESTAMP
from sqlalchemy.types import TypeDecorator
from sqlmodel import Field, Relationship, SQLModel


SCHEMA_NAME = "DVH_ADMIN"

NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

# DVH_ADMIN is the login/default schema. Keep table metadata unqualified so
# Oracle reflection and Alembic autogenerate see each table exactly once.
SQLModel.metadata.naming_convention = NAMING_CONVENTION


class OracleJSON(TypeDecorator[Any]):
    """Serialize JSON-compatible Python values into an Oracle CLOB."""

    impl = CLOB
    cache_ok = True

    def process_bind_param(self, value: Any, dialect: Any) -> str | None:
        if value is None:
            return None
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

    def process_result_value(self, value: Any, dialect: Any) -> Any:
        if value is None:
            return None
        if hasattr(value, "read"):
            value = value.read()
        if isinstance(value, bytes):
            value = value.decode("utf-8")
        return json.loads(value)


class ConnectionStatus(str, enum.Enum):
    NOT_STARTED = "not_started"
    INPROGRESS = "in_progress"
    PASS = "pass"
    FAIL = "fail"


class RelationshipType(str, enum.Enum):
    SEMANTIC = "semantic"
    STRUCTURAL = "structural"


class RelationshipCardinality(str, enum.Enum):
    ONE_TO_ONE = "one_to_one"
    MANY_TO_ONE = "many_to_one"


class OracleTableType(str, enum.Enum):
    TABLE = "table"
    VIEW = "view"
    MATERIALIZED_VIEW = "materialized_view"
    SYNONYM = "synonym"


class ElasticsearchTargetType(str, enum.Enum):
    INDEX = "index"
    DATA_STREAM = "data_stream"
    ALIAS = "alias"


class IndexSortOrder(str, enum.Enum):
    ASC = "asc"
    DESC = "desc"


class Neo4jPatternCardinality(str, enum.Enum):
    UNKNOWN = "unknown"
    ONE_TO_MANY = "one_to_many"
    MANY_TO_MANY = "many_to_many"


class Neo4jPatternOrigin(str, enum.Enum):
    INTROSPECTED = "introspected"
    CURATED = "curated"


class Neo4jEntityType(str, enum.Enum):
    NODE = "node"
    RELATIONSHIP = "relationship"


def oracle_enum(enum_class: type[enum.Enum], constraint_name: str) -> SAEnum:
    """Return a named VARCHAR2 + CHECK enum suitable for Oracle/Alembic."""

    values = [str(item.value) for item in enum_class]
    return SAEnum(
        enum_class,
        name=constraint_name,
        native_enum=False,
        create_constraint=True,
        validate_strings=True,
        values_callable=lambda members: [str(item.value) for item in members],
        length=max(map(len, values)),
    )


def oracle_boolean(constraint_name: str) -> Boolean:
    """Return a named NUMBER(1) + CHECK boolean for Oracle/Alembic."""

    return Boolean(create_constraint=True, name=constraint_name)


def schema_fk(table_name: str, column_name: str = "id") -> str:
    return f"{table_name}.{column_name}"


def identity_column() -> Column[int]:
    return Column(Integer, Identity(), primary_key=True)


class RecordBase(SQLModel):
    """Common lifecycle fields for independently managed records."""

    is_active: bool = Field(
        default=True,
        sa_type=oracle_boolean("is_active"),
        nullable=False,
        sa_column_kwargs={"server_default": text("1")},
    )
    created_at: datetime | None = Field(
        default=None,
        sa_type=TIMESTAMP(timezone=True),
        nullable=False,
        sa_column_kwargs={"server_default": text("SYSTIMESTAMP")},
    )
    updated_at: datetime | None = Field(
        default=None,
        sa_type=TIMESTAMP(timezone=True),
        nullable=False,
        sa_column_kwargs={
            "server_default": text("SYSTIMESTAMP"),
            "onupdate": func.current_timestamp(),
        },
    )


class Datasource(RecordBase, table=True):
    __tablename__ = "datasource"
    __table_args__ = (UniqueConstraint("name", name="uq_datasource_name"),)

    id: int | None = Field(default=None, sa_column=identity_column())
    name: str = Field(sa_column=Column(String(255), nullable=False))
    engine_type: str = Field(sa_column=Column(String(64), nullable=False))

    oracle_databases: list["OracleDatabase"] = Relationship(
        back_populates="datasource"
    )
    elasticsearch_targets: list["ElasticsearchTarget"] = Relationship(
        back_populates="datasource"
    )
    neo4j_databases: list["Neo4jDatabase"] = Relationship(
        back_populates="datasource"
    )
    threads: list["ChatThread"] = Relationship(back_populates="datasource")


class OracleDatabase(RecordBase, table=True):
    __tablename__ = "oracle_database"
    __table_args__ = (
        UniqueConstraint(
            "datasource_id", "name", name="uq_odb_datasource_name"
        ),
    )

    id: int | None = Field(default=None, sa_column=identity_column())
    datasource_id: int = Field(
        sa_column=Column(
            Integer, ForeignKey(schema_fk("datasource")), nullable=False
        )
    )
    name: str = Field(sa_column=Column(String(255), nullable=False))
    description: str | None = Field(default=None, sa_column=Column(Text))
    env_var: str = Field(sa_column=Column(String(255), nullable=False))
    version: str | None = Field(default=None, sa_column=Column(String(64)))
    metadata_status: ConnectionStatus = Field(
        default=ConnectionStatus.NOT_STARTED,
        sa_column=Column(
            oracle_enum(ConnectionStatus, "metadata_status"),
            nullable=False,
            server_default=ConnectionStatus.NOT_STARTED.value,
        ),
    )
    connectivity_status: ConnectionStatus = Field(
        default=ConnectionStatus.NOT_STARTED,
        sa_column=Column(
            oracle_enum(ConnectionStatus, "connectivity_status"),
            nullable=False,
            server_default=ConnectionStatus.NOT_STARTED.value,
        ),
    )
    auto_refresh_interval_hours: int | None = Field(
        default=None, sa_column=Column(Integer)
    )
    metadata_refreshed_at: datetime | None = Field(
        default=None, sa_column=Column(TIMESTAMP(timezone=True))
    )
    metadata_updated_at: datetime | None = Field(
        default=None, sa_column=Column(TIMESTAMP(timezone=True))
    )

    datasource: "Datasource" = Relationship(back_populates="oracle_databases")
    schemas: list["OracleSchema"] = Relationship(back_populates="database")


class OracleSchema(RecordBase, table=True):
    __tablename__ = "oracle_schema"
    __table_args__ = (
        UniqueConstraint("database_id", "name", name="uq_oschema_db_name"),
    )

    id: int | None = Field(default=None, sa_column=identity_column())
    database_id: int = Field(
        sa_column=Column(
            Integer, ForeignKey(schema_fk("oracle_database")), nullable=False
        )
    )
    name: str = Field(sa_column=Column(String(128), nullable=False))
    description: str | None = Field(default=None, sa_column=Column(Text))
    embedding_status: ConnectionStatus = Field(
        default=ConnectionStatus.NOT_STARTED,
        sa_column=Column(
            oracle_enum(ConnectionStatus, "embedding_status"),
            nullable=False,
            server_default=ConnectionStatus.NOT_STARTED.value,
        ),
    )

    database: "OracleDatabase" = Relationship(back_populates="schemas")
    tables: list["OracleTable"] = Relationship(back_populates="schema")


class OracleTable(RecordBase, table=True):
    __tablename__ = "oracle_table"
    __table_args__ = (
        UniqueConstraint("schema_id", "name", name="uq_otable_schema_name"),
        CheckConstraint("metadata_json IS JSON", name="metadata_json"),
    )

    id: int | None = Field(default=None, sa_column=identity_column())
    schema_id: int = Field(
        sa_column=Column(
            Integer, ForeignKey(schema_fk("oracle_schema")), nullable=False
        )
    )
    name: str = Field(sa_column=Column(String(128), nullable=False))
    alias: str | None = Field(default=None, sa_column=Column(String(255)))
    description: str | None = Field(default=None, sa_column=Column(Text))
    table_type: OracleTableType = Field(
        sa_column=Column(
            oracle_enum(OracleTableType, "table_type"), nullable=False
        )
    )
    grain: str | None = Field(default=None, sa_column=Column(String(1000)))
    metadata_json: dict[str, Any] | None = Field(
        default=None, sa_column=Column(OracleJSON())
    )
    metadata_status: ConnectionStatus = Field(
        default=ConnectionStatus.NOT_STARTED,
        sa_column=Column(
            oracle_enum(ConnectionStatus, "metadata_status"),
            nullable=False,
            server_default=ConnectionStatus.NOT_STARTED.value,
        ),
    )
    embedding_status: ConnectionStatus = Field(
        default=ConnectionStatus.NOT_STARTED,
        sa_column=Column(
            oracle_enum(ConnectionStatus, "embedding_status"),
            nullable=False,
            server_default=ConnectionStatus.NOT_STARTED.value,
        ),
    )
    metadata_refreshed_at: datetime | None = Field(
        default=None, sa_column=Column(TIMESTAMP(timezone=True))
    )
    metadata_updated_at: datetime | None = Field(
        default=None, sa_column=Column(TIMESTAMP(timezone=True))
    )

    schema: "OracleSchema" = Relationship(back_populates="tables")
    columns: list["OracleColumn"] = Relationship(
        back_populates="table",
        sa_relationship_kwargs={"foreign_keys": "OracleColumn.table_id"},
    )
    indexes: list["OracleIndex"] = Relationship(back_populates="table")
    outgoing_relationships: list["OracleRelationship"] = Relationship(
        back_populates="source_table",
        sa_relationship_kwargs={
            "foreign_keys": "OracleRelationship.source_table_id"
        },
    )
    incoming_relationships: list["OracleRelationship"] = Relationship(
        back_populates="target_table",
        sa_relationship_kwargs={
            "foreign_keys": "OracleRelationship.target_table_id"
        },
    )


class OracleColumn(RecordBase, table=True):
    __tablename__ = "oracle_column"
    __table_args__ = (
        UniqueConstraint("table_id", "name", name="uq_ocol_table_name"),
        UniqueConstraint(
            "table_id", "ordinal_position", name="uq_ocol_table_ordinal"
        ),
        UniqueConstraint(
            "table_id", "primary_key_position", name="uq_ocol_table_pkpos"
        ),
        CheckConstraint("ordinal_position >= 1", name="ordinal_positive"),
        CheckConstraint(
            "primary_key_position IS NULL OR primary_key_position >= 1",
            name="pk_position_positive",
        ),
        CheckConstraint("metadata_json IS JSON", name="metadata_json"),
    )

    id: int | None = Field(default=None, sa_column=identity_column())
    table_id: int = Field(
        sa_column=Column(
            Integer, ForeignKey(schema_fk("oracle_table")), nullable=False
        )
    )
    name: str = Field(sa_column=Column(String(128), nullable=False))
    alias: str | None = Field(default=None, sa_column=Column(String(255)))
    description: str | None = Field(default=None, sa_column=Column(Text))
    data_type: str = Field(sa_column=Column(String(512), nullable=False))
    ordinal_position: int = Field(sa_column=Column(Integer, nullable=False))
    is_nullable: bool = Field(
        sa_column=Column(oracle_boolean("is_nullable"), nullable=False)
    )
    primary_key_position: int | None = Field(
        default=None, sa_column=Column(Integer)
    )
    metadata_json: dict[str, Any] | None = Field(
        default=None, sa_column=Column(OracleJSON())
    )
    metadata_status: ConnectionStatus = Field(
        default=ConnectionStatus.NOT_STARTED,
        sa_column=Column(
            oracle_enum(ConnectionStatus, "metadata_status"),
            nullable=False,
            server_default=ConnectionStatus.NOT_STARTED.value,
        ),
    )

    table: "OracleTable" = Relationship(
        back_populates="columns",
        sa_relationship_kwargs={"foreign_keys": "OracleColumn.table_id"},
    )
    index_memberships: list["OracleIndexColumn"] = Relationship(
        back_populates="column"
    )
    source_relationship_memberships: list["OracleRelationshipColumn"] = (
        Relationship(
            back_populates="source_column",
            sa_relationship_kwargs={
                "foreign_keys": "OracleRelationshipColumn.source_column_id"
            },
        )
    )
    target_relationship_memberships: list["OracleRelationshipColumn"] = (
        Relationship(
            back_populates="target_column",
            sa_relationship_kwargs={
                "foreign_keys": "OracleRelationshipColumn.target_column_id"
            },
        )
    )


class OracleIndex(RecordBase, table=True):
    __tablename__ = "oracle_index"
    __table_args__ = (
        UniqueConstraint("table_id", "name", name="uq_oidx_table_name"),
    )

    id: int | None = Field(default=None, sa_column=identity_column())
    table_id: int = Field(
        sa_column=Column(
            Integer, ForeignKey(schema_fk("oracle_table")), nullable=False
        )
    )
    name: str = Field(sa_column=Column(String(128), nullable=False))
    index_type: str = Field(sa_column=Column(String(64), nullable=False))
    is_unique: bool = Field(
        sa_column=Column(oracle_boolean("is_unique"), nullable=False)
    )

    table: "OracleTable" = Relationship(back_populates="indexes")
    columns: list["OracleIndexColumn"] = Relationship(
        back_populates="index",
        sa_relationship_kwargs={
            "cascade": "all, delete-orphan",
            "passive_deletes": True,
            "order_by": "OracleIndexColumn.position",
        },
    )


class OracleIndexColumn(SQLModel, table=True):
    __tablename__ = "oracle_index_column"
    __table_args__ = (
        CheckConstraint("position >= 1", name="position_positive"),
        Index("ix_oidxcol_column", "column_id"),
    )

    index_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey(schema_fk("oracle_index"), ondelete="CASCADE"),
            primary_key=True,
        )
    )
    position: int = Field(
        sa_column=Column(Integer, primary_key=True, nullable=False)
    )
    column_id: int | None = Field(
        default=None,
        sa_column=Column(Integer, ForeignKey(schema_fk("oracle_column"))),
    )
    expression: str | None = Field(default=None, sa_column=Column(Text))
    sort_order: IndexSortOrder = Field(
        sa_column=Column(
            oracle_enum(IndexSortOrder, "sort_order"), nullable=False
        )
    )

    index: "OracleIndex" = Relationship(back_populates="columns")
    column: OracleColumn | None = Relationship(
        back_populates="index_memberships"
    )


class OracleRelationship(RecordBase, table=True):
    __tablename__ = "oracle_relationship"
    __table_args__ = (
        UniqueConstraint("source_table_id", "name", name="uq_orel_source_name"),
        Index("ix_orel_target_table", "target_table_id"),
    )

    id: int | None = Field(default=None, sa_column=identity_column())
    name: str | None = Field(default=None, sa_column=Column(String(128)))
    relationship_type: RelationshipType = Field(
        sa_column=Column(
            oracle_enum(RelationshipType, "relationship_type"), nullable=False
        )
    )
    cardinality: RelationshipCardinality = Field(
        sa_column=Column(
            oracle_enum(RelationshipCardinality, "cardinality"), nullable=False
        )
    )
    source_table_id: int = Field(
        sa_column=Column(
            Integer, ForeignKey(schema_fk("oracle_table")), nullable=False
        )
    )
    target_table_id: int = Field(
        sa_column=Column(
            Integer, ForeignKey(schema_fk("oracle_table")), nullable=False
        )
    )

    source_table: "OracleTable" = Relationship(
        back_populates="outgoing_relationships",
        sa_relationship_kwargs={
            "foreign_keys": "OracleRelationship.source_table_id"
        },
    )
    target_table: "OracleTable" = Relationship(
        back_populates="incoming_relationships",
        sa_relationship_kwargs={
            "foreign_keys": "OracleRelationship.target_table_id"
        },
    )
    column_pairs: list["OracleRelationshipColumn"] = Relationship(
        back_populates="relationship",
        sa_relationship_kwargs={
            "cascade": "all, delete-orphan",
            "passive_deletes": True,
            "order_by": "OracleRelationshipColumn.position",
        },
    )


class OracleRelationshipColumn(SQLModel, table=True):
    __tablename__ = "oracle_relationship_column"
    __table_args__ = (
        CheckConstraint("position >= 1", name="position_positive"),
        Index("ix_orelcol_source_col", "source_column_id"),
        Index("ix_orelcol_target_col", "target_column_id"),
    )

    relationship_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey(schema_fk("oracle_relationship"), ondelete="CASCADE"),
            primary_key=True,
        )
    )
    position: int = Field(
        sa_column=Column(Integer, primary_key=True, nullable=False)
    )
    source_column_id: int = Field(
        sa_column=Column(
            Integer, ForeignKey(schema_fk("oracle_column")), nullable=False
        )
    )
    target_column_id: int = Field(
        sa_column=Column(
            Integer, ForeignKey(schema_fk("oracle_column")), nullable=False
        )
    )

    relationship: "OracleRelationship" = Relationship(
        back_populates="column_pairs"
    )
    source_column: "OracleColumn" = Relationship(
        back_populates="source_relationship_memberships",
        sa_relationship_kwargs={
            "foreign_keys": "OracleRelationshipColumn.source_column_id"
        },
    )
    target_column: "OracleColumn" = Relationship(
        back_populates="target_relationship_memberships",
        sa_relationship_kwargs={
            "foreign_keys": "OracleRelationshipColumn.target_column_id"
        },
    )


class ElasticsearchTarget(RecordBase, table=True):
    """An Elasticsearch index, data stream, or alias exposed by a datasource."""

    __tablename__ = "elasticsearch_target"
    __table_args__ = (
        UniqueConstraint(
            "datasource_id", "name", name="uq_estarget_datasource_name"
        ),
        CheckConstraint("metadata_json IS JSON", name="metadata_json"),
    )

    id: int | None = Field(default=None, sa_column=identity_column())
    datasource_id: int = Field(
        sa_column=Column(
            Integer, ForeignKey(schema_fk("datasource")), nullable=False
        )
    )
    name: str = Field(sa_column=Column(String(255), nullable=False))
    target_type: ElasticsearchTargetType = Field(
        sa_column=Column(
            oracle_enum(ElasticsearchTargetType, "target_type"),
            nullable=False,
        )
    )
    description: str | None = Field(default=None, sa_column=Column(Text))
    document_grain: str | None = Field(
        default=None, sa_column=Column(String(1000))
    )
    env_var: str = Field(sa_column=Column(String(255), nullable=False))
    metadata_json: dict[str, Any] | None = Field(
        default=None, sa_column=Column(OracleJSON())
    )
    metadata_status: ConnectionStatus = Field(
        default=ConnectionStatus.NOT_STARTED,
        sa_column=Column(
            oracle_enum(ConnectionStatus, "metadata_status"),
            nullable=False,
            server_default=ConnectionStatus.NOT_STARTED.value,
        ),
    )
    connectivity_status: ConnectionStatus = Field(
        default=ConnectionStatus.NOT_STARTED,
        sa_column=Column(
            oracle_enum(ConnectionStatus, "connectivity_status"),
            nullable=False,
            server_default=ConnectionStatus.NOT_STARTED.value,
        ),
    )
    embedding_status: ConnectionStatus = Field(
        default=ConnectionStatus.NOT_STARTED,
        sa_column=Column(
            oracle_enum(ConnectionStatus, "embedding_status"),
            nullable=False,
            server_default=ConnectionStatus.NOT_STARTED.value,
        ),
    )
    auto_refresh_interval_hours: int | None = Field(
        default=None, sa_column=Column(Integer)
    )
    metadata_refreshed_at: datetime | None = Field(
        default=None, sa_column=Column(TIMESTAMP(timezone=True))
    )
    metadata_updated_at: datetime | None = Field(
        default=None, sa_column=Column(TIMESTAMP(timezone=True))
    )

    datasource: "Datasource" = Relationship(
        back_populates="elasticsearch_targets"
    )
    fields: list["ElasticsearchField"] = Relationship(
        back_populates="target",
        sa_relationship_kwargs={
            "foreign_keys": "ElasticsearchField.target_id"
        },
    )


class ElasticsearchField(RecordBase, table=True):
    """A searchable Elasticsearch field, object child, or multi-field."""

    __tablename__ = "elasticsearch_field"
    __table_args__ = (
        UniqueConstraint(
            "target_id", "field_path", name="uq_esfield_target_path"
        ),
        Index(
            "ix_esfield_parent_multi", "parent_field_id", "is_multi_field"
        ),
        Index("ix_esfield_target_type", "target_id", "data_type"),
        CheckConstraint("metadata_json IS JSON", name="metadata_json"),
    )

    id: int | None = Field(default=None, sa_column=identity_column())
    target_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey(schema_fk("elasticsearch_target")),
            nullable=False,
        )
    )
    parent_field_id: int | None = Field(
        default=None,
        sa_column=Column(
            Integer, ForeignKey(schema_fk("elasticsearch_field"))
        ),
    )
    field_path: str = Field(sa_column=Column(String(1000), nullable=False))
    alias: str | None = Field(default=None, sa_column=Column(String(255)))
    description: str | None = Field(default=None, sa_column=Column(Text))
    data_type: str | None = Field(
        default=None, sa_column=Column(String(128))
    )
    is_multi_field: bool = Field(
        default=False,
        sa_type=oracle_boolean("is_multi_field"),
        nullable=False,
        sa_column_kwargs={"server_default": text("0")},
    )
    is_runtime: bool = Field(
        default=False,
        sa_type=oracle_boolean("is_runtime"),
        nullable=False,
        sa_column_kwargs={"server_default": text("0")},
    )
    is_searchable: bool = Field(
        default=False,
        sa_type=oracle_boolean("is_searchable"),
        nullable=False,
        sa_column_kwargs={"server_default": text("0")},
    )
    is_aggregatable: bool = Field(
        default=False,
        sa_type=oracle_boolean("is_aggregatable"),
        nullable=False,
        sa_column_kwargs={"server_default": text("0")},
    )
    is_metadata_field: bool = Field(
        default=False,
        sa_type=oracle_boolean("is_metadata_field"),
        nullable=False,
        sa_column_kwargs={"server_default": text("0")},
    )
    nested_path: str | None = Field(
        default=None, sa_column=Column(String(1000))
    )
    has_type_conflict: bool = Field(
        default=False,
        sa_type=oracle_boolean("has_type_conflict"),
        nullable=False,
        sa_column_kwargs={"server_default": text("0")},
    )
    metadata_json: dict[str, Any] | None = Field(
        default=None, sa_column=Column(OracleJSON())
    )
    metadata_status: ConnectionStatus = Field(
        default=ConnectionStatus.NOT_STARTED,
        sa_column=Column(
            oracle_enum(ConnectionStatus, "metadata_status"),
            nullable=False,
            server_default=ConnectionStatus.NOT_STARTED.value,
        ),
    )
    metadata_refreshed_at: datetime | None = Field(
        default=None, sa_column=Column(TIMESTAMP(timezone=True))
    )
    metadata_updated_at: datetime | None = Field(
        default=None, sa_column=Column(TIMESTAMP(timezone=True))
    )

    target: "ElasticsearchTarget" = Relationship(
        back_populates="fields",
        sa_relationship_kwargs={
            "foreign_keys": "ElasticsearchField.target_id"
        },
    )
    parent_field: Optional["ElasticsearchField"] = Relationship(
        back_populates="child_fields",
        sa_relationship_kwargs={
            "foreign_keys": "ElasticsearchField.parent_field_id",
            "remote_side": "ElasticsearchField.id",
        },
    )
    child_fields: list["ElasticsearchField"] = Relationship(
        back_populates="parent_field",
        sa_relationship_kwargs={
            "foreign_keys": "ElasticsearchField.parent_field_id"
        },
    )


class Neo4jDatabase(RecordBase, table=True):
    """One Neo4j database connected directly to a datasource."""

    __tablename__ = "neo4j_database"
    __table_args__ = (
        UniqueConstraint(
            "datasource_id", "name", name="uq_n4jdb_datasource_name"
        ),
        CheckConstraint("metadata_json IS JSON", name="metadata_json"),
    )

    id: int | None = Field(default=None, sa_column=identity_column())
    datasource_id: int = Field(
        sa_column=Column(
            Integer, ForeignKey(schema_fk("datasource")), nullable=False
        )
    )
    name: str = Field(sa_column=Column(String(255), nullable=False))
    description: str | None = Field(default=None, sa_column=Column(Text))
    env_var: str = Field(sa_column=Column(String(255), nullable=False))
    version: str | None = Field(default=None, sa_column=Column(String(64)))
    metadata_json: dict[str, Any] | None = Field(
        default=None, sa_column=Column(OracleJSON())
    )
    metadata_status: ConnectionStatus = Field(
        default=ConnectionStatus.NOT_STARTED,
        sa_column=Column(
            oracle_enum(ConnectionStatus, "metadata_status"),
            nullable=False,
            server_default=ConnectionStatus.NOT_STARTED.value,
        ),
    )
    connectivity_status: ConnectionStatus = Field(
        default=ConnectionStatus.NOT_STARTED,
        sa_column=Column(
            oracle_enum(ConnectionStatus, "connectivity_status"),
            nullable=False,
            server_default=ConnectionStatus.NOT_STARTED.value,
        ),
    )
    auto_refresh_interval_hours: int | None = Field(
        default=None, sa_column=Column(Integer)
    )
    metadata_refreshed_at: datetime | None = Field(
        default=None, sa_column=Column(TIMESTAMP(timezone=True))
    )
    metadata_updated_at: datetime | None = Field(
        default=None, sa_column=Column(TIMESTAMP(timezone=True))
    )

    datasource: "Datasource" = Relationship(back_populates="neo4j_databases")
    labels: list["Neo4jLabel"] = Relationship(back_populates="database")
    relationship_types: list["Neo4jRelationshipType"] = Relationship(
        back_populates="database"
    )
    indexes: list["Neo4jIndex"] = Relationship(back_populates="database")
    constraints: list["Neo4jConstraint"] = Relationship(
        back_populates="database"
    )


class Neo4jLabel(RecordBase, table=True):
    """A node label discovered in a Neo4j database."""

    __tablename__ = "neo4j_label"
    __table_args__ = (
        UniqueConstraint("database_id", "name", name="uq_n4jlabel_db_name"),
        CheckConstraint("metadata_json IS JSON", name="metadata_json"),
    )

    id: int | None = Field(default=None, sa_column=identity_column())
    database_id: int = Field(
        sa_column=Column(
            Integer, ForeignKey(schema_fk("neo4j_database")), nullable=False
        )
    )
    name: str = Field(sa_column=Column(String(255), nullable=False))
    alias: str | None = Field(default=None, sa_column=Column(String(255)))
    description: str | None = Field(default=None, sa_column=Column(Text))
    metadata_json: dict[str, Any] | None = Field(
        default=None, sa_column=Column(OracleJSON())
    )
    metadata_status: ConnectionStatus = Field(
        default=ConnectionStatus.NOT_STARTED,
        sa_column=Column(
            oracle_enum(ConnectionStatus, "metadata_status"),
            nullable=False,
            server_default=ConnectionStatus.NOT_STARTED.value,
        ),
    )
    embedding_status: ConnectionStatus = Field(
        default=ConnectionStatus.NOT_STARTED,
        sa_column=Column(
            oracle_enum(ConnectionStatus, "embedding_status"),
            nullable=False,
            server_default=ConnectionStatus.NOT_STARTED.value,
        ),
    )
    metadata_refreshed_at: datetime | None = Field(
        default=None, sa_column=Column(TIMESTAMP(timezone=True))
    )
    metadata_updated_at: datetime | None = Field(
        default=None, sa_column=Column(TIMESTAMP(timezone=True))
    )

    database: "Neo4jDatabase" = Relationship(back_populates="labels")
    properties: list["Neo4jLabelProperty"] = Relationship(
        back_populates="label"
    )
    outgoing_patterns: list["Neo4jRelationshipPattern"] = Relationship(
        back_populates="source_label",
        sa_relationship_kwargs={
            "foreign_keys": "Neo4jRelationshipPattern.source_label_id"
        },
    )
    incoming_patterns: list["Neo4jRelationshipPattern"] = Relationship(
        back_populates="target_label",
        sa_relationship_kwargs={
            "foreign_keys": "Neo4jRelationshipPattern.target_label_id"
        },
    )


class Neo4jLabelProperty(RecordBase, table=True):
    """Queryable property metadata scoped to one node label."""

    __tablename__ = "neo4j_label_property"
    __table_args__ = (
        UniqueConstraint("label_id", "name", name="uq_n4jlprop_label_name"),
        CheckConstraint("metadata_json IS JSON", name="metadata_json"),
    )

    id: int | None = Field(default=None, sa_column=identity_column())
    label_id: int = Field(
        sa_column=Column(
            Integer, ForeignKey(schema_fk("neo4j_label")), nullable=False
        )
    )
    name: str = Field(sa_column=Column(String(255), nullable=False))
    alias: str | None = Field(default=None, sa_column=Column(String(255)))
    description: str | None = Field(default=None, sa_column=Column(Text))
    data_type: str | None = Field(default=None, sa_column=Column(String(128)))
    has_type_conflict: bool = Field(
        default=False,
        sa_type=oracle_boolean("has_type_conflict"),
        nullable=False,
        sa_column_kwargs={"server_default": text("0")},
    )
    is_mandatory: bool | None = Field(
        default=None, sa_column=Column(oracle_boolean("is_mandatory"))
    )
    metadata_json: dict[str, Any] | None = Field(
        default=None, sa_column=Column(OracleJSON())
    )
    metadata_status: ConnectionStatus = Field(
        default=ConnectionStatus.NOT_STARTED,
        sa_column=Column(
            oracle_enum(ConnectionStatus, "metadata_status"),
            nullable=False,
            server_default=ConnectionStatus.NOT_STARTED.value,
        ),
    )

    label: "Neo4jLabel" = Relationship(back_populates="properties")


class Neo4jRelationshipType(RecordBase, table=True):
    """A relationship type discovered in a Neo4j database."""

    __tablename__ = "neo4j_relationship_type"
    __table_args__ = (
        UniqueConstraint("database_id", "name", name="uq_n4jrtype_db_name"),
        CheckConstraint("metadata_json IS JSON", name="metadata_json"),
    )

    id: int | None = Field(default=None, sa_column=identity_column())
    database_id: int = Field(
        sa_column=Column(
            Integer, ForeignKey(schema_fk("neo4j_database")), nullable=False
        )
    )
    name: str = Field(sa_column=Column(String(255), nullable=False))
    alias: str | None = Field(default=None, sa_column=Column(String(255)))
    description: str | None = Field(default=None, sa_column=Column(Text))
    metadata_json: dict[str, Any] | None = Field(
        default=None, sa_column=Column(OracleJSON())
    )
    metadata_status: ConnectionStatus = Field(
        default=ConnectionStatus.NOT_STARTED,
        sa_column=Column(
            oracle_enum(ConnectionStatus, "metadata_status"),
            nullable=False,
            server_default=ConnectionStatus.NOT_STARTED.value,
        ),
    )
    embedding_status: ConnectionStatus = Field(
        default=ConnectionStatus.NOT_STARTED,
        sa_column=Column(
            oracle_enum(ConnectionStatus, "embedding_status"),
            nullable=False,
            server_default=ConnectionStatus.NOT_STARTED.value,
        ),
    )
    metadata_refreshed_at: datetime | None = Field(
        default=None, sa_column=Column(TIMESTAMP(timezone=True))
    )
    metadata_updated_at: datetime | None = Field(
        default=None, sa_column=Column(TIMESTAMP(timezone=True))
    )

    database: "Neo4jDatabase" = Relationship(
        back_populates="relationship_types"
    )
    properties: list["Neo4jRelationshipProperty"] = Relationship(
        back_populates="relationship_type"
    )
    patterns: list["Neo4jRelationshipPattern"] = Relationship(
        back_populates="relationship_type"
    )


class Neo4jRelationshipProperty(RecordBase, table=True):
    """Queryable property metadata scoped to one relationship type."""

    __tablename__ = "neo4j_relationship_property"
    __table_args__ = (
        UniqueConstraint(
            "relationship_type_id", "name", name="uq_n4jrprop_type_name"
        ),
        CheckConstraint("metadata_json IS JSON", name="metadata_json"),
    )

    id: int | None = Field(default=None, sa_column=identity_column())
    relationship_type_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey(schema_fk("neo4j_relationship_type")),
            nullable=False,
        )
    )
    name: str = Field(sa_column=Column(String(255), nullable=False))
    alias: str | None = Field(default=None, sa_column=Column(String(255)))
    description: str | None = Field(default=None, sa_column=Column(Text))
    data_type: str | None = Field(default=None, sa_column=Column(String(128)))
    has_type_conflict: bool = Field(
        default=False,
        sa_type=oracle_boolean("has_type_conflict"),
        nullable=False,
        sa_column_kwargs={"server_default": text("0")},
    )
    is_mandatory: bool | None = Field(
        default=None, sa_column=Column(oracle_boolean("is_mandatory"))
    )
    metadata_json: dict[str, Any] | None = Field(
        default=None, sa_column=Column(OracleJSON())
    )
    metadata_status: ConnectionStatus = Field(
        default=ConnectionStatus.NOT_STARTED,
        sa_column=Column(
            oracle_enum(ConnectionStatus, "metadata_status"),
            nullable=False,
            server_default=ConnectionStatus.NOT_STARTED.value,
        ),
    )

    relationship_type: "Neo4jRelationshipType" = Relationship(
        back_populates="properties"
    )


class Neo4jRelationshipPattern(RecordBase, table=True):
    """A directed source-label/type/target-label pattern."""

    __tablename__ = "neo4j_relationship_pattern"
    __table_args__ = (
        UniqueConstraint(
            "relationship_type_id",
            "source_label_id",
            "target_label_id",
            name="uq_n4jpattern_type_src_tgt",
        ),
        Index("ix_n4jpattern_source", "source_label_id"),
        Index("ix_n4jpattern_target", "target_label_id"),
        CheckConstraint("metadata_json IS JSON", name="metadata_json"),
    )

    id: int | None = Field(default=None, sa_column=identity_column())
    relationship_type_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey(schema_fk("neo4j_relationship_type")),
            nullable=False,
        )
    )
    source_label_id: int = Field(
        sa_column=Column(
            Integer, ForeignKey(schema_fk("neo4j_label")), nullable=False
        )
    )
    target_label_id: int = Field(
        sa_column=Column(
            Integer, ForeignKey(schema_fk("neo4j_label")), nullable=False
        )
    )
    cardinality: Neo4jPatternCardinality = Field(
        default=Neo4jPatternCardinality.UNKNOWN,
        sa_column=Column(
            oracle_enum(Neo4jPatternCardinality, "cardinality"),
            nullable=False,
            server_default=Neo4jPatternCardinality.UNKNOWN.value,
        ),
    )
    origin: Neo4jPatternOrigin = Field(
        default=Neo4jPatternOrigin.INTROSPECTED,
        sa_column=Column(
            oracle_enum(Neo4jPatternOrigin, "origin"),
            nullable=False,
            server_default=Neo4jPatternOrigin.INTROSPECTED.value,
        ),
    )
    discovery_method: str | None = Field(
        default=None, sa_column=Column(String(64))
    )
    description: str | None = Field(default=None, sa_column=Column(Text))
    metadata_json: dict[str, Any] | None = Field(
        default=None, sa_column=Column(OracleJSON())
    )

    relationship_type: "Neo4jRelationshipType" = Relationship(
        back_populates="patterns"
    )
    source_label: "Neo4jLabel" = Relationship(
        back_populates="outgoing_patterns",
        sa_relationship_kwargs={
            "foreign_keys": "Neo4jRelationshipPattern.source_label_id"
        },
    )
    target_label: "Neo4jLabel" = Relationship(
        back_populates="incoming_patterns",
        sa_relationship_kwargs={
            "foreign_keys": "Neo4jRelationshipPattern.target_label_id"
        },
    )


class Neo4jIndex(RecordBase, table=True):
    """Search-performance and semantic index metadata from Neo4j."""

    __tablename__ = "neo4j_index"
    __table_args__ = (
        UniqueConstraint("database_id", "name", name="uq_n4jindex_db_name"),
        CheckConstraint(
            "labels_or_types_json IS JSON", name="labels_or_types_json"
        ),
        CheckConstraint("properties_json IS JSON", name="properties_json"),
        CheckConstraint("options_json IS JSON", name="options_json"),
        CheckConstraint("metadata_json IS JSON", name="metadata_json"),
    )

    id: int | None = Field(default=None, sa_column=identity_column())
    database_id: int = Field(
        sa_column=Column(
            Integer, ForeignKey(schema_fk("neo4j_database")), nullable=False
        )
    )
    name: str = Field(sa_column=Column(String(255), nullable=False))
    index_type: str = Field(sa_column=Column(String(64), nullable=False))
    entity_type: Neo4jEntityType = Field(
        sa_column=Column(
            oracle_enum(Neo4jEntityType, "entity_type"), nullable=False
        )
    )
    labels_or_types_json: list[str] | None = Field(
        default=None, sa_column=Column(OracleJSON())
    )
    properties_json: list[str] | None = Field(
        default=None, sa_column=Column(OracleJSON())
    )
    options_json: dict[str, Any] | None = Field(
        default=None, sa_column=Column(OracleJSON())
    )
    state: str | None = Field(default=None, sa_column=Column(String(32)))
    owning_constraint: str | None = Field(
        default=None, sa_column=Column(String(255))
    )
    metadata_json: dict[str, Any] | None = Field(
        default=None, sa_column=Column(OracleJSON())
    )

    database: "Neo4jDatabase" = Relationship(back_populates="indexes")


class Neo4jConstraint(RecordBase, table=True):
    """Uniqueness, existence, type, and key guarantees from Neo4j."""

    __tablename__ = "neo4j_constraint"
    __table_args__ = (
        UniqueConstraint(
            "database_id", "name", name="uq_n4jconstraint_db_name"
        ),
        CheckConstraint(
            "labels_or_types_json IS JSON", name="labels_or_types_json"
        ),
        CheckConstraint("properties_json IS JSON", name="properties_json"),
        CheckConstraint("metadata_json IS JSON", name="metadata_json"),
    )

    id: int | None = Field(default=None, sa_column=identity_column())
    database_id: int = Field(
        sa_column=Column(
            Integer, ForeignKey(schema_fk("neo4j_database")), nullable=False
        )
    )
    name: str = Field(sa_column=Column(String(255), nullable=False))
    constraint_type: str = Field(sa_column=Column(String(64), nullable=False))
    entity_type: Neo4jEntityType = Field(
        sa_column=Column(
            oracle_enum(Neo4jEntityType, "entity_type"), nullable=False
        )
    )
    labels_or_types_json: list[str] | None = Field(
        default=None, sa_column=Column(OracleJSON())
    )
    properties_json: list[str] | None = Field(
        default=None, sa_column=Column(OracleJSON())
    )
    property_type: str | None = Field(
        default=None, sa_column=Column(String(128))
    )
    owned_index: str | None = Field(
        default=None, sa_column=Column(String(255))
    )
    metadata_json: dict[str, Any] | None = Field(
        default=None, sa_column=Column(OracleJSON())
    )

    database: "Neo4jDatabase" = Relationship(back_populates="constraints")


class AppUser(RecordBase, table=True):
    __tablename__ = "app_user"

    user_id: str = Field(
        sa_column=Column(String(128), primary_key=True, nullable=False)
    )

    threads: list["ChatThread"] = Relationship(back_populates="user")


class ChatThread(RecordBase, table=True):
    __tablename__ = "chat_thread"
    __table_args__ = (
        Index("ix_thread_user", "user_id"),
        Index("ix_thread_datasource", "datasource_id"),
    )

    id: int | None = Field(default=None, sa_column=identity_column())
    user_id: str = Field(
        sa_column=Column(
            String(128),
            ForeignKey(schema_fk("app_user", "user_id")),
            nullable=False,
        )
    )
    datasource_id: int = Field(
        sa_column=Column(
            Integer, ForeignKey(schema_fk("datasource")), nullable=False
        )
    )
    title: str | None = Field(default=None, sa_column=Column(String(500)))

    user: "AppUser" = Relationship(back_populates="threads")
    datasource: "Datasource" = Relationship(back_populates="threads")
    conversations: list["Conversation"] = Relationship(
        back_populates="thread",
        sa_relationship_kwargs={"order_by": "Conversation.turn_number"},
    )


class Conversation(RecordBase, table=True):
    __tablename__ = "conversation"
    __table_args__ = (
        UniqueConstraint("thread_id", "turn_number", name="uq_conv_thread_turn"),
        CheckConstraint("turn_number >= 1", name="turn_positive"),
        CheckConstraint("content_json IS JSON", name="content_json"),
    )

    id: int | None = Field(default=None, sa_column=identity_column())
    thread_id: int = Field(
        sa_column=Column(
            Integer, ForeignKey(schema_fk("chat_thread")), nullable=False
        )
    )
    turn_number: int = Field(sa_column=Column(Integer, nullable=False))
    user_query: str = Field(sa_column=Column(Text, nullable=False))
    content_json: dict[str, Any] | None = Field(
        default=None, sa_column=Column(OracleJSON())
    )

    thread: "ChatThread" = Relationship(back_populates="conversations")
