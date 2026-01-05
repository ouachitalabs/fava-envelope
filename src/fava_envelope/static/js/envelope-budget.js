/**
 * Fava Envelope Budget - Chart and Table Utilities
 *
 * This module provides chart visualization, table sorting, and filtering
 * functionality for the envelope budgeting extension.
 *
 * Dependencies:
 * - Chart.js 4.x (loaded via CDN)
 */

// =============================================================================
// Chart.js CDN Integration
// =============================================================================

/**
 * Dynamically loads Chart.js from CDN if not already loaded
 * @returns {Promise<void>}
 */
async function loadChartJS() {
  if (typeof Chart !== 'undefined') {
    return Promise.resolve();
  }

  return new Promise((resolve, reject) => {
    const script = document.createElement('script');
    script.src = 'https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js';
    script.integrity = 'sha256-CC8fCi1diNKJVVoqEW2X1H7cI91yLjVR3nVDZvEqVaw=';
    script.crossOrigin = 'anonymous';
    script.onload = () => resolve();
    script.onerror = () => reject(new Error('Failed to load Chart.js'));
    document.head.appendChild(script);
  });
}

// =============================================================================
// Color Scheme - Fava Compatible
// =============================================================================

const CHART_COLORS = {
  primary: '#2563eb',      // Blue - primary data
  success: '#16a34a',      // Green - positive/income
  warning: '#ea580c',      // Orange - warning/alert
  danger: '#dc2626',       // Red - negative/overspent
  info: '#0891b2',         // Cyan - informational
  purple: '#9333ea',       // Purple - secondary
  gray: '#6b7280',         // Gray - neutral
  background: {
    primary: 'rgba(37, 99, 235, 0.1)',
    success: 'rgba(22, 163, 74, 0.1)',
    warning: 'rgba(234, 88, 12, 0.1)',
    danger: 'rgba(220, 38, 38, 0.1)',
    info: 'rgba(8, 145, 178, 0.1)',
    purple: 'rgba(147, 51, 234, 0.1)',
    gray: 'rgba(107, 114, 128, 0.1)',
  },
  border: {
    primary: 'rgba(37, 99, 235, 0.5)',
    success: 'rgba(22, 163, 74, 0.5)',
    warning: 'rgba(234, 88, 12, 0.5)',
    danger: 'rgba(220, 38, 38, 0.5)',
    info: 'rgba(8, 145, 178, 0.5)',
    purple: 'rgba(147, 51, 234, 0.5)',
    gray: 'rgba(107, 114, 128, 0.5)',
  }
};

/**
 * Get an array of colors for multiple datasets
 * @param {number} count - Number of colors needed
 * @returns {Array<string>}
 */
function getColorPalette(count) {
  const colors = [
    CHART_COLORS.primary,
    CHART_COLORS.success,
    CHART_COLORS.warning,
    CHART_COLORS.purple,
    CHART_COLORS.info,
    CHART_COLORS.danger,
    CHART_COLORS.gray,
  ];

  // Repeat colors if needed
  const palette = [];
  for (let i = 0; i < count; i++) {
    palette.push(colors[i % colors.length]);
  }

  return palette;
}

/**
 * Get background colors corresponding to border colors
 * @param {Array<string>} borderColors - Array of border colors
 * @returns {Array<string>}
 */
function getBackgroundColors(borderColors) {
  const colorMap = {
    [CHART_COLORS.primary]: CHART_COLORS.background.primary,
    [CHART_COLORS.success]: CHART_COLORS.background.success,
    [CHART_COLORS.warning]: CHART_COLORS.background.warning,
    [CHART_COLORS.danger]: CHART_COLORS.background.danger,
    [CHART_COLORS.info]: CHART_COLORS.background.info,
    [CHART_COLORS.purple]: CHART_COLORS.background.purple,
    [CHART_COLORS.gray]: CHART_COLORS.background.gray,
  };

  return borderColors.map(color => colorMap[color] || CHART_COLORS.background.gray);
}

// =============================================================================
// Chart Configuration Defaults
// =============================================================================

/**
 * Get default chart options for consistent styling
 * @param {Object} customOptions - Custom options to merge
 * @returns {Object}
 */
function getDefaultChartOptions(customOptions = {}) {
  const defaults = {
    responsive: true,
    maintainAspectRatio: true,
    aspectRatio: 2,
    plugins: {
      legend: {
        display: true,
        position: 'top',
        labels: {
          boxWidth: 12,
          padding: 10,
          font: {
            size: 12,
            family: "'Segoe UI', 'Roboto', 'Helvetica Neue', sans-serif"
          }
        }
      },
      tooltip: {
        backgroundColor: 'rgba(0, 0, 0, 0.8)',
        padding: 12,
        titleFont: {
          size: 13,
          weight: 'bold'
        },
        bodyFont: {
          size: 12
        },
        borderColor: 'rgba(255, 255, 255, 0.1)',
        borderWidth: 1,
        displayColors: true,
        boxPadding: 4
      }
    },
    interaction: {
      mode: 'index',
      intersect: false,
    }
  };

  return mergeDeep(defaults, customOptions);
}

/**
 * Deep merge two objects
 * @param {Object} target
 * @param {Object} source
 * @returns {Object}
 */
function mergeDeep(target, source) {
  const output = { ...target };

  if (isObject(target) && isObject(source)) {
    Object.keys(source).forEach(key => {
      if (isObject(source[key])) {
        if (!(key in target)) {
          Object.assign(output, { [key]: source[key] });
        } else {
          output[key] = mergeDeep(target[key], source[key]);
        }
      } else {
        Object.assign(output, { [key]: source[key] });
      }
    });
  }

  return output;
}

/**
 * Check if value is an object
 * @param {*} item
 * @returns {boolean}
 */
function isObject(item) {
  return item && typeof item === 'object' && !Array.isArray(item);
}

// =============================================================================
// Line Chart Utilities
// =============================================================================

/**
 * Create a line chart
 * @param {HTMLCanvasElement|string} canvas - Canvas element or selector
 * @param {Object} config - Chart configuration
 * @param {Array<string>} config.labels - X-axis labels
 * @param {Array<Object>} config.datasets - Dataset configurations
 * @param {string} config.datasets[].label - Dataset label
 * @param {Array<number>} config.datasets[].data - Data points
 * @param {string} [config.datasets[].color] - Line color (optional)
 * @param {Object} [config.options] - Additional chart options
 * @returns {Chart}
 */
function createLineChart(canvas, config) {
  if (typeof canvas === 'string') {
    canvas = document.querySelector(canvas);
  }

  if (!canvas) {
    console.error('Canvas element not found');
    return null;
  }

  const ctx = canvas.getContext('2d');

  // Process datasets
  const datasets = config.datasets.map((dataset, index) => {
    const color = dataset.color || getColorPalette(config.datasets.length)[index];

    return {
      label: dataset.label,
      data: dataset.data,
      borderColor: color,
      backgroundColor: getBackgroundColors([color])[0],
      borderWidth: 2,
      fill: dataset.fill !== undefined ? dataset.fill : true,
      tension: dataset.tension !== undefined ? dataset.tension : 0.3,
      pointRadius: dataset.pointRadius !== undefined ? dataset.pointRadius : 3,
      pointHoverRadius: dataset.pointHoverRadius !== undefined ? dataset.pointHoverRadius : 5,
      pointBackgroundColor: color,
      pointBorderColor: '#fff',
      pointBorderWidth: 1,
      ...dataset
    };
  });

  const chartOptions = getDefaultChartOptions({
    scales: {
      y: {
        beginAtZero: true,
        ticks: {
          callback: function(value) {
            // Format as currency if it looks like a monetary value
            if (Math.abs(value) >= 1000) {
              return '$' + value.toLocaleString();
            }
            return '$' + value;
          }
        },
        grid: {
          color: 'rgba(0, 0, 0, 0.05)'
        }
      },
      x: {
        grid: {
          display: false
        }
      }
    },
    ...config.options
  });

  return new Chart(ctx, {
    type: 'line',
    data: {
      labels: config.labels,
      datasets: datasets
    },
    options: chartOptions
  });
}

/**
 * Create a trend line chart for budget tracking over time
 * @param {HTMLCanvasElement|string} canvas - Canvas element or selector
 * @param {Array<string>} months - Month labels
 * @param {Object} data - Data object with budgeted, activity, and available arrays
 * @returns {Chart}
 */
function createBudgetTrendChart(canvas, months, data) {
  return createLineChart(canvas, {
    labels: months,
    datasets: [
      {
        label: 'Budgeted',
        data: data.budgeted || [],
        color: CHART_COLORS.info,
        fill: false
      },
      {
        label: 'Activity',
        data: data.activity || [],
        color: CHART_COLORS.primary,
        fill: false
      },
      {
        label: 'Available',
        data: data.available || [],
        color: CHART_COLORS.success,
        fill: true
      }
    ],
    options: {
      plugins: {
        title: {
          display: true,
          text: 'Budget Trend Over Time',
          font: {
            size: 16,
            weight: 'bold'
          }
        }
      }
    }
  });
}

// =============================================================================
// Bar Chart Utilities
// =============================================================================

/**
 * Create a bar chart
 * @param {HTMLCanvasElement|string} canvas - Canvas element or selector
 * @param {Object} config - Chart configuration
 * @param {Array<string>} config.labels - X-axis labels
 * @param {Array<Object>} config.datasets - Dataset configurations
 * @param {string} config.datasets[].label - Dataset label
 * @param {Array<number>} config.datasets[].data - Data points
 * @param {string} [config.datasets[].color] - Bar color (optional)
 * @param {Object} [config.options] - Additional chart options
 * @returns {Chart}
 */
function createBarChart(canvas, config) {
  if (typeof canvas === 'string') {
    canvas = document.querySelector(canvas);
  }

  if (!canvas) {
    console.error('Canvas element not found');
    return null;
  }

  const ctx = canvas.getContext('2d');

  // Process datasets
  const datasets = config.datasets.map((dataset, index) => {
    const colors = dataset.colors || [dataset.color] || getColorPalette(config.datasets.length);
    const color = Array.isArray(colors) ? colors[index % colors.length] : colors;

    return {
      label: dataset.label,
      data: dataset.data,
      backgroundColor: dataset.backgroundColor || (Array.isArray(color) ? color : getBackgroundColors([color])[0]),
      borderColor: dataset.borderColor || color,
      borderWidth: dataset.borderWidth !== undefined ? dataset.borderWidth : 1,
      ...dataset
    };
  });

  const chartOptions = getDefaultChartOptions({
    scales: {
      y: {
        beginAtZero: true,
        ticks: {
          callback: function(value) {
            if (Math.abs(value) >= 1000) {
              return '$' + value.toLocaleString();
            }
            return '$' + value;
          }
        },
        grid: {
          color: 'rgba(0, 0, 0, 0.05)'
        }
      },
      x: {
        grid: {
          display: false
        }
      }
    },
    ...config.options
  });

  return new Chart(ctx, {
    type: 'bar',
    data: {
      labels: config.labels,
      datasets: datasets
    },
    options: chartOptions
  });
}

/**
 * Create a category spending bar chart
 * @param {HTMLCanvasElement|string} canvas - Canvas element or selector
 * @param {Array<string>} categories - Category names
 * @param {Array<number>} budgeted - Budgeted amounts
 * @param {Array<number>} spent - Spent amounts
 * @returns {Chart}
 */
function createCategorySpendingChart(canvas, categories, budgeted, spent) {
  return createBarChart(canvas, {
    labels: categories,
    datasets: [
      {
        label: 'Budgeted',
        data: budgeted,
        color: CHART_COLORS.info
      },
      {
        label: 'Spent',
        data: spent,
        color: CHART_COLORS.primary
      }
    ],
    options: {
      plugins: {
        title: {
          display: true,
          text: 'Category Spending',
          font: {
            size: 16,
            weight: 'bold'
          }
        }
      }
    }
  });
}

/**
 * Create a horizontal bar chart for envelope comparison
 * @param {HTMLCanvasElement|string} canvas - Canvas element or selector
 * @param {Array<string>} envelopes - Envelope names
 * @param {Array<number>} amounts - Available amounts
 * @returns {Chart}
 */
function createEnvelopeComparisonChart(canvas, envelopes, amounts) {
  // Color bars based on positive/negative values
  const colors = amounts.map(amount =>
    amount >= 0 ? CHART_COLORS.success : CHART_COLORS.danger
  );
  const bgColors = amounts.map(amount =>
    amount >= 0 ? CHART_COLORS.background.success : CHART_COLORS.background.danger
  );

  return createBarChart(canvas, {
    labels: envelopes,
    datasets: [{
      label: 'Available',
      data: amounts,
      backgroundColor: bgColors,
      borderColor: colors,
      borderWidth: 1
    }],
    options: {
      indexAxis: 'y', // Horizontal bars
      plugins: {
        title: {
          display: true,
          text: 'Envelope Available Funds',
          font: {
            size: 16,
            weight: 'bold'
          }
        },
        legend: {
          display: false
        }
      },
      scales: {
        x: {
          beginAtZero: true,
          ticks: {
            callback: function(value) {
              return '$' + value.toLocaleString();
            }
          }
        }
      }
    }
  });
}

// =============================================================================
// Chart Export Functionality
// =============================================================================

/**
 * Export a chart as PNG image
 * @param {Chart} chart - Chart.js instance
 * @param {string} filename - Desired filename (without extension)
 */
function exportChartAsPNG(chart, filename = 'chart') {
  if (!chart || !chart.canvas) {
    console.error('Invalid chart instance');
    return;
  }

  // Get the canvas element
  const canvas = chart.canvas;

  // Create a temporary link element
  const link = document.createElement('a');
  link.download = `${filename}.png`;
  link.href = canvas.toDataURL('image/png');

  // Trigger download
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}

/**
 * Add export button to a chart container
 * @param {HTMLElement|string} container - Container element or selector
 * @param {Chart} chart - Chart.js instance
 * @param {string} filename - Filename for export
 */
function addChartExportButton(container, chart, filename = 'chart') {
  if (typeof container === 'string') {
    container = document.querySelector(container);
  }

  if (!container) {
    console.error('Container element not found');
    return;
  }

  // Create export button
  const button = document.createElement('button');
  button.className = 'chart-export-btn';
  button.textContent = 'Export as PNG';
  button.style.cssText = `
    margin: 10px 0;
    padding: 6px 12px;
    background-color: ${CHART_COLORS.primary};
    color: white;
    border: none;
    border-radius: 4px;
    cursor: pointer;
    font-size: 12px;
    transition: background-color 0.2s;
  `;

  button.addEventListener('mouseover', () => {
    button.style.backgroundColor = CHART_COLORS.info;
  });

  button.addEventListener('mouseout', () => {
    button.style.backgroundColor = CHART_COLORS.primary;
  });

  button.addEventListener('click', () => {
    exportChartAsPNG(chart, filename);
  });

  // Add button to container
  container.insertBefore(button, container.firstChild);
}

// =============================================================================
// Table Sorting Functionality
// =============================================================================

/**
 * Make a table sortable by clicking column headers
 * @param {HTMLTableElement|string} table - Table element or selector
 * @param {Object} options - Sorting options
 * @param {Array<number>} [options.sortableColumns] - Indices of sortable columns (null = all)
 * @param {Object} [options.columnTypes] - Column type mapping { columnIndex: 'number'|'currency'|'date'|'string' }
 */
function makeTableSortable(table, options = {}) {
  if (typeof table === 'string') {
    table = document.querySelector(table);
  }

  if (!table || table.tagName !== 'TABLE') {
    console.error('Invalid table element');
    return;
  }

  const { sortableColumns = null, columnTypes = {} } = options;
  const thead = table.querySelector('thead');
  const tbody = table.querySelector('tbody');

  if (!thead || !tbody) {
    console.error('Table must have thead and tbody elements');
    return;
  }

  const headers = thead.querySelectorAll('th');
  let currentSort = { column: -1, direction: 'asc' };

  headers.forEach((header, columnIndex) => {
    // Check if this column should be sortable
    if (sortableColumns !== null && !sortableColumns.includes(columnIndex)) {
      return;
    }

    // Make header clickable
    header.style.cursor = 'pointer';
    header.style.userSelect = 'none';
    header.style.position = 'relative';
    header.style.paddingRight = '20px';

    // Add sort indicator
    const indicator = document.createElement('span');
    indicator.className = 'sort-indicator';
    indicator.style.cssText = `
      position: absolute;
      right: 5px;
      opacity: 0.3;
      font-size: 10px;
    `;
    indicator.textContent = '▼';
    header.appendChild(indicator);

    // Add click handler
    header.addEventListener('click', () => {
      // Determine sort direction
      let direction = 'asc';
      if (currentSort.column === columnIndex && currentSort.direction === 'asc') {
        direction = 'desc';
      }

      // Update sort indicators
      headers.forEach((h, i) => {
        const ind = h.querySelector('.sort-indicator');
        if (ind) {
          if (i === columnIndex) {
            ind.style.opacity = '1';
            ind.textContent = direction === 'asc' ? '▲' : '▼';
          } else {
            ind.style.opacity = '0.3';
            ind.textContent = '▼';
          }
        }
      });

      // Sort table
      sortTable(tbody, columnIndex, direction, columnTypes[columnIndex] || 'string');
      currentSort = { column: columnIndex, direction };
    });
  });
}

/**
 * Sort table rows by column
 * @param {HTMLElement} tbody - Table body element
 * @param {number} columnIndex - Column index to sort by
 * @param {string} direction - Sort direction ('asc' or 'desc')
 * @param {string} type - Data type ('number', 'currency', 'date', 'string')
 */
function sortTable(tbody, columnIndex, direction, type = 'string') {
  const rows = Array.from(tbody.querySelectorAll('tr'));

  // Sort rows
  rows.sort((a, b) => {
    const cellA = a.cells[columnIndex];
    const cellB = b.cells[columnIndex];

    if (!cellA || !cellB) return 0;

    let valueA = cellA.textContent.trim();
    let valueB = cellB.textContent.trim();

    // Parse values based on type
    switch (type) {
      case 'number':
      case 'currency':
        valueA = parseFloat(valueA.replace(/[^0-9.-]/g, '')) || 0;
        valueB = parseFloat(valueB.replace(/[^0-9.-]/g, '')) || 0;
        break;
      case 'date':
        valueA = new Date(valueA).getTime() || 0;
        valueB = new Date(valueB).getTime() || 0;
        break;
      default:
        valueA = valueA.toLowerCase();
        valueB = valueB.toLowerCase();
    }

    // Compare values
    let comparison = 0;
    if (valueA > valueB) comparison = 1;
    if (valueA < valueB) comparison = -1;

    return direction === 'asc' ? comparison : -comparison;
  });

  // Reorder rows in DOM
  rows.forEach(row => tbody.appendChild(row));
}

// =============================================================================
// Table Filtering Functionality
// =============================================================================

/**
 * Add filtering capability to a table
 * @param {HTMLTableElement|string} table - Table element or selector
 * @param {Object} options - Filter options
 * @param {string} [options.placeholder] - Search input placeholder
 * @param {Array<number>} [options.searchableColumns] - Indices of searchable columns (null = all)
 * @param {boolean} [options.caseSensitive] - Whether search is case sensitive
 * @returns {HTMLElement} - Filter container element
 */
function addTableFilter(table, options = {}) {
  if (typeof table === 'string') {
    table = document.querySelector(table);
  }

  if (!table || table.tagName !== 'TABLE') {
    console.error('Invalid table element');
    return null;
  }

  const {
    placeholder = 'Filter table...',
    searchableColumns = null,
    caseSensitive = false
  } = options;

  // Create filter container
  const filterContainer = document.createElement('div');
  filterContainer.className = 'table-filter-container';
  filterContainer.style.cssText = `
    margin-bottom: 10px;
  `;

  // Create search input
  const searchInput = document.createElement('input');
  searchInput.type = 'text';
  searchInput.placeholder = placeholder;
  searchInput.className = 'table-filter-input';
  searchInput.style.cssText = `
    width: 100%;
    max-width: 400px;
    padding: 8px 12px;
    border: 1px solid #d1d5db;
    border-radius: 4px;
    font-size: 14px;
    box-sizing: border-box;
  `;

  // Create results counter
  const resultsCounter = document.createElement('span');
  resultsCounter.className = 'table-filter-results';
  resultsCounter.style.cssText = `
    margin-left: 10px;
    font-size: 12px;
    color: #6b7280;
  `;

  filterContainer.appendChild(searchInput);
  filterContainer.appendChild(resultsCounter);

  // Insert before table
  table.parentNode.insertBefore(filterContainer, table);

  const tbody = table.querySelector('tbody');
  if (!tbody) {
    console.error('Table must have tbody element');
    return filterContainer;
  }

  const rows = tbody.querySelectorAll('tr');
  const totalRows = rows.length;

  // Add input event listener
  searchInput.addEventListener('input', (e) => {
    const searchTerm = caseSensitive ? e.target.value : e.target.value.toLowerCase();
    let visibleCount = 0;

    rows.forEach(row => {
      const cells = row.querySelectorAll('td');
      let found = false;

      cells.forEach((cell, index) => {
        // Check if this column should be searched
        if (searchableColumns !== null && !searchableColumns.includes(index)) {
          return;
        }

        const text = caseSensitive ? cell.textContent : cell.textContent.toLowerCase();
        if (text.includes(searchTerm)) {
          found = true;
        }
      });

      if (found || searchTerm === '') {
        row.style.display = '';
        visibleCount++;
      } else {
        row.style.display = 'none';
      }
    });

    // Update results counter
    if (searchTerm) {
      resultsCounter.textContent = `Showing ${visibleCount} of ${totalRows} rows`;
    } else {
      resultsCounter.textContent = '';
    }
  });

  return filterContainer;
}

/**
 * Add advanced filtering with column-specific filters
 * @param {HTMLTableElement|string} table - Table element or selector
 * @param {Array<Object>} columnFilters - Column filter configurations
 * @param {number} columnFilters[].column - Column index
 * @param {string} columnFilters[].type - Filter type ('text', 'select', 'range')
 * @param {Array} [columnFilters[].options] - Options for select filter
 * @returns {HTMLElement} - Filter container element
 */
function addAdvancedTableFilter(table, columnFilters = []) {
  if (typeof table === 'string') {
    table = document.querySelector(table);
  }

  if (!table || table.tagName !== 'TABLE') {
    console.error('Invalid table element');
    return null;
  }

  const tbody = table.querySelector('tbody');
  if (!tbody) {
    console.error('Table must have tbody element');
    return null;
  }

  // Create filter container
  const filterContainer = document.createElement('div');
  filterContainer.className = 'table-advanced-filter-container';
  filterContainer.style.cssText = `
    margin-bottom: 15px;
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
  `;

  const activeFilters = {};

  // Create filters for each column
  columnFilters.forEach(config => {
    const filterWrapper = document.createElement('div');
    filterWrapper.style.cssText = 'display: flex; flex-direction: column;';

    const label = document.createElement('label');
    label.style.cssText = 'font-size: 12px; margin-bottom: 4px; color: #6b7280;';
    label.textContent = config.label || `Column ${config.column}`;

    let filterInput;

    switch (config.type) {
      case 'select':
        filterInput = document.createElement('select');
        filterInput.style.cssText = `
          padding: 6px 10px;
          border: 1px solid #d1d5db;
          border-radius: 4px;
          font-size: 13px;
        `;

        const defaultOption = document.createElement('option');
        defaultOption.value = '';
        defaultOption.textContent = 'All';
        filterInput.appendChild(defaultOption);

        (config.options || []).forEach(opt => {
          const option = document.createElement('option');
          option.value = opt;
          option.textContent = opt;
          filterInput.appendChild(option);
        });
        break;

      default: // text
        filterInput = document.createElement('input');
        filterInput.type = 'text';
        filterInput.placeholder = config.placeholder || 'Filter...';
        filterInput.style.cssText = `
          padding: 6px 10px;
          border: 1px solid #d1d5db;
          border-radius: 4px;
          font-size: 13px;
          width: 150px;
        `;
    }

    // Add change/input listener
    filterInput.addEventListener(config.type === 'select' ? 'change' : 'input', (e) => {
      activeFilters[config.column] = e.target.value.toLowerCase();
      applyAdvancedFilters();
    });

    filterWrapper.appendChild(label);
    filterWrapper.appendChild(filterInput);
    filterContainer.appendChild(filterWrapper);
  });

  // Insert before table
  table.parentNode.insertBefore(filterContainer, table);

  // Apply all active filters
  function applyAdvancedFilters() {
    const rows = tbody.querySelectorAll('tr');

    rows.forEach(row => {
      let visible = true;

      // Check each active filter
      for (const [columnIndex, filterValue] of Object.entries(activeFilters)) {
        if (!filterValue) continue;

        const cell = row.cells[columnIndex];
        if (!cell) {
          visible = false;
          break;
        }

        const cellText = cell.textContent.toLowerCase();
        if (!cellText.includes(filterValue)) {
          visible = false;
          break;
        }
      }

      row.style.display = visible ? '' : 'none';
    });
  }

  return filterContainer;
}

// =============================================================================
// Helper Functions
// =============================================================================

/**
 * Format currency value
 * @param {number} value - Numeric value
 * @param {string} currency - Currency symbol (default: $)
 * @param {number} decimals - Number of decimal places
 * @returns {string}
 */
function formatCurrency(value, currency = '$', decimals = 2) {
  const absValue = Math.abs(value);
  const formatted = absValue.toLocaleString('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals
  });

  const sign = value < 0 ? '-' : '';
  return `${sign}${currency}${formatted}`;
}

/**
 * Parse currency string to number
 * @param {string} value - Currency string
 * @returns {number}
 */
function parseCurrency(value) {
  return parseFloat(value.replace(/[^0-9.-]/g, '')) || 0;
}

/**
 * Debounce function to limit execution rate
 * @param {Function} func - Function to debounce
 * @param {number} wait - Wait time in milliseconds
 * @returns {Function}
 */
function debounce(func, wait = 300) {
  let timeout;
  return function executedFunction(...args) {
    const later = () => {
      clearTimeout(timeout);
      func(...args);
    };
    clearTimeout(timeout);
    timeout = setTimeout(later, wait);
  };
}

/**
 * Initialize all budget visualizations on page
 * Call this function after DOM is loaded
 */
async function initializeBudgetCharts() {
  try {
    // Load Chart.js
    await loadChartJS();

    // Find all canvas elements with data attributes for auto-initialization
    const chartCanvases = document.querySelectorAll('canvas[data-chart-type]');

    chartCanvases.forEach(canvas => {
      const chartType = canvas.dataset.chartType;
      const chartData = canvas.dataset.chartData;

      if (!chartData) return;

      try {
        const data = JSON.parse(chartData);

        switch (chartType) {
          case 'trend':
            createBudgetTrendChart(canvas, data.labels, data);
            break;
          case 'category':
            createCategorySpendingChart(canvas, data.categories, data.budgeted, data.spent);
            break;
          case 'envelope':
            createEnvelopeComparisonChart(canvas, data.envelopes, data.amounts);
            break;
          default:
            console.warn(`Unknown chart type: ${chartType}`);
        }
      } catch (e) {
        console.error('Error parsing chart data:', e);
      }
    });

    // Initialize sortable tables
    const sortableTables = document.querySelectorAll('table[data-sortable]');
    sortableTables.forEach(table => {
      const columnTypes = table.dataset.columnTypes ? JSON.parse(table.dataset.columnTypes) : {};
      makeTableSortable(table, { columnTypes });
    });

    // Initialize filterable tables
    const filterableTables = document.querySelectorAll('table[data-filterable]');
    filterableTables.forEach(table => {
      addTableFilter(table);
    });

  } catch (error) {
    console.error('Error initializing budget charts:', error);
  }
}

// =============================================================================
// Export API
// =============================================================================

// Make functions available globally for use in templates
window.EnvelopeBudget = {
  // Chart creation
  createLineChart,
  createBarChart,
  createBudgetTrendChart,
  createCategorySpendingChart,
  createEnvelopeComparisonChart,

  // Chart export
  exportChartAsPNG,
  addChartExportButton,

  // Table utilities
  makeTableSortable,
  addTableFilter,
  addAdvancedTableFilter,

  // Helpers
  formatCurrency,
  parseCurrency,
  debounce,
  getColorPalette,

  // Initialization
  initialize: initializeBudgetCharts,
  loadChartJS
};

// Auto-initialize on DOM ready
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initializeBudgetCharts);
} else {
  initializeBudgetCharts();
}
