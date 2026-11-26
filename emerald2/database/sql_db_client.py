import json

from sqlalchemy import MetaData, create_engine, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker


class SyncDatabaseManager:
    def __init__(self, connection_string):
        self.connection_string = connection_string
        self.metadata = MetaData()
        self.engine = None
        self.SessionLocal = None

    def connect(self):
        if self.engine is None:
            self.engine = create_engine(self.connection_string, pool_pre_ping=True)
            self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False)

    def close(self):
        if self.engine is not None:
            self.engine.dispose()
            self.engine = self.SessionLocal = None


def _decode(value):
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except ValueError:
            return value
        if isinstance(parsed, (list, dict)):
            return parsed
    return value


class SqlDBClient:
    def __init__(self, connection_string):
        self.db_manager = SyncDatabaseManager(connection_string)
        self.metadata = self.db_manager.metadata

    def _session_factory(self):
        if self.db_manager.SessionLocal is None:
            raise RuntimeError("Call db_manager.connect() before executing SQL")
        return self.db_manager.SessionLocal

    def _select(self, statement, columns, decode=False):
        factory = self._session_factory()
        try:
            with factory.begin() as session:
                return [
                    {
                        column.name: _decode(value) if decode else value
                        for column, value in zip(columns, row)
                        if value is not None
                    }
                    for row in session.execute(statement)
                ]
        except SQLAlchemyError:
            return []

    def select_rows_from_table(self, table, condition):
        return self._select(select(table).where(condition), table.columns, decode=True)

    def select_with_join(
        self, table, join_table, join_condition, columns_for_select, filters=None
    ):
        left, right = join_condition
        columns = [
            (table.c[column] if column in table.c else join_table.c[column])
            if isinstance(column, str)
            else column
            for column in columns_for_select
        ]
        statement = select(*columns).select_from(table.join(join_table, left == right))
        for name, value in (filters or {}).items():
            if name in table.c:
                statement = statement.where(table.c[name] == value)
            elif name in join_table.c:
                statement = statement.where(join_table.c[name] == value)
        return self._select(statement, columns)

    def _write(self, statement):
        with self._session_factory().begin() as session:
            session.execute(statement)

    def insert_new_row(self, table, **kwargs):
        self._write(table.insert().values(**kwargs))

    def update_table_row(self, table, which_row_to_update, **kwargs):
        self._write(table.update().where(which_row_to_update).values(**kwargs))

    def delete_row_from_table(self, table, condition):
        self._write(table.delete().where(condition))
