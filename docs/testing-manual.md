# Manual Browser-Based Testing Guide

This guide covers manual validation of fava-envelope features through the Fava web interface.

## Prerequisites

1. Install fava-envelope: `pip install -e .` or `uv sync`
2. Have a beancount file with envelope configuration (use `example.beancount` for testing)
3. Start Fava: `fava example.beancount`
4. Navigate to the "Envelope Budget" extension in the Fava sidebar

## Test Scenarios

### 1. Extension Loading

| Test | Steps | Expected Result |
|------|-------|-----------------|
| Extension appears | Start Fava, check sidebar | "Envelope Budget" link visible |
| Extension loads | Click "Envelope Budget" | Page loads without errors |
| No config error | Access with no budgets defined | FavaAPIError message displayed |

### 2. Budget Selector Navigation

| Test | Steps | Expected Result |
|------|-------|-----------------|
| Budget list displays | Load extension page | All configured budgets shown in header |
| Current budget highlighted | View budget selector | Current budget is plain text, others are links |
| Switch budget | Click different budget link | Page reloads with new budget data |
| URL parameter | Check URL after switch | `?budget=N` parameter updated |

### 3. Month Selector Navigation

| Test | Steps | Expected Result |
|------|-------|-----------------|
| Month list displays | Load extension page | All available months shown |
| Chronological order | Review month list | Months ordered earliest to latest |
| Current month highlighted | View month selector | Current month is plain text |
| Switch month | Click different month | Page reloads with selected month data |
| Default month | Load without `?month=` | Defaults to most recent month |
| URL parameters | Check URL after switch | Both `budget` and `month` preserved |

### 4. Income Summary Table

Verify the top table displays these 5 rows correctly:

| Row | Test | Expected |
|-----|------|----------|
| Funds for month | Check value | Shows available income (positive or zero) |
| Overspent in prev month | First month | Should be 0.00 |
| Overspent in prev month | Subsequent months | Shows negative if prior month overspent |
| Budgeted for month | Check value | Shows negative (allocated away) |
| To be budgeted | Check value | Funds - Budgeted + Overspent |
| Budgeted in future | Check value | Shows pre-allocated amounts |

### 5. Envelope Details Table

| Test | Steps | Expected Result |
|------|-------|-----------------|
| Columns present | View table header | Account, Budgeted, Activity, Available |
| All envelopes shown | Count rows | One row per expense category with activity |
| Budgeted values | Check allocations | Match configured `allocate` directives |
| Activity values | Check spending | Match transaction totals for month |
| Available calculation | Verify math | Available = Budgeted + Activity |
| Rollover logic | Compare months | Positive available carries forward |
| Negative rollover | Overspent envelope | Resets to 0 in next month (not carried) |

### 6. Data Accuracy Validation

Using `example.beancount` test file:

| Test | Steps | Expected Result |
|------|-------|-----------------|
| Starting balance | Check first month "Funds" | Matches budget account balance at start date |
| Known allocation | Find "Expenses:Health:Dental:Insurance" | Shows 5.80 budgeted (from allocate directive) |
| Zero allocation | Find "Expenses:Financial:Fees" | Shows 0.00 budgeted |
| Transaction totals | Pick a month with known spending | Activity matches sum of transactions |

### 7. Edge Cases

| Test | Steps | Expected Result |
|------|-------|-----------------|
| Single budget | Config with 1 budget | Budget selector shows single option |
| Single month | Budget just started | Month selector shows single month |
| No transactions | Month with no activity | Envelopes show 0.00 activity |
| Large amounts | Values > 1,000,000 | Proper formatting with commas |
| Decimal precision | Values with cents | Shows 2 decimal places |
| Negative values | Overspending | Displays with minus sign |

### 8. Error Handling

| Test | Steps | Expected Result |
|------|-------|-----------------|
| Invalid budget ID | URL `?budget=999` | FavaAPIError with helpful message |
| Invalid month | URL `?month=invalid` | Graceful handling or error message |
| Missing config | No `fava-extension` directive | Extension doesn't crash Fava |

### 9. Query Parameter Combinations

| URL | Expected Result |
|-----|-----------------|
| `/extension/EnvelopeBudget` | Default budget (0), latest month |
| `?budget=0` | First budget, latest month |
| `?budget=1` | Second budget (if exists), latest month |
| `?month=2015-06` | Default budget, June 2015 |
| `?budget=0&month=2015-06` | First budget, June 2015 |

## Validation Checklist

### Initial Load
- [ ] Extension loads without JavaScript errors (check browser console)
- [ ] No Python tracebacks in Fava server output
- [ ] Page renders completely

### Navigation
- [ ] All budget links work
- [ ] All month links work
- [ ] Browser back/forward buttons work
- [ ] Page refreshes correctly

### Data Display
- [ ] Currency symbols display correctly
- [ ] Numbers align properly in columns
- [ ] Table headers are visible
- [ ] Scrolling works for long envelope lists

### Cross-Browser Testing
- [ ] Chrome/Chromium
- [ ] Firefox
- [ ] Safari (if on macOS)
- [ ] Mobile browser (responsive layout)

## Debugging Tips

1. **Check Fava server logs**: Print statements in the extension output to terminal
2. **Browser DevTools**: Network tab shows API calls, Console shows JS errors
3. **View page source**: Verify data rendered correctly in HTML
4. **URL manipulation**: Test edge cases by editing query parameters directly
