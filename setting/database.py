from setting.setting import DatabaseConnector, DB_SETTINGS
from setting.crud import (
    SQLiteAdapter, 
    # PostgresAdapter, 
    MariaDBAdapter, 
    MongoAdapter,
    ) 

class Database:
    
    def __init__(self, db_type: str, role="user", current_user=None):
        self.connector = DatabaseConnector(DB_SETTINGS)  
        self.db_type = db_type.lower()

        if self.db_type == "sqlite":
            self.adapter = SQLiteAdapter(self.connector, role, current_user)
        # elif self.db_type == "postgres":
        #     self.adapter = PostgresAdapter(self.connector, role, current_user)
        elif self.db_type == "mariadb":
            self.adapter = MariaDBAdapter(self.connector, role, current_user)
        elif self.db_type == "mongodb":
            self.adapter = MongoAdapter(self.connector, role, current_user)
        else:
            raise ValueError(f"Unsupported database type: {db_type}")

    # Forwarding methods to the Adapter
    def create_table(self, *args, **kwargs):
        return self.adapter.create_table(*args, **kwargs)

    def insert(self, *args, **kwargs):
        return self.adapter.insert(*args, **kwargs)

    def read(self, *args, **kwargs):
        return self.adapter.read(*args, **kwargs)

    def update(self, *args, **kwargs):
        return self.adapter.update(*args, **kwargs)

    def delete(self, *args, **kwargs):
        return self.adapter.delete(*args, **kwargs)
