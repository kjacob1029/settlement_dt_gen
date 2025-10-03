import { table } from 'table';
import chalk from 'chalk';
import { format } from 'date-fns';

/**
 * Table Generator for Settlement Dates
 * Handles formatting and display of settlement date tables
 */
export class TableGenerator {
  constructor() {
    this.tableConfig = {
      border: {
        topBody: '─',
        topJoin: '┬',
        topLeft: '┌',
        topRight: '┐',
        bottomBody: '─',
        bottomJoin: '┴',
        bottomLeft: '└',
        bottomRight: '┘',
        bodyLeft: '│',
        bodyRight: '│',
        bodyJoin: '│',
        joinBody: '─',
        joinLeft: '├',
        joinRight: '┤',
        joinJoin: '┼'
      },
      columnDefault: {
        paddingLeft: 1,
        paddingRight: 1,
        width: 15
      },
      header: {
        alignment: 'center',
        content: ''
      }
    };
  }

  /**
   * Generate a formatted table from settlement data
   * @param {Array} settlementData - Array of settlement date objects
   * @param {Object} options - Display options
   * @returns {string} Formatted table string
   */
  generateTable(settlementData, options = {}) {
    if (!settlementData || settlementData.length === 0) {
      return chalk.red('No settlement data provided');
    }

    const {
      showDayOfWeek = true,
      showColors = true,
      maxRows = 50,
      title = 'Settlement Dates'
    } = options;

    // Prepare table headers
    const headers = ['Trade Date', 'Settlement Date'];
    if (showDayOfWeek) {
      headers.push('Trade Day', 'Settlement Day');
    }

    // Prepare table data
    const tableData = [headers];
    const dataToShow = settlementData.slice(0, maxRows);

    dataToShow.forEach(row => {
      const tableRow = [
        row.tradeDateStr,
        row.settlementDateStr
      ];
      
      if (showDayOfWeek) {
        tableRow.push(row.dayOfWeek, row.settlementDayOfWeek);
      }
      
      tableData.push(tableRow);
    });

    // Add truncation notice if data was limited
    if (settlementData.length > maxRows) {
      tableData.push([
        '...',
        '...',
        ...(showDayOfWeek ? ['...', '...'] : [])
      ]);
      tableData.push([
        `(${settlementData.length - maxRows} more rows)`,
        '',
        ...(showDayOfWeek ? ['', ''] : [])
      ]);
    }

    // Generate table
    let tableString = table(tableData, this.tableConfig);

    // Add colors if enabled
    if (showColors) {
      tableString = this.addColors(tableString, headers.length);
    }

    // Add title
    const titleLine = chalk.bold.blue(`\n${title}\n`);
    const separator = '═'.repeat(title.length + 2);
    
    return `${titleLine}${chalk.blue(separator)}\n${tableString}`;
  }

  /**
   * Add colors to the table
   * @param {string} tableString - Table string
   * @param {number} columnCount - Number of columns
   * @returns {string} Colored table string
   */
  addColors(tableString, columnCount) {
    const lines = tableString.split('\n');
    const coloredLines = lines.map((line, index) => {
      // Header row
      if (index === 0) {
        return chalk.bold.cyan(line);
      }
      
      // Data rows
      if (index > 0 && index < lines.length - 1) {
        return line
          .split('│')
          .map((cell, cellIndex) => {
            if (cellIndex === 0 || cell.trim() === '') return cell;
            
            // Trade date column
            if (cellIndex === 1) {
              return chalk.green(cell);
            }
            
            // Settlement date column
            if (cellIndex === 2) {
              return chalk.yellow(cell);
            }
            
            // Day of week columns
            if (cellIndex > 2) {
              return chalk.gray(cell);
            }
            
            return cell;
          })
          .join('│');
      }
      
      return line;
    });

    return coloredLines.join('\n');
  }

  /**
   * Generate a summary table
   * @param {Array} settlementData - Array of settlement date objects
   * @returns {string} Summary table string
   */
  generateSummary(settlementData) {
    if (!settlementData || settlementData.length === 0) {
      return chalk.red('No data to summarize');
    }

    const totalTrades = settlementData.length;
    const uniqueSettlementDays = new Set(settlementData.map(row => row.settlementDayOfWeek));
    const settlementDayCounts = {};

    settlementData.forEach(row => {
      const day = row.settlementDayOfWeek;
      settlementDayCounts[day] = (settlementDayCounts[day] || 0) + 1;
    });

    const summaryData = [
      ['Metric', 'Value'],
      ['Total Trades', totalTrades.toString()],
      ['Unique Settlement Days', uniqueSettlementDays.size.toString()],
      ['Most Common Settlement Day', Object.entries(settlementDayCounts)
        .sort(([,a], [,b]) => b - a)[0][0]],
      ['Date Range', `${settlementData[0].tradeDateStr} to ${settlementData[settlementData.length - 1].tradeDateStr}`]
    ];

    const tableString = table(summaryData, this.tableConfig);
    const title = chalk.bold.blue('\nSummary\n');
    const separator = '═'.repeat(8);
    
    return `${title}${chalk.blue(separator)}\n${chalk.cyan(tableString)}`;
  }

  /**
   * Export table data to CSV format
   * @param {Array} settlementData - Array of settlement date objects
   * @param {Object} options - Export options
   * @returns {string} CSV string
   */
  exportToCSV(settlementData, options = {}) {
    const { showDayOfWeek = true } = options;
    
    const headers = ['Trade Date', 'Settlement Date'];
    if (showDayOfWeek) {
      headers.push('Trade Day', 'Settlement Day');
    }

    const csvRows = [headers.join(',')];
    
    settlementData.forEach(row => {
      const csvRow = [
        row.tradeDateStr,
        row.settlementDateStr
      ];
      
      if (showDayOfWeek) {
        csvRow.push(row.dayOfWeek, row.settlementDayOfWeek);
      }
      
      csvRows.push(csvRow.join(','));
    });

    return csvRows.join('\n');
  }

  /**
   * Export table data to JSON format
   * @param {Array} settlementData - Array of settlement date objects
   * @returns {string} JSON string
   */
  exportToJSON(settlementData) {
    return JSON.stringify(settlementData, null, 2);
  }
}
