import psycopg2
import mysql.connector
import sqlite3
from pymongo import MongoClient


allowed_query_types = {
    # Integer and numeric types
    "INT", "INTEGER", "BIGINT", "SMALLINT", "TINYINT",
    "DECIMAL", "NUMERIC", "REAL", "FLOAT", "DOUBLE", "DOUBLE PRECISION",
    "MONEY", "SMALLMONEY", "SERIAL", "BIGSERIAL",

    # Boolean types
    "BOOLEAN", "BIT",

    # String types
    "CHAR", "NCHAR", "VARCHAR", "NVARCHAR", "TEXT", "NTEXT",
    "CLOB", "NCLOB", "UUID", "ENUM", "SET",

    # Date and time types
    "DATE", "TIME", "TIMESTAMP", "DATETIME", "SMALLDATETIME", "INTERVAL",

    # Binary / blob types
    "BLOB", "BYTEA", "LONGRAW", "RAW",

    # JSON / XML types
    "JSON", "JSONB", "XML", "XMLTYPE",

    # Array types
    "ARRAY", "TEXT[]", "VARCHAR[]", "INT[]", "FLOAT[]", "DOUBLE[]",

    # Geometric / spatial types
    "GEOMETRY", "POINT", "LINESTRING", "POLYGON",
    "MULTIPOINT", "MULTILINESTRING", "MULTIPOLYGON", "GEOGRAPHY",

    # Other / special types
    "ROWID", "UROWID", "INTERVAL YEAR TO MONTH", "INTERVAL DAY TO SECOND",
    "PRIMARY KEY AUTOINCREMENT"
}



DB_SETTINGS = {
    "postgres": {
        "dbname": "mydb",
        "user": "admin",
        "password": "123admin321",
        "host": "127.0.0.1",
        "port": 5432
    },
    "mariadb": {
        "user": "admin",
        "password": "123admin321",
        "host": "localhost",
        "database": "mydb"
    },
    "sqlite": {
        "path": "mydb.sqlite"
    },
    "mongodb": {
        "uri": "mongodb://localhost:27017/",
        "database": "mydb"
    }
}


class DatabaseConnector:
    def __init__(self, settings):
        self.settings = settings
        self.connections = {}
    
    def connect_postgres(self):
        cfg = self.settings["postgres"]
        conn = psycopg2.connect(**cfg)
        self.connections["postgres"] = conn
        return conn
    
    def connect_mariadb(self):
        cfg = self.settings["mariadb"]
        conn = mysql.connector.connect(**cfg)
        self.connections["mariadb"] = conn
        return conn
    
    def connect_sqlite(self):
        cfg = self.settings["sqlite"]
        conn = sqlite3.connect(cfg["path"])
        self.connections["sqlite"] = conn
        return conn
    
    def connect_mongodb(self):
        cfg = self.settings["mongodb"]
        client = MongoClient(cfg["uri"])
        self.connections["mongodb"] = client[cfg["database"]]
        return self.connections["mongodb"]
    
    def get_connection(self, db_name):
        return self.connections.get(db_name)