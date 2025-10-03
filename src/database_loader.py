"""
Database Loader for Settlement Date Data
Handles loading settlement date data into PostgreSQL tables
"""

from typing import Optional, Dict, Any, List
from datetime import datetime
import pandas as pd
from sqlalchemy import text, MetaData, Table, Column, String, Date, Integer, Boolean
from sqlalchemy.dialects.postgresql import insert
from rich.console import Console
from rich.table import Table as RichTable
from rich.panel import Panel

from database_config import DatabaseManager, DatabaseConfig


class SettlementDataLoader:
    """Loads settlement date data into PostgreSQL database"""
    
    def __init__(self, db_manager: DatabaseManager, console: Optional[Console] = None):
        """
        Initialize the data loader
        
        Args:
            db_manager: Database manager instance
            console: Rich console for output (optional)
        """
        self.db_manager = db_manager
        self.console = console or Console()
    
    def create_settlement_table(
        self, 
        table_name: str, 
        schema: str = None,
        drop_if_exists: bool = False
    ) -> bool:
        """
        Create settlement dates table
        
        Args:
            table_name: Name of the table to create
            schema: Schema name (defaults to config schema)
            drop_if_exists: Whether to drop table if it exists
            
        Returns:
            True if successful, False otherwise
        """
        if schema is None:
            schema = self.db_manager.config.schema
        
        try:
            # Create schema if it doesn't exist
            if not self.db_manager.create_schema_if_not_exists(schema):
                self.console.print(f"[red]Failed to create schema: {schema}[/red]")
                return False
            
            with self.db_manager.engine.connect() as conn:
                # Drop table if requested and exists
                if drop_if_exists and self.db_manager.table_exists(table_name, schema):
                    conn.execute(text(f'DROP TABLE "{schema}"."{table_name}"'))
                    conn.commit()
                    self.console.print(f"[yellow]Dropped existing table: {schema}.{table_name}[/yellow]")
                
                # Create table
                create_table_sql = f'''
                CREATE TABLE IF NOT EXISTS "{schema}"."{table_name}" (
                    id SERIAL PRIMARY KEY,
                    trade_date DATE NOT NULL,
                    settlement_date DATE NOT NULL,
                    trade_date_str VARCHAR(10) NOT NULL,
                    settlement_date_str VARCHAR(10) NOT NULL,
                    trade_day_of_week VARCHAR(10) NOT NULL,
                    settlement_day_of_week VARCHAR(10) NOT NULL,
                    is_trade_business_day BOOLEAN NOT NULL,
                    days_to_settlement INTEGER NOT NULL,
                    market VARCHAR(10) NOT NULL,
                    settlement_rule VARCHAR(10) NOT NULL,
                    country VARCHAR(10) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    
                    -- Add constraints
                    CONSTRAINT chk_trade_date CHECK (trade_date IS NOT NULL),
                    CONSTRAINT chk_settlement_date CHECK (settlement_date IS NOT NULL),
                    CONSTRAINT chk_days_to_settlement CHECK (days_to_settlement >= 0),
                    CONSTRAINT chk_market CHECK (market IS NOT NULL AND LENGTH(market) > 0),
                    
                    -- Add unique constraint for upsert
                    CONSTRAINT uk_settlement_unique UNIQUE (trade_date, settlement_date, market, settlement_rule, country)
                )
                '''
                
                conn.execute(text(create_table_sql))
                conn.commit()
                
                # Create indexes separately
                indexes = [
                    f'CREATE INDEX IF NOT EXISTS idx_trade_date ON "{schema}"."{table_name}" (trade_date)',
                    f'CREATE INDEX IF NOT EXISTS idx_settlement_date ON "{schema}"."{table_name}" (settlement_date)',
                    f'CREATE INDEX IF NOT EXISTS idx_market ON "{schema}"."{table_name}" (market)',
                    f'CREATE INDEX IF NOT EXISTS idx_trade_date_market ON "{schema}"."{table_name}" (trade_date, market)',
                    f'CREATE INDEX IF NOT EXISTS idx_settlement_date_market ON "{schema}"."{table_name}" (settlement_date, market)'
                ]
                
                for index_sql in indexes:
                    conn.execute(text(index_sql))
                
                conn.commit()
                
                self.console.print(f"[green]Created table: {schema}.{table_name}[/green]")
                return True
                
        except Exception as e:
            self.console.print(f"[red]Error creating table: {e}[/red]")
            return False
    
    def load_settlement_data(
        self, 
        df: pd.DataFrame, 
        table_name: str,
        schema: str = None,
        settlement_rule: str = 'T+1',
        country: str = 'US',
        batch_size: int = 1000,
        upsert: bool = True
    ) -> Dict[str, Any]:
        """
        Load settlement data into database table
        
        Args:
            df: DataFrame with settlement data
            table_name: Name of the target table
            schema: Schema name (defaults to config schema)
            settlement_rule: Settlement rule used
            country: Country code used
            batch_size: Number of records to insert per batch
            upsert: Whether to use upsert (INSERT ... ON CONFLICT)
            
        Returns:
            Dictionary with load results
        """
        if schema is None:
            schema = self.db_manager.config.schema
        
        if df.empty:
            return {'error': 'No data to load', 'rows_processed': 0}
        
        try:
            # Prepare data for loading
            load_df = df.copy()
            load_df['settlement_rule'] = settlement_rule
            load_df['country'] = country
            load_df['created_at'] = datetime.now()
            load_df['updated_at'] = datetime.now()
            
            # Ensure required columns exist
            required_columns = [
                'trade_date', 'settlement_date', 'trade_date_str', 'settlement_date_str',
                'trade_day_of_week', 'settlement_day_of_week', 'is_trade_business_day',
                'days_to_settlement', 'market', 'settlement_rule', 'country'
            ]
            
            for col in required_columns:
                if col not in load_df.columns:
                    self.console.print(f"[red]Missing required column: {col}[/red]")
                    return {'error': f'Missing required column: {col}', 'rows_processed': 0}
            
            # Convert datetime columns to proper format
            load_df['trade_date'] = pd.to_datetime(load_df['trade_date']).dt.date
            load_df['settlement_date'] = pd.to_datetime(load_df['settlement_date']).dt.date
            
            total_rows = len(load_df)
            rows_processed = 0
            
            self.console.print(f"[blue]Loading {total_rows} rows into {schema}.{table_name}...[/blue]")
            
            with self.db_manager.engine.connect() as conn:
                # Process data in batches
                for start_idx in range(0, total_rows, batch_size):
                    end_idx = min(start_idx + batch_size, total_rows)
                    batch_df = load_df.iloc[start_idx:end_idx]
                    
                    # Convert DataFrame to list of dictionaries for batch insert
                    batch_records = batch_df.to_dict('records')
                    
                    if upsert:
                        # Use PostgreSQL UPSERT (INSERT ... ON CONFLICT)
                        for record in batch_records:
                            insert_sql = text(f'''
                            INSERT INTO "{schema}"."{table_name}" 
                            (trade_date, settlement_date, trade_date_str, settlement_date_str,
                             trade_day_of_week, settlement_day_of_week, is_trade_business_day,
                             days_to_settlement, market, settlement_rule, country, created_at, updated_at)
                            VALUES (:trade_date, :settlement_date, :trade_date_str, :settlement_date_str,
                                    :trade_day_of_week, :settlement_day_of_week, :is_trade_business_day,
                                    :days_to_settlement, :market, :settlement_rule, :country,
                                    :created_at, :updated_at)
                            ON CONFLICT (trade_date, settlement_date, market, settlement_rule, country) 
                            DO UPDATE SET
                                trade_day_of_week = EXCLUDED.trade_day_of_week,
                                settlement_day_of_week = EXCLUDED.settlement_day_of_week,
                                is_trade_business_day = EXCLUDED.is_trade_business_day,
                                days_to_settlement = EXCLUDED.days_to_settlement,
                                updated_at = EXCLUDED.updated_at
                            ''')
                            conn.execute(insert_sql, record)
                    else:
                        # Simple INSERT
                        for record in batch_records:
                            insert_sql = text(f'''
                            INSERT INTO "{schema}"."{table_name}" 
                            (trade_date, settlement_date, trade_date_str, settlement_date_str,
                             trade_day_of_week, settlement_day_of_week, is_trade_business_day,
                             days_to_settlement, market, settlement_rule, country, created_at, updated_at)
                            VALUES (:trade_date, :settlement_date, :trade_date_str, :settlement_date_str,
                                    :trade_day_of_week, :settlement_day_of_week, :is_trade_business_day,
                                    :days_to_settlement, :market, :settlement_rule, :country,
                                    :created_at, :updated_at)
                            ''')
                            conn.execute(insert_sql, record)
                    rows_processed += len(batch_records)
                    
                    # Show progress
                    progress = (rows_processed / total_rows) * 100
                    self.console.print(f"[blue]Progress: {rows_processed}/{total_rows} ({progress:.1f}%)[/blue]")
                
                conn.commit()
                
                result = {
                    'success': True,
                    'rows_processed': rows_processed,
                    'table_name': f'{schema}.{table_name}',
                    'settlement_rule': settlement_rule,
                    'country': country
                }
                
                self.console.print(f"[green]Successfully loaded {rows_processed} rows[/green]")
                return result
                
        except Exception as e:
            self.console.print(f"[red]Error loading data: {e}[/red]")
            return {'error': str(e), 'rows_processed': rows_processed}
    
    def get_table_summary(self, table_name: str, schema: str = None) -> Dict[str, Any]:
        """
        Get summary information about the table
        
        Args:
            table_name: Name of the table
            schema: Schema name (defaults to config schema)
            
        Returns:
            Dictionary with table summary
        """
        if schema is None:
            schema = self.db_manager.config.schema
        
        try:
            with self.db_manager.engine.connect() as conn:
                # Get basic table info
                info_result = conn.execute(text(f'''
                    SELECT 
                        COUNT(*) as total_rows,
                        MIN(trade_date) as earliest_trade_date,
                        MAX(trade_date) as latest_trade_date,
                        MIN(settlement_date) as earliest_settlement_date,
                        MAX(settlement_date) as latest_settlement_date,
                        COUNT(DISTINCT market) as unique_markets,
                        COUNT(DISTINCT settlement_rule) as unique_rules,
                        COUNT(DISTINCT country) as unique_countries
                    FROM "{schema}"."{table_name}"
                '''))
                
                info = dict(info_result.fetchone()._mapping)
                
                # Get market breakdown
                market_result = conn.execute(text(f'''
                    SELECT market, COUNT(*) as count
                    FROM "{schema}"."{table_name}"
                    GROUP BY market
                    ORDER BY count DESC
                '''))
                
                info['market_breakdown'] = [dict(row._mapping) for row in market_result]
                
                return info
                
        except Exception as e:
            return {'error': str(e)}
    
    def display_table_summary(self, table_name: str, schema: str = None):
        """
        Display table summary in a formatted way
        
        Args:
            table_name: Name of the table
            schema: Schema name (defaults to config schema)
        """
        if schema is None:
            schema = self.db_manager.config.schema
        
        summary = self.get_table_summary(table_name, schema)
        
        if 'error' in summary:
            self.console.print(f"[red]Error getting table summary: {summary['error']}[/red]")
            return
        
        # Create summary table
        summary_table = RichTable(title=f"Table Summary: {schema}.{table_name}", show_header=True)
        summary_table.add_column("Metric", style="cyan")
        summary_table.add_column("Value", style="green")
        
        summary_table.add_row("Total Rows", str(summary['total_rows']))
        summary_table.add_row("Earliest Trade Date", str(summary['earliest_trade_date']))
        summary_table.add_row("Latest Trade Date", str(summary['latest_trade_date']))
        summary_table.add_row("Earliest Settlement Date", str(summary['earliest_settlement_date']))
        summary_table.add_row("Latest Settlement Date", str(summary['latest_settlement_date']))
        summary_table.add_row("Unique Markets", str(summary['unique_markets']))
        summary_table.add_row("Unique Rules", str(summary['unique_rules']))
        summary_table.add_row("Unique Countries", str(summary['unique_countries']))
        
        self.console.print(summary_table)
        
        # Market breakdown
        if summary['market_breakdown']:
            market_table = RichTable(title="Market Breakdown", show_header=True)
            market_table.add_column("Market", style="cyan")
            market_table.add_column("Count", style="green", justify="center")
            
            for market_info in summary['market_breakdown']:
                market_table.add_row(market_info['market'], str(market_info['count']))
            
            self.console.print(market_table)
    
    def query_settlement_data(
        self, 
        table_name: str,
        start_date: str = None,
        end_date: str = None,
        market: str = None,
        settlement_rule: str = None,
        limit: int = 100,
        schema: str = None
    ) -> pd.DataFrame:
        """
        Query settlement data from the table
        
        Args:
            table_name: Name of the table
            start_date: Start date filter (YYYY-MM-DD)
            end_date: End date filter (YYYY-MM-DD)
            market: Market filter
            settlement_rule: Settlement rule filter
            limit: Maximum number of rows to return
            schema: Schema name (defaults to config schema)
            
        Returns:
            DataFrame with query results
        """
        if schema is None:
            schema = self.db_manager.config.schema
        
        try:
            # Build query
            query = f'SELECT * FROM "{schema}"."{table_name}" WHERE 1=1'
            params = {}
            
            if start_date:
                query += ' AND trade_date >= %(start_date)s'
                params['start_date'] = start_date
            
            if end_date:
                query += ' AND trade_date <= %(end_date)s'
                params['end_date'] = end_date
            
            if market:
                query += ' AND market = %(market)s'
                params['market'] = market
            
            if settlement_rule:
                query += ' AND settlement_rule = %(settlement_rule)s'
                params['settlement_rule'] = settlement_rule
            
            query += f' ORDER BY trade_date, market LIMIT {limit}'
            
            # Execute query
            with self.db_manager.engine.connect() as conn:
                result = conn.execute(text(query), params)
                df = pd.DataFrame(result.fetchall(), columns=result.keys())
                
                return df
                
        except Exception as e:
            self.console.print(f"[red]Error querying data: {e}[/red]")
            return pd.DataFrame()
