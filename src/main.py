#!/usr/bin/env python3
"""
Settlement Date Generator - Main CLI Application
A utility to generate tables with settlement dates for financial instruments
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


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """Settlement Date Generator - Generate tables with settlement dates"""
    pass


@cli.command()
@click.option('--start', '-s', 'start_date', required=True, 
              help='Start date for settlement calculation (YYYY-MM-DD)')
@click.option('--end', '-e', 'end_date', required=True,
              help='End date for settlement calculation (YYYY-MM-DD)')
@click.option('--rule', '-r', 'settlement_rule', default='T+1',
              help='Settlement rule (e.g., T+2, T+1, T+0)')
@click.option('--market', '-m', default='US',
              help='Market identifier (US, UK, DE, etc.)')
@click.option('--country', '-c', default='US',
              help='Country code for holiday calendar (US, GB, DE, etc.)')
@click.option('--weekends', is_flag=True, default=False,
              help='Include weekend trade dates')
@click.option('--max-rows', default=50,
              help='Maximum number of rows to display')
@click.option('--no-day-of-week', is_flag=True, default=False,
              help='Hide day of week columns')
@click.option('--no-market', is_flag=True, default=False,
              help='Hide market column')
@click.option('--output', '-o', 
              help='Output file path (CSV, Excel, or JSON)')
def generate(start_date, end_date, settlement_rule, market, country, weekends, max_rows, no_day_of_week, no_market, output):
    """Generate settlement dates for a date range"""
    
    console = Console()
    
    try:
        # Initialize calculator and generator
        calculator = SettlementCalculator(country=country)
        generator = TableGenerator(console)
        
        # Parse dates
        start_dt = datetime.strptime(start_date, '%Y-%m-%d')
        end_dt = datetime.strptime(end_date, '%Y-%m-%d')
        
        console.print(f"[blue]Generating settlement dates from {start_date} to {end_date}[/blue]")
        console.print(f"[blue]Settlement Rule: {settlement_rule}[/blue]")
        console.print(f"[blue]Market: {market}[/blue]")
        console.print(f"[blue]Country: {country}[/blue]")
        
        # Generate settlement table
        df = calculator.generate_settlement_table(
            start_dt, end_dt, settlement_rule, weekends, market
        )
        
        if df.empty:
            console.print("[red]No settlement dates generated for the specified range[/red]")
            return
        
        # Display table
        generator.generate_rich_table(
            df, 
            title=f"Settlement Dates ({settlement_rule})",
            max_rows=max_rows,
            show_day_of_week=not no_day_of_week,
            show_market=not no_market
        )
        
        # Show summary
        analysis = calculator.analyze_settlement_patterns(df)
        generator.generate_summary_panel(analysis)
        
        # Export if requested
        if output:
            export_data(df, output, generator, console, not no_day_of_week, not no_market)
            
    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]Unexpected error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.option('--rule', '-r', 'settlement_rule', default='T+1',
              help='Settlement rule to use')
@click.option('--market', '-m', default='US',
              help='Market identifier (US, UK, DE, etc.)')
@click.option('--country', '-c', default='US',
              help='Country code for holiday calendar')
@click.option('--days', '-d', default=30,
              help='Number of days to generate from today')
def quick(settlement_rule, market, country, days):
    """Quick generation for the next N days from today"""
    
    console = Console()
    
    try:
        calculator = SettlementCalculator(country=country)
        generator = TableGenerator(console)
        
        start_date = datetime.now()
        end_date = start_date + timedelta(days=days)
        
        console.print(f"[blue]Generating settlement dates for next {days} days[/blue]")
        console.print(f"[blue]Settlement Rule: {settlement_rule}[/blue]")
        console.print(f"[blue]Market: {market}[/blue]")
        
        df = calculator.generate_settlement_table(
            start_date, end_date, settlement_rule, False, market
        )
        
        generator.generate_rich_table(
            df, 
            title=f"Next {days} Days Settlement Dates ({settlement_rule})"
        )
        
        analysis = calculator.analyze_settlement_patterns(df)
        generator.generate_summary_panel(analysis)
        
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.command()
def rules():
    """Show common settlement rules for different instruments and markets"""
    
    console = Console()
    calculator = SettlementCalculator()
    
    # Show instrument rules
    rules_data = calculator.get_common_settlement_rules()
    market_rules = calculator.get_market_settlement_rules()
    
    from rich.table import Table
    from rich.columns import Columns
    
    # Instrument rules table
    instrument_table = Table(title="Instrument Settlement Rules", show_header=True)
    instrument_table.add_column("Instrument", style="cyan")
    instrument_table.add_column("Settlement Rule", style="green", justify="center")
    
    for instrument, rule in rules_data.items():
        instrument_table.add_row(instrument.replace('_', ' '), rule)
    
    # Market rules table
    market_table = Table(title="Market Default Settlement Rules", show_header=True)
    market_table.add_column("Market", style="cyan")
    market_table.add_column("Default Rule", style="green", justify="center")
    
    for market, rule in market_rules.items():
        market_table.add_row(market, rule)
    
    console.print(instrument_table)
    console.print()
    console.print(market_table)


@cli.command()
@click.option('--format', 'export_format', type=click.Choice(['csv', 'excel', 'json']),
              required=True, help='Export format')
@click.option('--output', '-o', required=True,
              help='Output file path')
@click.option('--start', '-s', 'start_date', required=True,
              help='Start date (YYYY-MM-DD)')
@click.option('--end', '-e', 'end_date', required=True,
              help='End date (YYYY-MM-DD)')
@click.option('--rule', '-r', 'settlement_rule', default='T+1',
              help='Settlement rule')
@click.option('--market', '-m', default='US',
              help='Market identifier (US, UK, DE, etc.)')
@click.option('--country', '-c', default='US',
              help='Country code for holiday calendar')
def export(export_format, output, start_date, end_date, settlement_rule, market, country):
    """Export settlement dates to file"""
    
    console = Console()
    
    try:
        calculator = SettlementCalculator(country=country)
        generator = TableGenerator(console)
        
        start_dt = datetime.strptime(start_date, '%Y-%m-%d')
        end_dt = datetime.strptime(end_date, '%Y-%m-%d')
        
        df = calculator.generate_settlement_table(start_dt, end_dt, settlement_rule, False, market)
        
        if export_format == 'csv':
            generator.export_to_csv(df, output)
        elif export_format == 'excel':
            generator.export_to_excel(df, output)
        elif export_format == 'json':
            generator.export_to_json(df, output)
            
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


def export_data(df, output_path, generator, console, show_day_of_week=True, show_market=True):
    """Helper function to export data based on file extension"""
    
    file_ext = output_path.lower().split('.')[-1]
    
    try:
        if file_ext == 'csv':
            generator.export_to_csv(df, output_path, show_day_of_week, show_market)
        elif file_ext in ['xlsx', 'xls']:
            generator.export_to_excel(df, output_path, show_day_of_week, show_market)
        elif file_ext == 'json':
            generator.export_to_json(df, output_path)
        else:
            console.print(f"[yellow]Unknown file extension: {file_ext}. Defaulting to CSV.[/yellow]")
            generator.export_to_csv(df, output_path, show_day_of_week, show_market)
    except Exception as e:
        console.print(f"[red]Export error: {e}[/red]")


@cli.command()
def interactive():
    """Interactive mode for generating settlement dates"""
    
    console = Console()
    generator = TableGenerator(console)
    
    console.print(Panel.fit("[bold blue]Settlement Date Generator - Interactive Mode[/bold blue]"))
    
    try:
        # Get parameters from user
        start_date = Prompt.ask("Start date", default=datetime.now().strftime('%Y-%m-%d'))
        end_date = Prompt.ask("End date", default=(datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d'))
        settlement_rule = Prompt.ask("Settlement rule", default="T+1")
        market = Prompt.ask("Market", default="US")
        country = Prompt.ask("Country code", default="US")
        
        include_weekends = Confirm.ask("Include weekend trade dates?", default=False)
        
        # Generate data
        calculator = SettlementCalculator(country=country)
        start_dt = datetime.strptime(start_date, '%Y-%m-%d')
        end_dt = datetime.strptime(end_date, '%Y-%m-%d')
        
        df = calculator.generate_settlement_table(
            start_dt, end_dt, settlement_rule, include_weekends, market
        )
        
        # Display results
        generator.generate_rich_table(df, title="Settlement Dates")
        analysis = calculator.analyze_settlement_patterns(df)
        generator.generate_summary_panel(analysis)
        
        # Ask for export
        if Confirm.ask("Export data to file?"):
            output_file = Prompt.ask("Output file path")
            export_data(df, output_file, generator, console)
            
    except KeyboardInterrupt:
        console.print("\n[yellow]Operation cancelled by user[/yellow]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


if __name__ == '__main__':
    cli()
