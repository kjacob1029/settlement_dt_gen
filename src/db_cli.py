#!/usr/bin/env python3
"""
Database CLI for Settlement Date Generator
Command-line interface for database operations
"""

import click
from datetime import datetime, timedelta
from rich.console import Console
from rich.prompt import Prompt, Confirm
from rich.panel import Panel
import sys
import os

# Add src directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from settlement_calculator import SettlementCalculator
from table_generator import TableGenerator
from database_config import DatabaseConfig, DatabaseManager, create_env_template
from database_loader import SettlementDataLoader


@click.group()
@click.version_option(version="1.0.0")
def db_cli():
    """Database operations for Settlement Date Generator"""
    pass


@db_cli.command()
@click.option('--config-file', '-f', 
              help='Path to configuration file (JSON or .env)')
@click.option('--host', 
              help='Database host')
@click.option('--port', type=int, default=5432,
              help='Database port')
@click.option('--database', 
              help='Database name')
@click.option('--username', 
              help='Database username')
@click.option('--password', 
              help='Database password')
@click.option('--schema', default='public',
              help='Database schema')
@click.option('--table', 'table_name', required=True,
              help='Name of the table to create')
@click.option('--drop-if-exists', is_flag=True, default=False,
              help='Drop table if it already exists')
def create_table(config_file, host, port, database, username, password, schema, table_name, drop_if_exists):
    """Create settlement dates table in the database"""
    
    console = Console()
    
    try:
        # Get database configuration
        if config_file:
            # Load from specified config file
            console.print(f"[yellow]Loading config from file: {config_file}[/yellow]")
            config = DatabaseConfig.from_env()  # Load from .env file
        else:
            # Load from environment variables first, then override with CLI args
            config = DatabaseConfig.from_env()
            
            # Override with command line arguments if provided
            if host:
                config.host = host
            if port != 5432:  # Only override if different from default
                config.port = port
            if database:
                config.database = database
            if username:
                config.username = username
            if password:
                config.password = password
            if schema != 'public':  # Only override if different from default
                config.schema = schema
        
        # Test connection
        console.print("[blue]Testing database connection...[/blue]")
        if not config.test_connection():
            console.print("[red]Failed to connect to database. Please check your configuration.[/red]")
            sys.exit(1)
        
        console.print("[green]Database connection successful![/green]")
        
        # Create database manager and loader
        db_manager = DatabaseManager(config)
        loader = SettlementDataLoader(db_manager, console)
        
        # Create table
        console.print(f"[blue]Creating table: {schema}.{table_name}[/blue]")
        success = loader.create_settlement_table(table_name, schema, drop_if_exists)
        
        if success:
            console.print(f"[green]Table {schema}.{table_name} created successfully![/green]")
        else:
            console.print(f"[red]Failed to create table {schema}.{table_name}[/red]")
            sys.exit(1)
            
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@db_cli.command()
@click.option('--config-file', '-f', 
              help='Path to configuration file (JSON or .env)')
@click.option('--host', 
              help='Database host')
@click.option('--port', type=int, default=5432,
              help='Database port')
@click.option('--database', 
              help='Database name')
@click.option('--username', 
              help='Database username')
@click.option('--password', 
              help='Database password')
@click.option('--schema', default='public',
              help='Database schema')
@click.option('--table', 'table_name', required=True,
              help='Name of the table to load data into')
@click.option('--start', '-s', 'start_date', required=True,
              help='Start date for settlement calculation (YYYY-MM-DD)')
@click.option('--end', '-e', 'end_date', required=True,
              help='End date for settlement calculation (YYYY-MM-DD)')
@click.option('--rule', '-r', 'settlement_rule', default='T+1',
              help='Settlement rule (e.g., T+2, T+1, T+0)')
@click.option('--market', '-m', default='US',
              help='Market identifier (US, UK, DE, etc.)')
@click.option('--country', default='US',
              help='Country code for holiday calendar')
@click.option('--weekends', is_flag=True, default=False,
              help='Include weekend trade dates')
@click.option('--batch-size', default=1000,
              help='Batch size for loading data')
@click.option('--upsert', is_flag=True, default=True,
              help='Use upsert to handle duplicates')
def load_data(config_file, host, port, database, username, password, schema, table_name,
              start_date, end_date, settlement_rule, market, country, weekends, batch_size, upsert):
    """Load settlement dates into database table"""
    
    console = Console()
    
    try:
        # Get database configuration
        if config_file:
            config = DatabaseConfig.from_env()
        else:
            # Load from environment variables first, then override with CLI args
            config = DatabaseConfig.from_env()
            
            # Override with command line arguments if provided
            if host:
                config.host = host
            if port != 5432:
                config.port = port
            if database:
                config.database = database
            if username:
                config.username = username
            if password:
                config.password = password
            if schema != 'public':
                config.schema = schema
        
        # Test connection
        console.print("[blue]Testing database connection...[/blue]")
        if not config.test_connection():
            console.print("[red]Failed to connect to database. Please check your configuration.[/red]")
            sys.exit(1)
        
        console.print("[green]Database connection successful![/green]")
        
        # Generate settlement data
        console.print("[blue]Generating settlement dates...[/blue]")
        calculator = SettlementCalculator(country=country)
        
        start_dt = datetime.strptime(start_date, '%Y-%m-%d')
        end_dt = datetime.strptime(end_date, '%Y-%m-%d')
        
        df = calculator.generate_settlement_table(
            start_dt, end_dt, settlement_rule, weekends, market
        )
        
        if df.empty:
            console.print("[red]No settlement dates generated for the specified range[/red]")
            sys.exit(1)
        
        console.print(f"[green]Generated {len(df)} settlement dates[/green]")
        
        # Load data into database
        db_manager = DatabaseManager(config)
        loader = SettlementDataLoader(db_manager, console)
        
        result = loader.load_settlement_data(
            df, table_name, schema, settlement_rule, country, batch_size, upsert
        )
        
        if 'error' in result:
            console.print(f"[red]Error loading data: {result['error']}[/red]")
            sys.exit(1)
        
        console.print(f"[green]Successfully loaded {result['rows_processed']} rows into {result['table_name']}[/green]")
        
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@db_cli.command()
@click.option('--config-file', '-f', 
              help='Path to configuration file (JSON or .env)')
@click.option('--host', 
              help='Database host')
@click.option('--port', type=int, default=5432,
              help='Database port')
@click.option('--database', 
              help='Database name')
@click.option('--username', 
              help='Database username')
@click.option('--password', 
              help='Database password')
@click.option('--schema', default='public',
              help='Database schema')
@click.option('--table', 'table_name', required=True,
              help='Name of the table to query')
@click.option('--start', '-s', 'start_date',
              help='Start date filter (YYYY-MM-DD)')
@click.option('--end', '-e', 'end_date',
              help='End date filter (YYYY-MM-DD)')
@click.option('--market', '-m',
              help='Market filter')
@click.option('--rule', '-r', 'settlement_rule',
              help='Settlement rule filter')
@click.option('--limit', default=100,
              help='Maximum number of rows to return')
def query(config_file, host, port, database, username, password, schema, table_name,
          start_date, end_date, market, settlement_rule, limit):
    """Query settlement dates from database table"""
    
    console = Console()
    
    try:
        # Get database configuration
        if config_file:
            config = DatabaseConfig.from_env()
        else:
            # Load from environment variables first, then override with CLI args
            config = DatabaseConfig.from_env()
            
            # Override with command line arguments if provided
            if host:
                config.host = host
            if port != 5432:
                config.port = port
            if database:
                config.database = database
            if username:
                config.username = username
            if password:
                config.password = password
            if schema != 'public':
                config.schema = schema
        
        # Test connection
        console.print("[blue]Testing database connection...[/blue]")
        if not config.test_connection():
            console.print("[red]Failed to connect to database. Please check your configuration.[/red]")
            sys.exit(1)
        
        console.print("[green]Database connection successful![/green]")
        
        # Query data
        db_manager = DatabaseManager(config)
        loader = SettlementDataLoader(db_manager, console)
        
        df = loader.query_settlement_data(
            table_name, start_date, end_date, market, settlement_rule, limit, schema
        )
        
        if df.empty:
            console.print("[yellow]No data found matching the criteria[/yellow]")
            return
        
        # Display results
        generator = TableGenerator(console)
        generator.generate_rich_table(df, title=f"Query Results from {schema}.{table_name}")
        
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@db_cli.command()
@click.option('--config-file', '-f', 
              help='Path to configuration file (JSON or .env)')
@click.option('--host', 
              help='Database host')
@click.option('--port', type=int, default=5432,
              help='Database port')
@click.option('--database', 
              help='Database name')
@click.option('--username', 
              help='Database username')
@click.option('--password', 
              help='Database password')
@click.option('--schema', default='public',
              help='Database schema')
@click.option('--table', 'table_name', required=True,
              help='Name of the table to summarize')
def summary(config_file, host, port, database, username, password, schema, table_name):
    """Show summary information about a settlement dates table"""
    
    console = Console()
    
    try:
        # Get database configuration
        if config_file:
            config = DatabaseConfig.from_env()
        else:
            # Load from environment variables first, then override with CLI args
            config = DatabaseConfig.from_env()
            
            # Override with command line arguments if provided
            if host:
                config.host = host
            if port != 5432:
                config.port = port
            if database:
                config.database = database
            if username:
                config.username = username
            if password:
                config.password = password
            if schema != 'public':
                config.schema = schema
        
        # Test connection
        console.print("[blue]Testing database connection...[/blue]")
        if not config.test_connection():
            console.print("[red]Failed to connect to database. Please check your configuration.[/red]")
            sys.exit(1)
        
        console.print("[green]Database connection successful![/green]")
        
        # Get table summary
        db_manager = DatabaseManager(config)
        loader = SettlementDataLoader(db_manager, console)
        
        loader.display_table_summary(table_name, schema)
        
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@db_cli.command()
def setup_env():
    """Create a template .env file for database configuration"""
    
    console = Console()
    
    try:
        create_env_template()
        console.print("[green]Created .env.template file[/green]")
        console.print("[blue]Copy this file to .env and update with your database configuration[/blue]")
        
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@db_cli.command()
@click.option('--config-file', '-f', 
              help='Path to configuration file (JSON or .env)')
@click.option('--host', 
              help='Database host')
@click.option('--port', type=int, default=5432,
              help='Database port')
@click.option('--database', 
              help='Database name')
@click.option('--username', 
              help='Database username')
@click.option('--password', 
              help='Database password')
@click.option('--verbose', '-v', is_flag=True, default=False,
              help='Show detailed error information')
def test_connection(config_file, host, port, database, username, password, verbose):
    """Test database connection"""
    
    console = Console()
    
    try:
        # Get database configuration
        if config_file:
            config = DatabaseConfig.from_env()
        else:
            # Load from environment variables first, then override with CLI args
            config = DatabaseConfig.from_env()
            
            # Override with command line arguments if provided
            if host:
                config.host = host
            if port != 5432:
                config.port = port
            if database:
                config.database = database
            if username:
                config.username = username
            if password:
                config.password = password
        
        # Test connection
        console.print("[blue]Testing database connection...[/blue]")
        console.print(f"Host: {config.host}")
        console.print(f"Port: {config.port}")
        console.print(f"Database: {config.database}")
        console.print(f"Username: {config.username}")
        
        if config.test_connection(verbose=verbose):
            console.print("[green]Database connection successful![/green]")
        else:
            console.print("[red]Database connection failed![/red]")
            if verbose:
                console.print("[yellow]Use --verbose flag to see detailed error information[/yellow]")
            sys.exit(1)
        
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


if __name__ == '__main__':
    db_cli()
