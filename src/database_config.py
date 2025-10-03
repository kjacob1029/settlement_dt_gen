"""
Database Configuration Handler
Handles PostgreSQL database configuration and connection management
"""

import os
from typing import Dict, Optional
from dataclasses import dataclass
from dotenv import load_dotenv
import psycopg2
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine


@dataclass
class DatabaseConfig:
    """Database configuration class"""
    host: str
    port: int
    database: str
    username: str
    password: str
    schema: str = 'public'
    
    def __post_init__(self):
        """Validate configuration after initialization"""
        if not all([self.host, self.database, self.username, self.password]):
            raise ValueError("Missing required database configuration parameters")
    
    @classmethod
    def from_env(cls, env_prefix: str = 'DB_') -> 'DatabaseConfig':
        """
        Create DatabaseConfig from environment variables
        
        Args:
            env_prefix: Prefix for environment variable names
            
        Returns:
            DatabaseConfig instance
        """
        load_dotenv()
        
        return cls(
            host=os.getenv(f'{env_prefix}HOST', 'localhost'),
            port=int(os.getenv(f'{env_prefix}PORT', '5432')),
            database=os.getenv(f'{env_prefix}DATABASE', 'settlement_db'),
            username=os.getenv(f'{env_prefix}USERNAME', 'postgres'),
            password=os.getenv(f'{env_prefix}PASSWORD', ''),
            schema=os.getenv(f'{env_prefix}SCHEMA', 'public')
        )
    
    @classmethod
    def from_dict(cls, config_dict: Dict) -> 'DatabaseConfig':
        """
        Create DatabaseConfig from dictionary
        
        Args:
            config_dict: Dictionary containing database configuration
            
        Returns:
            DatabaseConfig instance
        """
        return cls(
            host=config_dict.get('host', 'localhost'),
            port=config_dict.get('port', 5432),
            database=config_dict.get('database', 'settlement_db'),
            username=config_dict.get('username', 'postgres'),
            password=config_dict.get('password', ''),
            schema=config_dict.get('schema', 'public')
        )
    
    def get_connection_string(self, driver: str = 'postgresql') -> str:
        """
        Get SQLAlchemy connection string
        
        Args:
            driver: Database driver (postgresql, postgresql+psycopg2)
            
        Returns:
            Connection string
        """
        return f"{driver}://{self.username}:{self.password}@{self.host}:{self.port}/{self.database}"
    
    def get_psycopg2_params(self) -> Dict[str, str]:
        """
        Get psycopg2 connection parameters
        
        Returns:
            Dictionary of connection parameters
        """
        return {
            'host': self.host,
            'port': self.port,
            'database': self.database,
            'user': self.username,
            'password': self.password
        }
    
    def test_connection(self, verbose: bool = False) -> bool:
        """
        Test database connection
        
        Args:
            verbose: Whether to print detailed error information
            
        Returns:
            True if connection successful, False otherwise
        """
        try:
            with psycopg2.connect(**self.get_psycopg2_params()) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT 1")
                    if verbose:
                        print("Connection successful!")
                    return True
        except Exception as e:
            if verbose:
                print(f"Connection failed with error: {e}")
                print(f"Connection parameters: {self.get_psycopg2_params()}")
            return False


class DatabaseManager:
    """Manages database connections and operations"""
    
    def __init__(self, config: DatabaseConfig):
        """
        Initialize database manager
        
        Args:
            config: Database configuration
        """
        self.config = config
        self._engine: Optional[Engine] = None
    
    @property
    def engine(self) -> Engine:
        """Get SQLAlchemy engine, creating it if necessary"""
        if self._engine is None:
            connection_string = self.config.get_connection_string('postgresql+psycopg2')
            self._engine = create_engine(
                connection_string,
                echo=False,
                pool_pre_ping=True,
                pool_recycle=3600
            )
        return self._engine
    
    def test_connection(self) -> bool:
        """
        Test database connection using SQLAlchemy
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return True
        except Exception:
            return False
    
    def create_schema_if_not_exists(self, schema_name: str) -> bool:
        """
        Create schema if it doesn't exist
        
        Args:
            schema_name: Name of the schema to create
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with self.engine.connect() as conn:
                conn.execute(text(f"CREATE SCHEMA IF NOT EXISTS {schema_name}"))
                conn.commit()
            return True
        except Exception as e:
            print(f"Error creating schema: {e}")
            return False
    
    def table_exists(self, table_name: str, schema: str = None) -> bool:
        """
        Check if table exists in database
        
        Args:
            table_name: Name of the table
            schema: Schema name (defaults to config schema)
            
        Returns:
            True if table exists, False otherwise
        """
        if schema is None:
            schema = self.config.schema
            
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_schema = %s 
                        AND table_name = %s
                    )
                """), (schema, table_name))
                return result.fetchone()[0]
        except Exception:
            return False
    
    def get_table_info(self, table_name: str, schema: str = None) -> Dict:
        """
        Get table information
        
        Args:
            table_name: Name of the table
            schema: Schema name (defaults to config schema)
            
        Returns:
            Dictionary with table information
        """
        if schema is None:
            schema = self.config.schema
            
        try:
            with self.engine.connect() as conn:
                # Get column information
                columns_result = conn.execute(text("""
                    SELECT column_name, data_type, is_nullable, column_default
                    FROM information_schema.columns
                    WHERE table_schema = %s AND table_name = %s
                    ORDER BY ordinal_position
                """), (schema, table_name))
                
                columns = [dict(row._mapping) for row in columns_result]
                
                # Get row count
                count_result = conn.execute(text(f'SELECT COUNT(*) FROM "{schema}"."{table_name}"'))
                row_count = count_result.fetchone()[0]
                
                return {
                    'table_name': table_name,
                    'schema': schema,
                    'columns': columns,
                    'row_count': row_count
                }
        except Exception as e:
            return {'error': str(e)}
    
    def close(self):
        """Close database connections"""
        if self._engine:
            self._engine.dispose()
            self._engine = None


def create_env_template():
    """Create a template .env file for database configuration"""
    env_content = """# Database Configuration
DB_HOST=localhost
DB_PORT=5432
DB_DATABASE=settlement_db
DB_USERNAME=postgres
DB_PASSWORD=your_password_here
DB_SCHEMA=public

# Example configurations for different environments
# DB_HOST=your-db-server.com
# DB_PORT=5432
# DB_DATABASE=production_db
# DB_USERNAME=db_user
# DB_PASSWORD=secure_password
# DB_SCHEMA=settlement_data
"""
    
    with open('.env.template', 'w') as f:
        f.write(env_content)
    
    print("Created .env.template file. Copy to .env and update with your database configuration.")
