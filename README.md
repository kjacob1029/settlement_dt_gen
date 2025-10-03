# Settlement Date Generator

A Python utility to generate tables with settlement dates for financial instruments. This tool calculates settlement dates based on various settlement rules (T+0, T+1, T+2, etc.) while accounting for weekends and holidays.

## Features

- **Flexible Settlement Rules**: Support for T+0, T+1, T+2, T+3, etc.
- **Holiday Calendar Integration**: Uses country-specific holiday calendars
- **Multiple Output Formats**: Console display, CSV, Excel, and JSON export
- **Interactive Mode**: User-friendly interactive interface
- **Rich Console Output**: Beautiful formatted tables with colors
- **Business Day Logic**: Automatically adjusts for weekends and holidays
- **Custom Holidays**: Add custom holiday dates
- **Analysis**: Summary statistics and pattern analysis

## Installation

1. Clone or download this repository
2. Install the required dependencies:

```bash
pip install -r requirements.txt
```

## Quick Start

### Generate Settlement Dates for a Date Range

```bash
python src/main.py generate --start 2024-01-01 --end 2024-01-31 --rule T+2
```

### Quick Generation (Next 30 Days)

```bash
python src/main.py quick --rule T+2 --days 30
```

### Interactive Mode

```bash
python src/main.py interactive
```

### Export to CSV

```bash
python src/main.py export --format csv --output settlement_dates.csv --start 2024-01-01 --end 2024-01-31
```

## Usage Examples

### Basic Usage

Generate settlement dates for US equities (T+2 settlement):

```bash
python src/main.py generate --start 2024-01-01 --end 2024-01-31
```

### Different Settlement Rules

```bash
# US Bonds (T+1)
python src/main.py generate --start 2024-01-01 --end 2024-01-31 --rule T+1

# Crypto/Commodities (T+0)
python src/main.py generate --start 2024-01-01 --end 2024-01-31 --rule T+0
```

### Different Countries

```bash
# UK market
python src/main.py generate --start 2024-01-01 --end 2024-01-31 --country GB

# German market
python src/main.py generate --start 2024-01-01 --end 2024-01-31 --country DE
```

### Include Weekend Trades

```bash
python src/main.py generate --start 2024-01-01 --end 2024-01-31 --weekends
```

### Export Options

```bash
# Export to Excel
python src/main.py export --format excel --output settlement.xlsx --start 2024-01-01 --end 2024-01-31

# Export to JSON
python src/main.py export --format json --output settlement.json --start 2024-01-01 --end 2024-01-31
```

## Common Settlement Rules

View common settlement rules for different instruments:

```bash
python src/main.py rules
```

This will show:
- US Equities: T+2
- US Bonds: T+1
- FX Spot: T+2
- Commodities: T+0
- Crypto: T+0
- Options: T+1
- Futures: T+0

## Command Line Options

### Generate Command

- `--start, -s`: Start date (YYYY-MM-DD format)
- `--end, -e`: End date (YYYY-MM-DD format)
- `--rule, -r`: Settlement rule (default: T+2)
- `--country, -c`: Country code for holidays (default: US)
- `--weekends`: Include weekend trade dates
- `--max-rows`: Maximum rows to display (default: 50)
- `--no-day-of-week`: Hide day of week columns
- `--output, -o`: Output file path

### Export Command

- `--format`: Export format (csv, excel, json)
- `--output, -o`: Output file path
- `--start, -s`: Start date
- `--end, -e`: End date
- `--rule, -r`: Settlement rule
- `--country, -c`: Country code

## Programmatic Usage

You can also use the settlement calculator programmatically:

```python
from datetime import datetime
from src.settlement_calculator import SettlementCalculator
from src.table_generator import TableGenerator

# Initialize calculator
calculator = SettlementCalculator(country='US')

# Generate settlement dates
start_date = datetime(2024, 1, 1)
end_date = datetime(2024, 1, 31)
df = calculator.generate_settlement_table(start_date, end_date, 'T+2')

# Display results
generator = TableGenerator()
generator.generate_rich_table(df, title="My Settlement Dates")

# Export to CSV
generator.export_to_csv(df, 'my_settlement_dates.csv')
```

## Supported Countries

The tool supports holiday calendars for various countries including:
- US (United States)
- GB (United Kingdom)
- DE (Germany)
- FR (France)
- CA (Canada)
- AU (Australia)
- JP (Japan)
- And many more...

## Output Format

The generated table includes:
- Trade Date
- Settlement Date
- Trade Day of Week
- Settlement Day of Week
- Days to Settlement
- Business Day Indicator

## Requirements

- Python 3.8+
- pandas >= 2.0.0
- numpy >= 1.24.0
- python-dateutil >= 2.8.0
- holidays >= 0.34
- click >= 8.1.0
- rich >= 13.0.0
- tabulate >= 0.9.0
- openpyxl >= 3.1.0

## Database Integration

The project includes comprehensive PostgreSQL database integration for storing and querying settlement date data.

### Database Setup

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Database**:
   ```bash
   # Create environment template
   python src/db_cli.py setup-env
   
   # Copy and edit configuration
   cp .env.template .env
   # Edit .env with your database settings
   ```

3. **Test Database Connection**:
   ```bash
   python src/db_cli.py test-connection
   ```

### Database Operations

#### Create Table
```bash
# Create settlement dates table
python src/db_cli.py create-table --table settlement_dates

# Create table in specific schema
python src/db_cli.py create-table --table settlement_dates --schema financial_data

# Drop and recreate existing table
python src/db_cli.py create-table --table settlement_dates --drop-if-exists
```

#### Load Data
```bash
# Load settlement data for a date range
python src/db_cli.py load-data \
  --table settlement_dates \
  --start 2024-01-01 \
  --end 2024-01-31 \
  --rule T+1 \
  --market US

# Load data with custom batch size
python src/db_cli.py load-data \
  --table settlement_dates \
  --start 2024-01-01 \
  --end 2024-12-31 \
  --batch-size 5000 \
  --upsert
```

#### Query Data
```bash
# Query all data from table
python src/db_cli.py query --table settlement_dates

# Query with filters
python src/db_cli.py query \
  --table settlement_dates \
  --start 2024-01-01 \
  --end 2024-01-31 \
  --market US \
  --rule T+1 \
  --limit 50
```

#### Table Summary
```bash
# Get table summary and statistics
python src/db_cli.py summary --table settlement_dates
```

### Database Schema

The settlement dates table includes the following columns:

- `id`: Primary key (auto-increment)
- `trade_date`: Trade date (DATE)
- `settlement_date`: Settlement date (DATE)
- `trade_date_str`: Trade date as string (VARCHAR)
- `settlement_date_str`: Settlement date as string (VARCHAR)
- `trade_day_of_week`: Day of week for trade date (VARCHAR)
- `settlement_day_of_week`: Day of week for settlement date (VARCHAR)
- `is_trade_business_day`: Whether trade date is a business day (BOOLEAN)
- `days_to_settlement`: Number of days to settlement (INTEGER)
- `market`: Market identifier (VARCHAR)
- `settlement_rule`: Settlement rule used (VARCHAR)
- `country`: Country code (VARCHAR)
- `created_at`: Record creation timestamp (TIMESTAMP)
- `updated_at`: Record update timestamp (TIMESTAMP)

### Configuration Options

Database configuration can be provided via:

1. **Environment Variables** (recommended):
   ```bash
   export DB_HOST=localhost
   export DB_PORT=5432
   export DB_DATABASE=settlement_db
   export DB_USERNAME=postgres
   export DB_PASSWORD=your_password
   export DB_SCHEMA=public
   ```

2. **Command Line Arguments**:
   ```bash
   python src/db_cli.py load-data \
     --host localhost \
     --port 5432 \
     --database settlement_db \
     --username postgres \
     --password your_password \
     --table settlement_dates
   ```

3. **Configuration File**:
   ```bash
   python src/db_cli.py load-data --config-file config.json
   ```

### Programmatic Usage

You can also use the database functionality programmatically:

```python
from src.database_config import DatabaseConfig, DatabaseManager
from src.database_loader import SettlementDataLoader
from src.settlement_calculator import SettlementCalculator
from datetime import datetime

# Setup database configuration
config = DatabaseConfig(
    host='localhost',
    port=5432,
    database='settlement_db',
    username='postgres',
    password='your_password'
)

# Create database manager
db_manager = DatabaseManager(config)

# Create data loader
loader = SettlementDataLoader(db_manager)

# Generate settlement data
calculator = SettlementCalculator(country='US')
df = calculator.generate_settlement_table(
    datetime(2024, 1, 1),
    datetime(2024, 1, 31),
    'T+1',
    market='US'
)

# Load data into database
result = loader.load_settlement_data(
    df, 'settlement_dates', settlement_rule='T+1', country='US'
)

print(f"Loaded {result['rows_processed']} rows")
```

## License

MIT License - feel free to use and modify as needed.
