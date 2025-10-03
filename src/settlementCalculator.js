import { addDays, isWeekend, isHoliday, format, parseISO, isValid } from 'date-fns';

/**
 * Settlement Date Calculator
 * Handles calculation of settlement dates based on different settlement rules
 */
export class SettlementCalculator {
  constructor() {
    this.holidays = new Set(); // Custom holidays can be added
  }

  /**
   * Add custom holidays
   * @param {string|Date[]} holidays - Array of holiday dates
   */
  addHolidays(holidays) {
    holidays.forEach(holiday => {
      const date = typeof holiday === 'string' ? parseISO(holiday) : holiday;
      if (isValid(date)) {
        this.holidays.add(format(date, 'yyyy-MM-dd'));
      }
    });
  }

  /**
   * Check if a date is a business day
   * @param {Date} date - Date to check
   * @returns {boolean}
   */
  isBusinessDay(date) {
    if (!isValid(date)) return false;
    
    // Check if it's a weekend
    if (isWeekend(date)) return false;
    
    // Check if it's a custom holiday
    const dateStr = format(date, 'yyyy-MM-dd');
    if (this.holidays.has(dateStr)) return false;
    
    return true;
  }

  /**
   * Get the next business day
   * @param {Date} date - Starting date
   * @returns {Date}
   */
  getNextBusinessDay(date) {
    let nextDay = addDays(date, 1);
    while (!this.isBusinessDay(nextDay)) {
      nextDay = addDays(nextDay, 1);
    }
    return nextDay;
  }

  /**
   * Calculate settlement date based on settlement rule
   * @param {Date} tradeDate - Trade date
   * @param {string} settlementRule - Settlement rule (T+0, T+1, T+2, T+3, etc.)
   * @returns {Date}
   */
  calculateSettlementDate(tradeDate, settlementRule = 'T+2') {
    if (!isValid(tradeDate)) {
      throw new Error('Invalid trade date provided');
    }

    // Parse settlement rule (e.g., "T+2" -> 2)
    const match = settlementRule.match(/T\+(\d+)/);
    if (!match) {
      throw new Error(`Invalid settlement rule: ${settlementRule}. Expected format: T+N`);
    }

    const daysToAdd = parseInt(match[1], 10);
    let settlementDate = addDays(tradeDate, daysToAdd);

    // Adjust to next business day if settlement date falls on weekend or holiday
    while (!this.isBusinessDay(settlementDate)) {
      settlementDate = addDays(settlementDate, 1);
    }

    return settlementDate;
  }

  /**
   * Generate settlement dates for a range of trade dates
   * @param {Date} startDate - Start date for trades
   * @param {Date} endDate - End date for trades
   * @param {string} settlementRule - Settlement rule
   * @returns {Array} Array of objects with trade date and settlement date
   */
  generateSettlementTable(startDate, endDate, settlementRule = 'T+2') {
    if (!isValid(startDate) || !isValid(endDate)) {
      throw new Error('Invalid start or end date provided');
    }

    if (startDate > endDate) {
      throw new Error('Start date must be before or equal to end date');
    }

    const results = [];
    let currentDate = new Date(startDate);

    while (currentDate <= endDate) {
      // Only include business days as trade dates
      if (this.isBusinessDay(currentDate)) {
        const settlementDate = this.calculateSettlementDate(currentDate, settlementRule);
        results.push({
          tradeDate: new Date(currentDate),
          settlementDate: settlementDate,
          tradeDateStr: format(currentDate, 'yyyy-MM-dd'),
          settlementDateStr: format(settlementDate, 'yyyy-MM-dd'),
          dayOfWeek: format(currentDate, 'EEEE'),
          settlementDayOfWeek: format(settlementDate, 'EEEE')
        });
      }
      currentDate = addDays(currentDate, 1);
    }

    return results;
  }

  /**
   * Get common settlement rules for different instruments
   * @returns {Object} Object with instrument types and their settlement rules
   */
  getCommonSettlementRules() {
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
      'CRYPTO': 'T+0'
    };
  }
}
