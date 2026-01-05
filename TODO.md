# Fava-Envelope Extension - Edge Cases & Issues TODO

## Summary

This document consolidates findings from comprehensive edge case evaluation of the fava-envelope extension enhancements. Three independent Opus 4.5 agents analyzed all code for potential issues across dashboard features, charts, backend APIs, debt calculator, export functionality, performance, browser compatibility, and accessibility.

**Status Overview:**
- **CRITICAL Issues:** 3
- **HIGH Priority:** 11
- **MEDIUM Priority:** 25
- **LOW Priority:** 14

---

## CRITICAL PRIORITY (Fix Immediately)

### 1. Zero Interest Rate Validation Bug
**File:** `/home/user/fava-envelope/src/fava_envelope/templates/Debt.html` (Line 366)

**Issue:** The debt calculator rejects 0% interest rates (common for promotional credit offers) because `!rate` evaluates to `true` when `rate === 0`.

**Current Code:**
```javascript
rateInputs.forEach(input => {
  const rate = parseFloat(input.value);
  if (!rate || rate < 0) {  // BUG: !0 is true
    validRates = false;
    return;
  }
```

**Fix:**
```javascript
rateInputs.forEach(input => {
  const rate = parseFloat(input.value);
  if (rate === null || rate === undefined || isNaN(rate) || rate < 0) {
    validRates = false;
    return;
  }
```

**Note:** The simulator form (line 423) correctly handles 0%, creating an inconsistency.

---

### 2. Chart.js CDN Failure - Silent Failure
**File:** `/home/user/fava-envelope/src/fava_envelope/static/js/envelope-budget.js` (Lines 19-33)

**Issue:** If Chart.js CDN is unreachable or blocked (corporate firewall, outage), all charts fail silently. Users see empty chart containers with no explanation.

**Current Code:**
```javascript
script.onerror = () => reject(new Error('Failed to load Chart.js'));
```

**Templates catch but only log:**
```javascript
} catch (error) {
  console.error('Error initializing charts:', error);
}
```

**Fix:** Add user-visible error message in templates:
```javascript
} catch (error) {
  console.error('Error initializing charts:', error);
  document.querySelectorAll('.envelope-chart-container').forEach(container => {
    container.innerHTML = `
      <div style="padding: 2rem; text-align: center; color: #666;">
        <p><strong>Unable to load charts</strong></p>
        <p>Chart library failed to load. Please check your internet connection.</p>
      </div>
    `;
  });
}
```

**Additional Recommendation:** Add fallback CDN or bundle Chart.js locally.

---

### 3. Chart.js CDN Load Timeout
**File:** `/home/user/fava-envelope/src/fava_envelope/static/js/envelope-budget.js` (Lines 24-32)

**Issue:** No timeout mechanism for CDN script loading. Page may appear to hang indefinitely.

**Fix:** Add timeout to loadChartJS:
```javascript
return new Promise((resolve, reject) => {
  const script = document.createElement('script');
  script.src = 'https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js';
  script.integrity = 'sha256-CC8fCi1diNKJVVoqEW2X1H7cI91yLjVR3nVDZvEqVaw=';
  script.crossOrigin = 'anonymous';
  script.onload = () => resolve();
  script.onerror = () => reject(new Error('Failed to load Chart.js'));

  // Add timeout
  const timeout = setTimeout(() => {
    reject(new Error('Chart.js load timeout'));
  }, 10000); // 10 second timeout

  script.onload = () => {
    clearTimeout(timeout);
    resolve();
  };

  document.head.appendChild(script);
});
```

---

## HIGH PRIORITY

### 4. Empty Months List IndexError
**File:** `/home/user/fava-envelope/src/fava_envelope/templates/EnvelopeBudget.html` (Line 5)
**Also:** `Analytics.html` (Line 5)

**Issue:** `get_budget_months(budget_id)[-1]` crashes with IndexError if months list is empty.

**Fix:**
```jinja2
{% set month = request.args.get('month') %}
{% if not month %}
  {% set months_list = extension.get_budget_months(budget_id) %}
  {% if months_list %}
    {% set month = months_list[-1] %}
  {% else %}
    {% set month = None %}
  {% endif %}
{% endif %}
```

---

### 5. Inconsistent Navigation Links Across Pages
**Files:** Multiple templates

**Issue:** Navigation links use different URL patterns:
- Analytics.html uses hash fragments (`#analytics`, `#savings`)
- Savings.html uses different `extension_name`
- Debt.html uses `page` parameter

**Fix:** Standardize all navigation to use the `page` parameter approach:
```html
<a href="{{ url_for('extension_report', extension_name='EnvelopeBudget', budget=budget_id, month=month, page='analytics') }}"
   class="envelope-nav-item">Analytics</a>
<a href="{{ url_for('extension_report', extension_name='EnvelopeBudget', budget=budget_id, month=month, page='savings') }}"
   class="envelope-nav-item">Savings</a>
<a href="{{ url_for('extension_report', extension_name='EnvelopeBudget', budget=budget_id, month=month, page='debt') }}"
   class="envelope-nav-item">Debt</a>
```

Apply to all templates: Analytics.html, Savings.html, Debt.html.

---

### 6. Monthly Payment Less Than Minimum Payments
**File:** `/home/user/fava-envelope/src/fava_envelope/templates/Debt.html` (Lines 493-503)

**Issue:** If user enters monthly payment less than sum of all minimum payments, `remainingPayment` goes negative and debt calculations are incorrect.

**Fix:** Add validation before calculation:
```javascript
// Calculate total minimum payments
const totalMinPayment = debts.reduce((sum, debt) => {
  return sum + Math.max(debt.balance * 0.02, Math.min(25, debt.balance));
}, 0);

if (monthly < totalMinPayment) {
  alert(`Monthly payment ($${monthly.toFixed(2)}) is less than the total minimum payments ($${totalMinPayment.toFixed(2)}). Please increase your monthly payment.`);
  return;
}
```

---

### 7. Negative Savings Rate Not Displayed
**File:** `/home/user/fava-envelope/src/fava_envelope/templates/Savings.html` (Lines 243-244)

**Issue:** Y-axis is configured with `beginAtZero: true` and `max: 100`, preventing display of negative savings rates (expenses > income).

**Current Code:**
```javascript
y: {
  beginAtZero: true,
  max: 100,
```

**Fix:**
```javascript
y: {
  beginAtZero: false,
  suggestedMin: -50,  // Allow negative rates
  suggestedMax: 100,
  ticks: {
    callback: function(value) {
      return value + '%';
    }
  }
}
```

---

### 8. Negative Values in Charts Not Displayed Properly
**File:** `/home/user/fava-envelope/src/fava_envelope/static/js/envelope-budget.js` (Lines 249-260)

**Issue:** All charts use `beginAtZero: true`, which may truncate negative values or force inappropriate axis ranges.

**Fix:** Make axis configuration conditional based on chart type:
```javascript
// For charts that can have negative values (savings rate, available balance)
scales: {
  y: {
    beginAtZero: false,  // Allow axis to adjust
    ticks: { ... }
  }
}

// For charts that should start at zero (spending, budgeted amounts)
scales: {
  y: {
    beginAtZero: true,
    ticks: { ... }
  }
}
```

---

### 9. Invalid Month Format Not Validated
**File:** `/home/user/fava-envelope/src/fava_envelope/__init__.py` (Lines 627-628)

**Issue:** `get_category_breakdown()` validates month exists in budget range but doesn't validate format. Malformed month strings like "2024-13" or "2024" could cause KeyError.

**Fix:** Add format validation:
```python
import re

def get_category_breakdown(self, budget_id: int, month: str) -> dict:
    if not 0 <= budget_id < len(self.budgets):
        raise FavaAPIError(f"invalid budget ID: {budget_id}")

    # Validate month format
    if not re.match(r'^\d{4}-\d{2}$', month):
        raise FavaAPIError(f"invalid month format: {month}, expected YYYY-MM")

    budget_ctx = self.budgets[budget_id]

    if month not in budget_ctx.months:
        raise FavaAPIError(f"invalid month: {month}, not in budget range")
```

---

### 10. Date Config Parsing No Error Handling
**File:** `/home/user/fava-envelope/src/fava_envelope/__init__.py` (Line 104)

**Issue:** Invalid start_date format in config causes unhandled `ValueError`.

**Current Code:**
```python
start_date_str = b.get("start date", "2000-01")
start_date = datetime.datetime.strptime(start_date_str, "%Y-%m").date()
```

**Fix:**
```python
start_date_str = b.get("start date", "2000-01")
try:
    start_date = datetime.datetime.strptime(start_date_str, "%Y-%m").date()
except ValueError as e:
    raise FavaAPIError(f"Invalid start date format '{start_date_str}' in budget '{b.get('name')}': {e}")
```

---

### 11. Budget ID Type Safety
**File:** `/home/user/fava-envelope/src/fava_envelope/__init__.py` (Multiple methods)

**Issue:** Methods expect `int` but no validation if budget_id is None or wrong type.

**Fix:** Add type checking decorator or inline validation:
```python
def bootstrap(self, id: int, month: Month):
    if not isinstance(id, int):
        raise FavaAPIError(f"budget_id must be integer, got {type(id).__name__}")
    if not 0 <= id < len(self.budgets):
        raise FavaAPIError(f"invalid dashboard ID: {id}, maybe no budgets defined")
```

Apply to all methods with budget_id parameter.

---

### 12. AssertionError Not Handled Gracefully
**File:** `/home/user/fava-envelope/src/fava_envelope/__init__.py` (Lines 423-428)

**Issue:** When position has multiple currencies, AssertionError is re-raised with no context.

**Current Code:**
```python
try:
    pos = balance.get_only_position()
except AssertionError:
    raise
```

**Fix:**
```python
try:
    pos = balance.get_only_position()
except AssertionError as e:
    raise FavaAPIError(
        f"Account {account} has multiple currencies. "
        f"Envelope budgeting requires single currency per budget."
    ) from e
```

---

### 13. Negative Income Edge Case
**File:** `/home/user/fava-envelope/src/fava_envelope/__init__.py` (Line 680)

**Issue:** Negative income (rare but possible due to refunds/adjustments) returns 0% savings rate, masking unusual financial situation.

**Current Code:**
```python
rate = (savings / income * 100) if income > 0 else 0.0
```

**Fix:**
```python
if income > 0:
    rate = (savings / income * 100)
elif income < 0:
    rate = float('nan')  # Or special handling
else:
    rate = 0.0
```

Or add warning/logging for negative income months.

---

### 14. IE11/Legacy Browser Compatibility
**Files:** All JavaScript files

**Issue:** Extension uses ES6+ features (async/await, arrow functions, template literals, const/let) that don't work in IE11.

**Options:**
1. **Document browser requirements** - Minimum Chrome 55, Firefox 52, Safari 11
2. **Add transpilation** - Use Babel to compile to ES5
3. **Add polyfills** - For Promise, fetch, etc.

**Recommendation:** Document requirements in README and show graceful error for unsupported browsers.

---

## MEDIUM PRIORITY

### 15. Month Parameter Not Preserved in Navigation
**Files:** `Savings.html`, `Debt.html`

**Issue:** Navigation links don't include `month` parameter, losing user's month selection.

**Fix:** Add `month=month` to all navigation links (see issue #5 for example).

---

### 16. Calculator Visible When No Debts
**File:** `/home/user/fava-envelope/src/fava_envelope/templates/Debt.html`

**Issue:** Debt calculator forms are visible even when no debt accounts exist. Calculate buttons fail silently.

**Fix:** Wrap calculator sections in conditional:
```jinja2
{% if debts and debts|length > 0 %}
  <div class="envelope-debt-calculator">
    <!-- Calculator form -->
  </div>

  <div class="envelope-debt-simulator">
    <!-- Simulator form -->
  </div>
{% else %}
  <div style="padding: 2rem; text-align: center; color: #666;">
    <p>No debt accounts found. Add a Liabilities account to use the debt payoff calculator.</p>
  </div>
{% endif %}
```

---

### 17. Extra Payment After Payoff Ignored Silently
**File:** `/home/user/fava-envelope/src/fava_envelope/templates/Debt.html` (Lines 480-483)

**Issue:** If extra payment month is after debt payoff month, payment is ignored with no warning.

**Fix:** Add validation after baseline calculation:
```javascript
// After calculating baseline payoff
const baselineMonths = performDebtCalculation(...);

if (extraMonth > baselineMonths.months_to_payoff) {
  alert(`Note: Extra payment scheduled for month ${extraMonth}, but debt is paid off in month ${baselineMonths.months_to_payoff}. The extra payment will have no effect.`);
  // Option: Apply extra payment to month 1 instead, or just warn
}
```

---

### 18. Export Chart Failure Silent
**File:** `/home/user/fava-envelope/src/fava_envelope/static/js/envelope-budget.js` (Lines 507-511)

**Issue:** Export only logs to console when chart is invalid. No user feedback.

**Fix:**
```javascript
function exportChartAsPNG(chart, filename = 'chart') {
  if (!chart || !chart.canvas) {
    console.error('Invalid chart instance');
    alert('Unable to export chart. Please ensure the chart has loaded properly.');
    return;
  }
  // ... rest of function
}
```

---

### 19. Large Canvas Export Memory Issues
**File:** `/home/user/fava-envelope/src/fava_envelope/static/js/envelope-budget.js` (Line 519)

**Issue:** Very large charts (100+ months, 50+ categories) can create massive PNG files causing browser freezing.

**Fix:** Add dimension check and warning:
```javascript
function exportChartAsPNG(chart, filename = 'chart') {
  if (!chart || !chart.canvas) {
    console.error('Invalid chart instance');
    return;
  }

  const canvas = chart.canvas;
  const size = canvas.width * canvas.height;

  if (size > 10000000) { // ~10 megapixels
    if (!confirm('This chart is very large and may take a while to export. Continue?')) {
      return;
    }
  }

  // ... rest of export logic
}
```

---

### 20. Chart Memory Leaks
**Files:** `Analytics.html`, `Savings.html`

**Issue:** Charts are stored globally but never destroyed on page navigation.

**Current Code:**
```javascript
window.incomeExpensesChart = incomeExpensesChart;
window.savingsRateChart = savingsRateChart;
```

**Fix:** Add cleanup function and call on page unload:
```javascript
function cleanupCharts() {
  if (window.incomeExpensesChart) {
    window.incomeExpensesChart.destroy();
    window.incomeExpensesChart = null;
  }
  if (window.savingsRateChart) {
    window.savingsRateChart.destroy();
    window.savingsRateChart = null;
  }
  // ... destroy other charts
}

window.addEventListener('beforeunload', cleanupCharts);
```

---

### 21. Filter Input No Debounce in Template
**File:** `/home/user/fava-envelope/src/fava_envelope/templates/EnvelopeBudget.html` (Line 206)

**Issue:** Filter runs on every keystroke without debouncing, causing performance issues with 100+ rows.

**Fix:** Use the debounce function from envelope-budget.js:
```javascript
const debouncedFilter = EnvelopeBudget.debounce(filterRows, 300);
filterInput.addEventListener('input', debouncedFilter);
```

---

### 22. Zero Total Debt Shows Confusing Results
**File:** `/home/user/fava-envelope/src/fava_envelope/templates/Debt.html`

**Issue:** If all debts are $0, calculator shows 0 months payoff with empty chart.

**Fix:** Add validation:
```javascript
const totalDebt = debts.reduce((sum, debt) => sum + debt.balance, 0);

if (totalDebt < 0.01) {
  alert('All debts are paid off! No calculation needed.');
  return;
}
```

---

### 23. Column Type JSON Parsing Failure
**File:** `/home/user/fava-envelope/src/fava_envelope/static/js/envelope-budget.js` (Line 1043)

**Issue:** Invalid JSON in `data-column-types` causes exception.

**Fix:**
```javascript
let columnTypes = {};
try {
  columnTypes = table.dataset.columnTypes ? JSON.parse(table.dataset.columnTypes) : {};
} catch (e) {
  console.error('Invalid column types JSON:', e);
  columnTypes = {};
}
```

---

### 24. Missing DataFrame Columns Could Crash
**File:** `/home/user/fava-envelope/src/fava_envelope/__init__.py` (Lines 471-496)

**Issue:** Assumes specific rows exist in DataFrame (e.g., "Overspent"). Missing rows cause KeyError.

**Fix:** Add existence check:
```python
if "Overspent" in df.index:
    income_table_rows.append({
        "Name": "Overspent in prev month",
        "Amount": df.loc["Overspent", month],
    })
```

Apply to all DataFrame row accesses.

---

### 25. Query Result Format Not Validated
**File:** `/home/user/fava-envelope/src/fava_envelope/__init__.py` (Line 795)

**Issue:** Assumes query returns expected format. If query fails, `rows[1]` could fail.

**Fix:**
```python
rows = query.run_query(...)

if not rows or len(rows) < 2:
    return []  # No results

debts = []
for row in rows[1]:
    # ... process rows
```

---

### 26. Empty Budget Selector No User Guidance
**File:** `/home/user/fava-envelope/src/fava_envelope/templates/EnvelopeBudget.html` (Lines 36-46)

**Issue:** If no budgets configured, selector is empty with no helpful message.

**Fix:**
```jinja2
{% if bootstrap.budgets %}
  {% for budget in bootstrap.budgets %}
    <!-- existing budget selector -->
  {% endfor %}
{% else %}
  <div style="padding: 1rem; background: #fff3cd; border: 1px solid #ffc107; border-radius: 4px;">
    <strong>No budgets configured.</strong> Add budget configuration to your Fava config file.
  </div>
{% endif %}
```

---

### 27. JavaScript Disabled No Fallback
**Files:** All templates

**Issue:** No `<noscript>` tags to inform users when JavaScript is disabled.

**Fix:** Add to each template:
```html
<noscript>
  <div style="padding: 2rem; background: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; margin: 1rem; border-radius: 4px;">
    <strong>JavaScript Required</strong>
    <p>This extension requires JavaScript for interactive features (charts, sorting, filtering). Please enable JavaScript to use these features.</p>
  </div>
</noscript>
```

---

### 28. CDN Single Point of Failure
**File:** `/home/user/fava-envelope/src/fava_envelope/static/js/envelope-budget.js` (Line 26)

**Issue:** Only one CDN source for Chart.js. CDN failure breaks all charts.

**Fix:** Add fallback CDN:
```javascript
async function loadChartJS() {
  if (typeof Chart !== 'undefined') {
    return Promise.resolve();
  }

  const cdns = [
    {
      url: 'https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js',
      integrity: 'sha256-CC8fCi1diNKJVVoqEW2X1H7cI91yLjVR3nVDZvEqVaw='
    },
    {
      url: 'https://unpkg.com/chart.js@4.4.1/dist/chart.umd.js',
      integrity: null  // No SRI for fallback
    }
  ];

  for (const cdn of cdns) {
    try {
      await loadFromCDN(cdn.url, cdn.integrity);
      return;
    } catch (e) {
      console.warn(`Failed to load from ${cdn.url}:`, e);
    }
  }

  throw new Error('Failed to load Chart.js from all CDNs');
}
```

---

### 29. Sort State Not Announced to Screen Readers
**File:** `/home/user/fava-envelope/src/fava_envelope/static/js/envelope-budget.js` (Lines 620-631)

**Issue:** Sort indicators updated visually but no ARIA attributes for accessibility.

**Fix:**
```javascript
// Update sort indicator and ARIA
indicator.textContent = direction === 'asc' ? '▲' : '▼';
header.setAttribute('aria-sort', direction === 'asc' ? 'ascending' : 'descending');

// Clear other headers
headers.forEach(h => {
  if (h !== header) {
    h.removeAttribute('aria-sort');
    const ind = h.querySelector('.envelope-sort-indicator');
    if (ind) ind.textContent = '⇅';
  }
});
```

---

### 30. Filter Results Not Announced
**File:** `/home/user/fava-envelope/src/fava_envelope/templates/EnvelopeBudget.html` (Line 202)

**Issue:** Filter results only logged to console, not announced to screen readers.

**Fix:** Add live region:
```html
<div id="filter-status" class="envelope-sr-only" role="status" aria-live="polite"></div>

<script>
function filterRows() {
  // ... existing filter logic ...

  // Update live region for screen readers
  document.getElementById('filter-status').textContent =
    `Showing ${visibleCount} of ${rows.length} envelopes`;
}
</script>
```

---

### 31. Negative Income Shows as 0% Rate
**File:** `/home/user/fava-envelope/src/fava_envelope/__init__.py` (Line 680)

**Issue:** See #13 - duplicate, consolidate with HIGH priority item.

---

### 32. Savings Rate >100% Clipped
**File:** `/home/user/fava-envelope/src/fava_envelope/templates/Savings.html` (Line 244)

**Issue:** Chart has hard `max: 100` cap, clipping high savings rates.

**Fix:**
```javascript
y: {
  suggestedMin: 0,
  suggestedMax: 100,  // Suggested, not hard limit
  // ... rest of config
}
```

---

### 33. Very Large Numbers No Abbreviation
**File:** `/home/user/fava-envelope/src/fava_envelope/static/js/envelope-budget.js` (Lines 252-257)

**Issue:** Numbers >1M produce long labels that may overlap.

**Fix:**
```javascript
callback: function(value) {
  const absValue = Math.abs(value);
  if (absValue >= 1000000) {
    return '$' + (value / 1000000).toFixed(1) + 'M';
  } else if (absValue >= 1000) {
    return '$' + (value / 1000).toFixed(1) + 'K';
  }
  return '$' + value;
}
```

---

### 34. Flexbox Gap Property Not Supported in Older Safari
**File:** `/home/user/fava-envelope/src/fava_envelope/static/css/envelope-budget.css` (Lines 25, 521)

**Issue:** `gap` property in flexbox not supported in Safari <14.1.

**Fix:** Add fallback margins:
```css
.envelope-filters {
  display: flex;
  gap: 1rem;
}

/* Fallback for older browsers */
@supports not (gap: 1rem) {
  .envelope-filters > * + * {
    margin-left: 1rem;
  }
}
```

---

### 35. Debt Calculator Min-Height Issues on Small Screens
**File:** `/home/user/fava-envelope/src/fava_envelope/static/css/envelope-budget.css` (Lines 100-101)

**Issue:** `min-height: 300px` on charts may push content off-screen on small devices.

**Fix:**
```css
@media (max-width: 480px) {
  .envelope-chart-canvas {
    min-height: 200px;  /* Reduce for mobile */
  }
}
```

---

### 36. Snowball/Avalanche Ties Non-Deterministic
**File:** `/home/user/fava-envelope/src/fava_envelope/templates/Debt.html` (Lines 465-469)

**Issue:** When debts have equal balance/rate, sort order is unstable across browsers.

**Fix:**
```javascript
if (strategy === 'snowball') {
  debts.sort((a, b) => {
    if (a.balance !== b.balance) {
      return a.balance - b.balance;
    }
    return a.account.localeCompare(b.account);  // Secondary sort by name
  });
} else { // avalanche
  debts.sort((a, b) => {
    if (b.rate !== a.rate) {
      return b.rate - a.rate;
    }
    return a.account.localeCompare(b.account);
  });
}
```

---

### 37. Chart Export Button No ARIA Label
**Files:** `Analytics.html`, `Savings.html`

**Issue:** Export buttons don't explain what's being exported to screen readers.

**Fix:**
```html
<button class="envelope-btn envelope-btn-small"
        id="export-spending-trends"
        aria-label="Export spending trends chart as PNG image">
  Export
</button>
```

---

### 38. Modal Focus Trapping Not Implemented
**File:** `/home/user/fava-envelope/src/fava_envelope/static/css/envelope-budget.css` (Lines 353-398)

**Issue:** Modal CSS exists but no JavaScript for focus management.

**Note:** Currently no modals are used, but if added later, implement focus trapping.

---

### 39. Performance: Large Datasets Slow
**File:** `/home/user/fava-envelope/src/fava_envelope/__init__.py`

**Issue:** With 100+ envelopes and 100+ months, calculations may be slow.

**Recommendation:**
1. Profile `calc_budget_accconut_activity()` with large datasets
2. Consider caching budget calculations
3. Add loading indicators during long operations

---

## LOW PRIORITY

### 40. Empty Envelopes Table No Message
**File:** `/home/user/fava-envelope/src/fava_envelope/templates/EnvelopeBudget.html`

**Issue:** Empty envelopes table shows headers but no "no data" message.

**Fix:**
```jinja2
<tbody>
  {% if bootstrap.envelopes[1] %}
    {% for row in bootstrap.envelopes[1] %}
      <!-- table rows -->
    {% endfor %}
  {% else %}
    <tr>
      <td colspan="4" style="text-align: center; padding: 2rem; color: #666;">
        No envelopes configured for this budget.
      </td>
    </tr>
  {% endif %}
</tbody>
```

---

### 41. Empty Income Summary Unclear
**File:** `/home/user/fava-envelope/src/fava_envelope/__init__.py`

**Issue:** If month is None, income table is empty with no explanation.

**Fix:** Add "No data available" row when month is None.

---

### 42. Single Month Budget Edge Case
**File:** `/home/user/fava-envelope/src/fava_envelope/__init__.py`

**Issue:** Works correctly but worth documenting behavior.

**Action:** Add comment explaining first month skip logic.

---

### 43. Filter No Matches No Visual Feedback
**File:** `/home/user/fava-envelope/src/fava_envelope/templates/EnvelopeBudget.html`

**Issue:** When filter matches nothing, user only sees empty table.

**Fix:** Show message when visibleCount === 0:
```javascript
const noResults = document.getElementById('no-filter-results');
if (visibleCount === 0) {
  if (!noResults) {
    const msg = document.createElement('div');
    msg.id = 'no-filter-results';
    msg.style.cssText = 'padding: 2rem; text-align: center; color: #666;';
    msg.textContent = 'No envelopes match your filters.';
    tbody.parentElement.appendChild(msg);
  }
} else if (noResults) {
  noResults.remove();
}
```

---

### 44. Chart with Empty Data Shows Blank
**Files:** `Analytics.html`, `Savings.html`

**Issue:** Charts with no data render blank with no message.

**Fix:** Check data before creating chart:
```javascript
if (!spendingTrendsData.labels || spendingTrendsData.labels.length === 0) {
  document.getElementById('spendingTrendsChart').parentElement.innerHTML = `
    <div style="padding: 2rem; text-align: center; color: #666;">
      No spending data available for this budget.
    </div>
  `;
} else {
  const spendingTrendsChart = EnvelopeBudget.createLineChart(...);
}
```

---

### 45. Single Data Point Charts Look Empty
**Files:** Chart templates

**Issue:** Charts with one month/category look sparse.

**Recommendation:** Document minimum data requirements or show alternative visualization.

---

### 46. Extra Payment Month Exceeds Duration Confusing
**File:** `/home/user/fava-envelope/src/fava_envelope/templates/Debt.html`

**Issue:** See #17 - duplicate.

---

### 47. Payment Greater Than Debt Works But Unclear
**File:** `/home/user/fava-envelope/src/fava_envelope/templates/Debt.html`

**Issue:** Works correctly but could show message that debt is paid immediately.

**Fix:** Add informational message when monthly > total debt.

---

### 48. Very Large Currency Amounts Break Layout
**Files:** Templates with currency display

**Issue:** Amounts >$1B may overflow table cells.

**Fix:** Use abbreviated format (see #33) or add CSS overflow handling:
```css
.envelope-table td.numeric {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 150px;
}
```

---

### 49. Table Horizontal Scroll Only Solution on Mobile
**File:** `/home/user/fava-envelope/src/fava_envelope/static/css/envelope-budget.css`

**Issue:** Tables require horizontal scrolling on mobile, not ideal UX.

**Alternative:** Consider card layout for mobile:
```css
@media (max-width: 480px) {
  .envelope-table tr {
    display: block;
    margin-bottom: 1rem;
    border: 1px solid #ddd;
  }
  .envelope-table td {
    display: flex;
    justify-content: space-between;
  }
  .envelope-table td::before {
    content: attr(data-label);
    font-weight: bold;
  }
}
```

---

### 50. Chart Tooltips May Overlap on Dense Data
**Files:** Chart configurations

**Issue:** Many data points cause overlapping tooltips.

**Recommendation:** Use Chart.js tooltip positioning options.

---

### 51. Loading Spinners Not Used
**File:** `/home/user/fava-envelope/src/fava_envelope/static/css/envelope-budget.css` (Lines 331-351)

**Issue:** Loading spinner CSS exists but not used in templates.

**Fix:** Add loading state while charts initialize:
```html
<div class="envelope-chart-container">
  <div class="envelope-chart-loading">
    <div class="envelope-spinner"></div>
  </div>
  <canvas id="myChart"></canvas>
</div>

<script>
// Remove loading state after chart creation
container.querySelector('.envelope-chart-loading').remove();
</script>
```

---

### 52. Touch Target Size May Be Small
**File:** `/home/user/fava-envelope/src/fava_envelope/static/css/envelope-budget.css`

**Issue:** Sort indicators and small buttons may be hard to tap on mobile.

**Fix:** Increase tap target size:
```css
@media (max-width: 768px) {
  .envelope-table th {
    padding: 1rem;  /* Larger tap area */
  }
  .envelope-sort-indicator {
    font-size: 1.2rem;
  }
}
```

---

### 53. No <th scope> Attributes for Accessibility
**Files:** All templates with tables

**Issue:** Table headers missing scope attribute for screen readers.

**Fix:**
```html
<th scope="col">Account</th>
<th scope="col" class="num numeric">Budgeted</th>
```

---

### 54. Best Month Showing 0% May Be Misleading
**File:** `/home/user/fava-envelope/src/fava_envelope/__init__.py` (Line 689)

**Issue:** If all savings rates are 0, max() returns first month as "best."

**Fix:** Check if best rate is meaningful:
```python
best_month_data = max(savings_rates, key=lambda x: x[1])
best_month_dict = {
    "month": best_month_data[0],
    "rate": best_month_data[1]
} if best_month_data[1] > 0 else None
```

---

## Testing Recommendations

Based on edge case analysis, add these test cases:

```python
# Backend tests
def test_savings_rate_zero_income()
def test_savings_rate_negative_income()
def test_savings_rate_greater_than_100_percent()
def test_empty_months_list()
def test_invalid_month_format()
def test_invalid_budget_id_types()
def test_category_breakdown_empty_month()
def test_debt_accounts_empty()
def test_debt_accounts_multiple_currencies()
def test_malformed_query_results()
def test_missing_dataframe_rows()
def test_invalid_start_date_format()
def test_single_month_budget()
def test_single_envelope_account()

# Frontend/Integration tests
def test_chart_empty_dataset()
def test_chart_single_datapoint()
def test_chartjs_load_failure()
def test_zero_interest_rate_calculator()
def test_monthly_payment_less_than_minimum()
def test_negative_savings_rate_display()
def test_export_chart_null_instance()
def test_filter_no_matches()
def test_sort_empty_table()
def test_navigation_preserves_state()
```

---

## Documentation Updates Needed

1. **Browser Requirements:**
   - Chrome 55+, Firefox 52+, Safari 11+, Edge 79+
   - IE11 not supported

2. **Known Limitations:**
   - Single currency per budget
   - Maximum 600 months for debt payoff calculation
   - Charts require JavaScript enabled
   - Optimal performance with <100 envelopes, <120 months

3. **Configuration Validation:**
   - Start date must be in YYYY-MM format
   - Budget accounts require valid regex patterns
   - Liability accounts must be single currency

4. **Accessibility Notes:**
   - Keyboard navigation supported
   - Screen reader compatible with ARIA labels
   - High contrast mode supported

---

## Priority Summary

**Immediate Action Required (CRITICAL):**
- Issues #1, #2, #3

**Address Before Next Release (HIGH):**
- Issues #4-14

**Improve When Possible (MEDIUM):**
- Issues #15-39

**Nice to Have (LOW):**
- Issues #40-54

---

## Conclusion

The fava-envelope extension enhancements are substantially complete and functional. Most edge cases are handled correctly or have low impact. The critical and high-priority items identified above should be addressed for production deployment, while medium and low priority items can be handled iteratively based on user feedback and real-world usage patterns.

**Total Issues:** 54 (3 Critical, 11 High, 25 Medium, 15 Low)

**Estimated Fix Time:**
- Critical: 2-4 hours
- High: 8-12 hours
- Medium: 16-24 hours
- Low: 8-12 hours
- **Total: 34-52 hours** (approximately 1-1.5 weeks of development)
