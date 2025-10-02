import logging  # Logging for debugging and audit
import re  # Regular expressions for validating identifiers
from abc import ABC, abstractmethod  # Abstract base classes
from contextlib import contextmanager  # Context managers for cursor management
from typing import Any, Dict, List, Optional  # Type hints

import psycopg2  
import psycopg2.extras  
import mysql.connector   
import sqlite3  
from pymongo import MongoClient  

from .setting import DatabaseConnector, allowed_query_types

# Logger
# ========================
LOG = logging.getLogger(__name__)
LOG.setLevel(logging.DEBUG)  # Set log level to DEBUG


# Validators
# ========================

# Only letters and _ starting identifiers are allowed
query_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

# Allowed query data types (whitelist)
ALLOWED_query_TYPES = allowed_query_types

# Fields to mask in logs for security
MASKED_FIELDS = {"password", "token", "secret"}


def validate_identifier(name: str) -> str:
    """Validate table/column name to prevent query injection"""
    if name == "*":  
        return name
    if not query_IDENTIFIER.match(name):
        raise ValueError(f"Invalid identifier: {name}")
    return name


def validate_query_dtype(dtype: str) -> str:
    """Validate query data type (allow additional constraints)"""
    dt = dtype.upper().strip()
    base = dt.split()[0]  
    if base not in ALLOWED_query_TYPES:
        raise ValueError(f"Unsupported query type: {dtype}")
    return dt



def mask_sensitive(data: Dict[str, Any]) -> Dict[str, Any]:
    """Mask sensitive fields in logs"""
    return {k: ("***" if k.lower() in MASKED_FIELDS else v) for k, v in data.items()}


# Base Database Adapter with RBAC
# ========================
class DatabaseAdapter(ABC):
    """Abstract base class for CRUD with role-based access control."""

    def __init__(self, connector: DatabaseConnector, role: str = "user", current_user: str = None):
        """
        :param connector: DatabaseConnector instance
        :param role: 'admin' or 'user' (or 'sarparast' for admin)
        :param current_user: username to restrict normal users
        """
        self.connector = connector
        self.role = role.lower()
        self.current_user = current_user

    @abstractmethod
    def create_table(self, table: str, schema: Dict[str, str]) -> None: ...
    @abstractmethod
    def insert(self, table: str, data: Dict[str, Any]) -> List[Dict[str, Any]]: ...
    @abstractmethod
    def read(self, table: str, filters: Optional[Dict[str, Any]] = None,
            columns: Optional[List[str]] = None, limit: Optional[int] = None) -> List[Dict[str, Any]]: ...
    @abstractmethod
    def update(self, table: str, filters: Dict[str, Any], updates: Dict[str, Any]) -> List[Dict[str, Any]]: ...
    @abstractmethod
    def delete(self, table: str, filters: Dict[str, Any]) -> List[Dict[str, Any]]: ...

    def _apply_rbac_filter(self, filters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Apply RBAC:
        - Admin/sarparast bypass all filters
        - Normal users can only access/update their own records
        """
        filters = filters.copy() if filters else {}
        if self.role not in ("admin", "sarparast") and self.current_user:
            filters["username"] = self.current_user
        return filters

    # def __init__(self, connector: DatabaseConnector, role="user", current_user=None):
    #     super().__init__(connector, role, current_user)
    #     if "postgres" not in connector.connections:
    #         connector.connect_postgres()
    #     self.conn = connector.get_connection("postgres")

    @contextmanager
    def _cursor(self):
        """Cursor manager with commit/rollback"""
        cur = self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        try:
            yield cur
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise
        finally:
            cur.close()

    def create_table(self, table: str, schema: Dict[str, str]) -> None:
        cols = ", ".join(f"{validate_identifier(c)} {validate_query_dtype(t)}" for c, t in schema.items())
        query = f"CREATE TABLE IF NOT EXISTS {validate_identifier(table)} ({cols})"
        with self._cursor() as cur:
            cur.execute(query)

    def insert(self, table: str, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        cols = ", ".join(validate_identifier(c) for c in data)
        placeholders = ", ".join(["%s"] * len(data))
        query = f"INSERT INTO {validate_identifier(table)} ({cols}) VALUES ({placeholders}) RETURNING *"
        LOG.debug("INSERT %s => %s", table, mask_sensitive(data))
        with self._cursor() as cur:
            cur.execute(query, list(data.values()))
            return [dict(cur.fetchone())]

    def read(self, table: str, filters=None, columns=None, limit=None) -> List[Dict[str, Any]]:
        filters = self._apply_rbac_filter(filters)
        cols = ", ".join(validate_identifier(c) for c in (columns or ["*"]))
        query = f"SELECT {cols} FROM {validate_identifier(table)}"
        params = []
        if filters:
            cond = " AND ".join(f"{validate_identifier(k)}=%s" for k in filters)
            query += f" WHERE {cond}"
            params = list(filters.values())
        if limit:
            query += " LIMIT %s"
            params.append(limit)
        with self._cursor() as cur:
            cur.execute(query, params)
            return [dict(r) for r in cur.fetchall()]

    def update(self, table: str, filters: Dict[str, Any], updates: Dict[str, Any]) -> List[Dict[str, Any]]:
        filters = self._apply_rbac_filter(filters)
        if not filters:
            raise ValueError("Unsafe UPDATE without filters")
        set_clause = ", ".join(f"{validate_identifier(k)}=%s" for k in updates)
        where_clause = " AND ".join(f"{validate_identifier(k)}=%s" for k in filters)
        query = f"UPDATE {validate_identifier(table)} SET {set_clause} WHERE {where_clause} RETURNING *"
        with self._cursor() as cur:
            cur.execute(query, list(updates.values()) + list(filters.values()))
            return [dict(r) for r in cur.fetchall()]

    def delete(self, table: str, filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        filters = self._apply_rbac_filter(filters)
        if not filters:
            raise ValueError("Unsafe DELETE without filters")
        where_clause = " AND ".join(f"{validate_identifier(k)}=%s" for k in filters)
        query = f"DELETE FROM {validate_identifier(table)} WHERE {where_clause} RETURNING *"
        with self._cursor() as cur:
            cur.execute(query, list(filters.values()))
            return [dict(r) for r in cur.fetchall()]


# MariaDB Adapter
# ========================
class MariaDBAdapter(DatabaseAdapter):
    """MariaDB adapter with CRUD + RBAC"""

    def __init__(self, connector: DatabaseConnector, role="user", current_user=None):
        super().__init__(connector, role, current_user)
        if "mariadb" not in connector.connections:
            connector.connect_mariadb()
        self.conn = connector.get_connection("mariadb")

    @contextmanager
    def _cursor(self):
        cur = self.conn.cursor(dictionary=True)
        try:
            yield cur
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise
        finally:
            cur.close()

    def create_table(self, table, schema):
        cols = ", ".join(f"{validate_identifier(c)} {validate_query_dtype(t)}" for c, t in schema.items())
        query = f"CREATE TABLE IF NOT EXISTS {validate_identifier(table)} ({cols})"
        with self._cursor() as cur:
            cur.execute(query)

    def insert(self, table, data):
        cols = ", ".join(validate_identifier(c) for c in data)
        placeholders = ", ".join(["%s"] * len(data))
        query = f"INSERT INTO {validate_identifier(table)} ({cols}) VALUES ({placeholders})"
        with self._cursor() as cur:
            cur.execute(query, list(data.values()))
            return [{"acknowledged": True, "lastrowid": cur.lastrowid}]

    def read(self, table, filters=None, columns=None, limit=None):
        filters = self._apply_rbac_filter(filters)
        cols = ", ".join(validate_identifier(c) for c in (columns or ["*"]))
        query = f"SELECT {cols} FROM {validate_identifier(table)}"
        params = []
        if filters:
            cond = " AND ".join(f"{validate_identifier(k)}=%s" for k in filters)
            query += f" WHERE {cond}"
            params = list(filters.values())
        if limit:
            query += " LIMIT %s"
            params.append(limit)
        with self._cursor() as cur:
            cur.execute(query, params)
            return [dict(r) for r in cur.fetchall()]

    def update(self, table, filters, updates):
        filters = self._apply_rbac_filter(filters)
        if not filters:
            raise ValueError("Unsafe UPDATE without filters")
        set_clause = ", ".join(f"{validate_identifier(k)}=%s" for k in updates)
        where_clause = " AND ".join(f"{validate_identifier(k)}=%s" for k in filters)
        query = f"UPDATE {validate_identifier(table)} SET {set_clause} WHERE {where_clause}"
        with self._cursor() as cur:
            cur.execute(query, list(updates.values()) + list(filters.values()))
            return [{"acknowledged": True, "rowcount": cur.rowcount}]

    def delete(self, table, filters):
        filters = self._apply_rbac_filter(filters)
        if not filters:
            raise ValueError("Unsafe DELETE without filters")
        where_clause = " AND ".join(f"{validate_identifier(k)}=%s" for k in filters)
        query = f"DELETE FROM {validate_identifier(table)} WHERE {where_clause}"
        with self._cursor() as cur:
            cur.execute(query, list(filters.values()))
            return [{"acknowledged": True, "rowcount": cur.rowcount}]


# SQLiteAdapter
# ========================
class SQLiteAdapter(DatabaseAdapter):
    """SQLite Adapter adapter with CRUD + RBAC"""

    def __init__(self, connector: DatabaseConnector, role="user", current_user=None):
        super().__init__(connector, role, current_user)
        # اتصال به sqlite
        if "sqlite" not in connector.connections:
            connector.connect_sqlite()
        self.conn = connector.get_connection("sqlite")
        self.conn.row_factory = sqlite3.Row  # row factory برای برگردوندن dict

    @contextmanager
    def _cursor(self):
        cur = self.conn.cursor()
        try:
            yield cur
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise
        finally:
            cur.close()

    def create_table(self, table, schema):
        cols = ", ".join(f"{validate_identifier(c)} {validate_query_dtype(t)}" for c, t in schema.items())
        query = f"CREATE TABLE IF NOT EXISTS {validate_identifier(table)} ({cols})"
        with self._cursor() as cur:
            cur.execute(query)

    def insert(self, table, data):
        cols = ", ".join(validate_identifier(c) for c in data)
        placeholders = ", ".join(["?"] * len(data))
        query = f"INSERT INTO {validate_identifier(table)} ({cols}) VALUES ({placeholders})"
        with self._cursor() as cur:
            cur.execute(query, list(data.values()))
            return [{"acknowledged": True, "lastrowid": cur.lastrowid}]

    def read(self, table, filters=None, columns=None, limit=None):
        filters = self._apply_rbac_filter(filters)
        cols = ", ".join(validate_identifier(c) for c in (columns or ["*"]))
        query = f"SELECT {cols} FROM {validate_identifier(table)}"
        params = []
        if filters:
            cond = " AND ".join(f"{validate_identifier(k)}=?" for k in filters)
            query += f" WHERE {cond}"
            params = list(filters.values())
        if limit:
            query += " LIMIT ?"
            params.append(limit)
        with self._cursor() as cur:
            cur.execute(query, params)
            return [dict(r) for r in cur.fetchall()]

    def update(self, table, filters, updates):
        filters = self._apply_rbac_filter(filters)
        if not filters:
            raise ValueError("Unsafe UPDATE without filters")
        set_clause = ", ".join(f"{validate_identifier(k)}=?" for k in updates)
        where_clause = " AND ".join(f"{validate_identifier(k)}=?" for k in filters)
        query = f"UPDATE {validate_identifier(table)} SET {set_clause} WHERE {where_clause}"
        with self._cursor() as cur:
            cur.execute(query, list(updates.values()) + list(filters.values()))
            return [{"acknowledged": True, "rowcount": cur.rowcount}]

    def delete(self, table, filters):
        filters = self._apply_rbac_filter(filters)
        if not filters:
            raise ValueError("Unsafe DELETE without filters")
        where_clause = " AND ".join(f"{validate_identifier(k)}=?" for k in filters)
        query = f"DELETE FROM {validate_identifier(table)} WHERE {where_clause}"
        with self._cursor() as cur:
            cur.execute(query, list(filters.values()))
            return [{"acknowledged": True, "rowcount": cur.rowcount}]


# MongoDB Adapter
# ========================
class MongoAdapter(DatabaseAdapter):
    """MongoDB adapter with CRUD + RBAC"""

    def __init__(self, connector: DatabaseConnector, role="user", current_user=None):
        super().__init__(connector, role, current_user)
        if "mongodb" not in connector.connections:
            connector.connect_mongodb()
        self.db = connector.get_connection("mongodb")

    def create_table(self, table, schema=None):
        """Create collection (MongoDB)"""
        self.db.create_collection(validate_identifier(table), capped=False)

    def insert(self, table, data):
        coll = self.db[validate_identifier(table)]
        res = coll.insert_one(data)
        return [{"acknowledged": res.acknowledged, "inserted_id": str(res.inserted_id)}]

    def read(self, table, filters=None, columns=None, limit=None):
        filters = self._apply_rbac_filter(filters)
        coll = self.db[validate_identifier(table)]
        proj = {c: 1 for c in columns} if columns else None
        cursor = coll.find(filters or {}, proj, limit=limit)
        return [{**doc, "_id": str(doc["_id"])} for doc in cursor]

    def update(self, table, filters, updates):
        filters = self._apply_rbac_filter(filters)
        if not filters:
            raise ValueError("Unsafe UPDATE without filters")
        coll = self.db[validate_identifier(table)]
        res = coll.update_many(filters, {"$set": updates})
        return [{"acknowledged": res.acknowledged, "matched": res.matched_count, "modified": res.modified_count}]

    def delete(self, table, filters):
        filters = self._apply_rbac_filter(filters)
        if not filters:
            raise ValueError("Unsafe DELETE without filters")
        coll = self.db[validate_identifier(table)]
        res = coll.delete_many(filters)
        return [{"acknowledged": res.acknowledged, "deleted": res.deleted_count}]
