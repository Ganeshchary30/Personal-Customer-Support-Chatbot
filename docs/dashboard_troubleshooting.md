# Dashboard Troubleshooting Guide

## Overview

This guide addresses common issues with the analytics and reporting dashboard, including loading failures, data discrepancies, and visualization errors.

## Common Dashboard Issues

### Issue 1: Dashboard Not Loading / Blank Screen

**Symptoms:** Dashboard shows spinning loader indefinitely or white blank screen.

**Resolution Steps:**
1. Hard-refresh the page: `Ctrl+Shift+R` (Windows/Linux) or `Cmd+Shift+R` (Mac).
2. Clear browser cache and cookies for the domain.
3. Check browser console (F12 → Console) for JavaScript errors.
4. Disable browser extensions and retry.
5. Try a different browser (Chrome recommended).
6. Check the status page at status.example.com for ongoing incidents.

**Technical Details:**
The dashboard requires WebSocket connections for real-time data. Ensure:
- Firewall or proxy does not block WebSocket (WSS) connections.
- Network does not interfere with Server-Sent Events (SSE).

---

### Issue 2: Data Not Updating / Stale Data

**Symptoms:** Dashboard shows data from a previous period; refresh button has no effect.

**Resolution Steps:**
1. Check the data range selector in the top-right corner — ensure it matches your expected range.
2. Click the manual refresh icon to force a data pull.
3. Verify your data pipeline status in **Settings → Integrations**.
4. Check if your data source (e.g., database connector, API webhook) is active.
5. For real-time dashboards, confirm your real-time pipeline subscription is active.

**Cache TTL:** Dashboard data is cached for 5 minutes by default. Enterprise plans can configure cache TTL down to 30 seconds.

---

### Issue 3: Charts Showing Incorrect or Missing Data

**Symptoms:** Charts show 0 values, partial data, or numbers that don't match expectations.

**Resolution Steps:**
1. Verify the date range and timezone settings match your expected data window.
2. Check filter configurations — active filters may be excluding data.
3. Confirm data ingestion is working: **Settings → Data Sources → Health**.
4. Review aggregation settings (Sum vs. Average vs. Count).
5. For custom metrics, verify the metric formula is correctly defined.

**Known Issue:** If you recently changed your organization's timezone, historical data may appear shifted. Contact support to request a re-aggregation.

---

### Issue 4: Slow Dashboard Performance

**Symptoms:** Dashboards take >10 seconds to load; charts time out.

**Resolution Steps:**
1. Reduce the date range (large ranges require more computation).
2. Limit the number of dimensions in your chart configuration.
3. Use pre-aggregated datasets for frequently-viewed reports.
4. Enable dashboard caching in **Settings → Dashboard → Performance**.
5. Upgrade to a plan with dedicated compute for dashboards (Enterprise).

**Performance Benchmarks:**
- Up to 1M rows: <3 seconds
- Up to 10M rows: <10 seconds
- >10M rows: Recommend pre-aggregation

---

### Issue 5: Sharing and Export Issues

**Symptoms:** Cannot share dashboard link; PDF export fails or is blank.

**Resolution Steps:**
1. For sharing: Ensure the recipient has at least Viewer role in your organization.
2. For public links: Confirm public sharing is enabled in **Settings → Sharing**.
3. For PDF export failures: Ensure no ad-blocker or browser extension intercepts print actions.
4. Large dashboards (>20 widgets): PDF export may take up to 30 seconds; do not close the tab.
5. For scheduled email reports: Verify SMTP settings in **Settings → Notifications**.

---

### Issue 6: API Data Source Errors

**Symptoms:** Dashboard widget shows "Failed to load data" with API error code.

**Error Codes:**
- `DS_401`: API key expired or invalid — update key in data source settings.
- `DS_403`: Insufficient permissions — check API key scopes.
- `DS_429`: Rate limit exceeded — reduce polling frequency.
- `DS_500`: Upstream API error — check the status of your data source.

## Contact Support

For issues not resolved here:
- Email: support@example.com
- Chat: Available in-app (Professional/Enterprise)
- Include: Browser version, screenshot, and approximate time of issue.
