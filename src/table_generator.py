"""
Table Generator for Settlement Dates
Handles formatting and display of settlement date tables
"""

from typing import Dict, List, Optional, Union
import pandas as pd
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.columns import Columns
from tabulate import tabulate
import json
import csv
import io


class TableGenerator:
    """Generate formatted tables for settlement date data"""
    
    def __init__(self, console: Optional[Console] = None):
        """
        Initialize the table generator
        
        Args:
            console: Rich console instance (optional)
        """
        self.console = console or Console()
    
    def generate_rich_table(
        self, 
        df: pd.DataFrame, 
        title: str = "Settlement Dates",
        max_rows: int = 50,
        show_day_of_week: bool = True,
        show_market: bool = True
    ) -> None:
        """
        Generate and display a rich formatted table
        
        Args:
            df: DataFrame with settlement data
            title: Table title
            max_rows: Maximum number of rows to display
            show_day_of_week: Whether to show day of week columns
            show_market: Whether to show market column
        """
        if df.empty:
            self.console.print("[red]No settlement data provided[/red]")
            return
        
        # Create table
        table = Table(title=title, show_header=True, header_style="bold cyan")
        
        # Add columns
        table.add_column("Trade Date", style="green", justify="center")
        table.add_column("Settlement Date", style="yellow", justify="center")
        
        if show_day_of_week:
            table.add_column("Trade Day", style="dim", justify="center")
            table.add_column("Settlement Day", style="dim", justify="center")
        
        if show_market:
            table.add_column("Market", style="magenta", justify="center")
        
        table.add_column("Days to Settle", style="blue", justify="center")
        
        # Add rows
        data_to_show = df.head(max_rows)
        for _, row in data_to_show.iterrows():
            table_row = [
                row['trade_date_str'],
                row['settlement_date_str']
            ]
            
            if show_day_of_week:
                table_row.extend([
                    row['trade_day_of_week'],
                    row['settlement_day_of_week']
                ])
            
            if show_market:
                table_row.append(row['market'])
            
            table_row.append(str(row['days_to_settlement']))
            table.add_row(*table_row)
        
        # Display table
        self.console.print(table)
        
        # Show truncation notice
        if len(df) > max_rows:
            remaining = len(df) - max_rows
            self.console.print(f"[dim]... and {remaining} more rows[/dim]")
    
    def generate_simple_table(
        self, 
        df: pd.DataFrame, 
        show_day_of_week: bool = True,
        show_market: bool = True,
        tablefmt: str = "grid"
    ) -> str:
        """
        Generate a simple text table
        
        Args:
            df: DataFrame with settlement data
            show_day_of_week: Whether to show day of week columns
            show_market: Whether to show market column
            tablefmt: Table format for tabulate
            
        Returns:
            Formatted table string
        """
        if df.empty:
            return "No settlement data provided"
        
        # Select columns to display
        columns = ['trade_date_str', 'settlement_date_str']
        if show_day_of_week:
            columns.extend(['trade_day_of_week', 'settlement_day_of_week'])
        if show_market:
            columns.append('market')
        columns.append('days_to_settlement')
        
        # Rename columns for display
        display_df = df[columns].copy()
        column_names = {
            'trade_date_str': 'Trade Date',
            'settlement_date_str': 'Settlement Date',
            'trade_day_of_week': 'Trade Day',
            'settlement_day_of_week': 'Settlement Day',
            'market': 'Market',
            'days_to_settlement': 'Days to Settle'
        }
        display_df = display_df.rename(columns=column_names)
        
        return tabulate(display_df, headers='keys', tablefmt=tablefmt, showindex=False)
    
    def generate_summary_panel(self, analysis: Dict) -> None:
        """
        Generate a summary panel with key statistics
        
        Args:
            analysis: Analysis results from SettlementCalculator
        """
        if 'error' in analysis:
            self.console.print(f"[red]{analysis['error']}[/red]")
            return
        
        # Create summary text
        summary_text = f"""
[bold]Total Trades:[/bold] {analysis['total_trades']}
[bold]Date Range:[/bold] {analysis['date_range']['start'].strftime('%Y-%m-%d')} to {analysis['date_range']['end'].strftime('%Y-%m-%d')}
[bold]Business Day Trades:[/bold] {analysis['business_day_trades']}
[bold]Weekend Trades:[/bold] {analysis['weekend_trades']}
[bold]Avg Days to Settlement:[/bold] {analysis['average_days_to_settlement']:.1f}
        """.strip()
        
        # Create settlement day distribution table
        settlement_dist = Table(title="Settlement Day Distribution", show_header=True)
        settlement_dist.add_column("Day", style="cyan")
        settlement_dist.add_column("Count", style="green", justify="center")
        
        for day, count in analysis['settlement_day_distribution'].items():
            settlement_dist.add_row(day, str(count))
        
        # Display panels
        self.console.print(Panel(summary_text, title="[bold blue]Summary[/bold blue]"))
        self.console.print(settlement_dist)
    
    def generate_summary_table(self, analysis: Dict) -> str:
        """
        Generate a simple summary table
        
        Args:
            analysis: Analysis results from SettlementCalculator
            
        Returns:
            Formatted summary table string
        """
        if 'error' in analysis:
            return analysis['error']
        
        summary_data = [
            ["Total Trades", str(analysis['total_trades'])],
            ["Date Range", f"{analysis['date_range']['start'].strftime('%Y-%m-%d')} to {analysis['date_range']['end'].strftime('%Y-%m-%d')}"],
            ["Business Day Trades", str(analysis['business_day_trades'])],
            ["Weekend Trades", str(analysis['weekend_trades'])],
            ["Avg Days to Settlement", f"{analysis['average_days_to_settlement']:.1f}"]
        ]
        
        return tabulate(summary_data, headers=["Metric", "Value"], tablefmt="grid")
    
    def export_to_csv(
        self, 
        df: pd.DataFrame, 
        filename: str,
        show_day_of_week: bool = True,
        show_market: bool = True
    ) -> None:
        """
        Export settlement data to CSV file
        
        Args:
            df: DataFrame with settlement data
            filename: Output filename
            show_day_of_week: Whether to include day of week columns
            show_market: Whether to include market column
        """
        if df.empty:
            raise ValueError("No data to export")
        
        # Select columns to export
        columns = ['trade_date_str', 'settlement_date_str']
        if show_day_of_week:
            columns.extend(['trade_day_of_week', 'settlement_day_of_week'])
        if show_market:
            columns.append('market')
        columns.extend(['days_to_settlement', 'is_trade_business_day'])
        
        # Rename columns for export
        export_df = df[columns].copy()
        column_names = {
            'trade_date_str': 'Trade Date',
            'settlement_date_str': 'Settlement Date',
            'trade_day_of_week': 'Trade Day',
            'settlement_day_of_week': 'Settlement Day',
            'market': 'Market',
            'days_to_settlement': 'Days to Settlement',
            'is_trade_business_day': 'Is Business Day'
        }
        export_df = export_df.rename(columns=column_names)
        
        export_df.to_csv(filename, index=False)
        self.console.print(f"[green]Data exported to {filename}[/green]")
    
    def export_to_excel(
        self, 
        df: pd.DataFrame, 
        filename: str,
        show_day_of_week: bool = True,
        show_market: bool = True
    ) -> None:
        """
        Export settlement data to Excel file
        
        Args:
            df: DataFrame with settlement data
            filename: Output filename
            show_day_of_week: Whether to include day of week columns
            show_market: Whether to include market column
        """
        if df.empty:
            raise ValueError("No data to export")
        
        # Select columns to export
        columns = ['trade_date_str', 'settlement_date_str']
        if show_day_of_week:
            columns.extend(['trade_day_of_week', 'settlement_day_of_week'])
        if show_market:
            columns.append('market')
        columns.extend(['days_to_settlement', 'is_trade_business_day'])
        
        # Rename columns for export
        export_df = df[columns].copy()
        column_names = {
            'trade_date_str': 'Trade Date',
            'settlement_date_str': 'Settlement Date',
            'trade_day_of_week': 'Trade Day',
            'settlement_day_of_week': 'Settlement Day',
            'market': 'Market',
            'days_to_settlement': 'Days to Settlement',
            'is_trade_business_day': 'Is Business Day'
        }
        export_df = export_df.rename(columns=column_names)
        
        export_df.to_excel(filename, index=False, engine='openpyxl')
        self.console.print(f"[green]Data exported to {filename}[/green]")
    
    def export_to_json(
        self, 
        df: pd.DataFrame, 
        filename: str
    ) -> None:
        """
        Export settlement data to JSON file
        
        Args:
            df: DataFrame with settlement data
            filename: Output filename
        """
        if df.empty:
            raise ValueError("No data to export")
        
        # Convert datetime columns to strings for JSON serialization
        export_df = df.copy()
        export_df['trade_date'] = export_df['trade_date'].dt.strftime('%Y-%m-%d')
        export_df['settlement_date'] = export_df['settlement_date'].dt.strftime('%Y-%m-%d')
        
        export_df.to_json(filename, orient='records', indent=2, date_format='iso')
        self.console.print(f"[green]Data exported to {filename}[/green]")
    
    def display_help(self) -> None:
        """Display help information"""
        help_text = """
[bold blue]Settlement Date Generator Help[/bold blue]

[bold]Available Commands:[/bold]
  generate    Generate settlement dates for a date range
  summary     Show summary statistics
  export      Export data to file (CSV, Excel, JSON)
  rules       Show common settlement rules
  help        Show this help message

[bold]Common Settlement Rules:[/bold]
  US Equities: T+2
  US Bonds: T+1
  FX Spot: T+2
  Commodities: T+0
  Crypto: T+0

[bold]Examples:[/bold]
  python main.py generate --start 2024-01-01 --end 2024-01-31
  python main.py generate --start 2024-01-01 --end 2024-01-31 --rule T+1
  python main.py export --format csv --output settlement_dates.csv
        """.strip()
        
        self.console.print(Panel(help_text, title="[bold green]Help[/bold green]"))
