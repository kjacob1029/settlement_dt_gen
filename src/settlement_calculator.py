"""
Settlement Date Calculator
Handles calculation of settlement dates based on different settlement rules
"""

from datetime import datetime, timedelta
from typing import List, Dict, Optional, Union
import pandas as pd
import holidays
from dateutil.parser import parse
from dateutil.rrule import rrule, DAILY, MO, TU, WE, TH, FR


class SettlementCalculator:
    """Calculate settlement dates for financial instruments"""
    
    def __init__(self, country: str = 'US'):
        """
        Initialize the settlement calculator
        
        Args:
            country: Country code for holiday calendar (e.g., 'US', 'GB', 'DE')
        """
        self.country = country
        self.holidays = holidays.country_holidays(country)
        self.custom_holidays = set()
    
    def add_custom_holidays(self, holiday_dates: List[Union[str, datetime]]) -> None:
        """
        Add custom holidays to the calendar
        
        Args:
            holiday_dates: List of holiday dates as strings or datetime objects
        """
        for holiday in holiday_dates:
            if isinstance(holiday, str):
                holiday = parse(holiday).date()
            elif isinstance(holiday, datetime):
                holiday = holiday.date()
            
            self.custom_holidays.add(holiday)
    
    def is_business_day(self, date: Union[str, datetime]) -> bool:
        """
        Check if a date is a business day
        
        Args:
            date: Date to check (string or datetime)
            
        Returns:
            True if business day, False otherwise
        """
        if isinstance(date, str):
            date = parse(date).date()
        elif isinstance(date, datetime):
            date = date.date()
        
        # Check if it's a weekend (Monday=0, Sunday=6)
        if date.weekday() > 4:  # Saturday=5, Sunday=6
            return False
        
        # Check if it's a holiday
        if date in self.holidays or date in self.custom_holidays:
            return False
        
        return True
    
    def get_next_business_day(self, date: Union[str, datetime]) -> datetime:
        """
        Get the next business day
        
        Args:
            date: Starting date
            
        Returns:
            Next business day as datetime
        """
        if isinstance(date, str):
            current_date = parse(date)
        else:
            current_date = date
        
        while True:
            current_date += timedelta(days=1)
            if self.is_business_day(current_date):
                return current_date
    
    def calculate_settlement_date(
        self, 
        trade_date: Union[str, datetime], 
        settlement_rule: str = 'T+2'
    ) -> datetime:
        """
        Calculate settlement date based on settlement rule
        
        Args:
            trade_date: Trade date
            settlement_rule: Settlement rule (e.g., 'T+2', 'T+1', 'T+0')
            
        Returns:
            Settlement date as datetime
            
        Raises:
            ValueError: If invalid trade date or settlement rule
        """
        if isinstance(trade_date, str):
            trade_date = parse(trade_date)
        
        if not isinstance(trade_date, datetime):
            raise ValueError('Invalid trade date provided')
        
        # Parse settlement rule (e.g., "T+2" -> 2)
        if not settlement_rule.startswith('T+'):
            raise ValueError(f'Invalid settlement rule: {settlement_rule}. Expected format: T+N')
        
        try:
            days_to_add = int(settlement_rule[2:])
        except ValueError:
            raise ValueError(f'Invalid settlement rule: {settlement_rule}. Expected format: T+N')
        
        settlement_date = trade_date + timedelta(days=days_to_add)
        
        # Adjust to next business day if settlement date falls on weekend or holiday
        while not self.is_business_day(settlement_date):
            settlement_date += timedelta(days=1)
        
        return settlement_date
    
    def generate_settlement_table(
        self,
        start_date: Union[str, datetime],
        end_date: Union[str, datetime],
        settlement_rule: str = 'T+1',
        include_weekends: bool = False,
        market: str = 'US'
    ) -> pd.DataFrame:
        """
        Generate settlement dates for a range of trade dates
        
        Args:
            start_date: Start date for trades
            end_date: End date for trades
            settlement_rule: Settlement rule
            include_weekends: Whether to include weekend trade dates
            market: Market identifier (e.g., 'US', 'UK', 'DE')
            
        Returns:
            DataFrame with settlement date information
            
        Raises:
            ValueError: If invalid dates provided
        """
        if isinstance(start_date, str):
            start_date = parse(start_date)
        if isinstance(end_date, str):
            end_date = parse(end_date)
        
        if not isinstance(start_date, datetime) or not isinstance(end_date, datetime):
            raise ValueError('Invalid start or end date provided')
        
        if start_date > end_date:
            raise ValueError('Start date must be before or equal to end date')
        
        results = []
        current_date = start_date
        
        while current_date <= end_date:
            # Include trade dates based on include_weekends parameter
            if include_weekends or self.is_business_day(current_date):
                settlement_date = self.calculate_settlement_date(current_date, settlement_rule)
                
                results.append({
                    'trade_date': current_date,
                    'settlement_date': settlement_date,
                    'trade_date_str': current_date.strftime('%Y-%m-%d'),
                    'settlement_date_str': settlement_date.strftime('%Y-%m-%d'),
                    'trade_day_of_week': current_date.strftime('%A'),
                    'settlement_day_of_week': settlement_date.strftime('%A'),
                    'is_trade_business_day': self.is_business_day(current_date),
                    'days_to_settlement': (settlement_date - current_date).days,
                    'market': market
                })
            
            current_date += timedelta(days=1)
        
        return pd.DataFrame(results)
    
    def get_common_settlement_rules(self) -> Dict[str, str]:
        """
        Get common settlement rules for different instruments
        
        Returns:
            Dictionary mapping instrument types to settlement rules
        """
        return {
            'US_EQUITIES': 'T+2',
            'EU_EQUITIES': 'T+2',
            'UK_EQUITIES': 'T+2',
            'JAPAN_EQUITIES': 'T+2',
            'US_BONDS': 'T+1',
            'EU_BONDS': 'T+2',
            'UK_BONDS': 'T+2',
            'FX_SPOT': 'T+2',
            'FX_FORWARD': 'T+2',
            'COMMODITIES': 'T+0',
            'CRYPTO': 'T+0',
            'OPTIONS': 'T+1',
            'FUTURES': 'T+0'
        }
    
    def get_market_settlement_rules(self) -> Dict[str, str]:
        """
        Get default settlement rules by market
        
        Returns:
            Dictionary mapping market codes to default settlement rules
        """
        return {
            'US': 'T+1',
            'UK': 'T+2',
            'DE': 'T+2',
            'FR': 'T+2',
            'CA': 'T+2',
            'AU': 'T+2',
            'JP': 'T+2',
            'SG': 'T+2',
            'HK': 'T+2',
            'CH': 'T+2'
        }
    
    def analyze_settlement_patterns(self, df: pd.DataFrame) -> Dict:
        """
        Analyze settlement date patterns from a DataFrame
        
        Args:
            df: DataFrame with settlement data
            
        Returns:
            Dictionary with analysis results
        """
        if df.empty:
            return {'error': 'No data to analyze'}
        
        analysis = {
            'total_trades': len(df),
            'date_range': {
                'start': df['trade_date'].min(),
                'end': df['trade_date'].max()
            },
            'settlement_day_distribution': df['settlement_day_of_week'].value_counts().to_dict(),
            'trade_day_distribution': df['trade_day_of_week'].value_counts().to_dict(),
            'average_days_to_settlement': df['days_to_settlement'].mean(),
            'business_day_trades': df['is_trade_business_day'].sum(),
            'weekend_trades': (~df['is_trade_business_day']).sum()
        }
        
        return analysis
