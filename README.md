# Order data cleaning and reporting

A Python script cleans CSV order exports, removes duplicates and records why rows were rejected. Run it locally to produce a clean CSV and JSON summary. Configure the optional n8n webhook to log totals in Google Sheets and send Telegram alerts.

[Python script](clean_orders.py) · [Sample input](messy_orders.csv) · [Workflow JSON](Order%20Data%20Cleaning%20Report.json) · [Setup](#setup)

![n8n routes a summary to Sheets and Telegram and branches for rejected orders](workflow-screenshot.png)

## What it does

**Python script**

- Reads a messy CSV file of orders.
- Cleans names and products: removes extra spaces and fixes capitalization (` ahmad ` becomes `Ahmad`, `HEADPHONES` becomes `Headphones`).
- Cleans prices (`$1,200.50` becomes `1200.5`) and dates (three formats become `YYYY-MM-DD`).
- Removes duplicate orders and rejects invalid rows, with a clear reason for each (`quantity is empty`, `unknown date format: ...`, `duplicate order`).
- Saves `clean_orders.csv` and `summary.json`.
- Sends the summary only when `WEBHOOK_URL` is set.

**n8n workflow**

- `Receive Summary` receives the summary from the script.
- `Save Summary to Sheet` adds a new row to Google Sheets.
- `Send Sales Summary` sends the order count, revenue, and top product to Telegram.
- `Has Rejected Orders?` checks if any order was rejected. If yes, `Alert Rejected Orders` sends the details to Telegram.

## Example

Input (`messy_orders.csv`, 8 rows with duplicates, bad quantities, and mixed formats) produces:

```json
{
  "total_orders": 5,
  "total_revenue": 5131.0,
  "top_product": "Headphones",
  "rejected_count": 3,
  "rejected": [
    {"order_id": "1002", "reason": "duplicate order"},
    {"order_id": "1004", "reason": "quantity is empty"},
    {"order_id": "1006", "reason": "unknown date format: not a date"}
  ]
}
```

## Files

| File | Purpose |
|---|---|
| `clean_orders.py` | The cleaning script |
| `messy_orders.csv` | Sample input data |
| `Order Data Cleaning Report.json` | The n8n workflow (import it into n8n) |
| `workflow-screenshot.png` | Workflow overview |

## Setup

**Python**

1. Install Python 3 and the requests library: `python -m pip install requests`
2. Put your CSV in the same folder as the script. Required columns: `order_id`, `customer`, `product`, `qty`, `price`, `date`.
3. Set the file name in `INPUT_FILE` at the top of `clean_orders.py`.
4. Run: `python clean_orders.py`

Dates like `01/10/2026` are read as day/month/year.

**n8n**

1. Import `Order Data Cleaning Report.json` into n8n.
2. Create the credentials. They do not travel inside the JSON file.
   - Telegram: add your bot token from [@BotFather](https://t.me/BotFather).
   - Google Sheets: connect your Google account with OAuth.
3. Create a Google Sheet with a tab named `summary` and these columns in the first row: `date`, `total_orders`, `total_revenue`, `top_product`, `rejected_count`.
4. In the Google Sheets and Telegram nodes, select your own spreadsheet and set your own chat ID.
5. Set the workflow timezone in the workflow settings.
6. Publish the workflow, then copy the **Production** webhook URL from the `Receive Summary` node.
7. Paste that URL into `WEBHOOK_URL` in `clean_orders.py`.

The test webhook URL works for one request only. Use the production URL for regular use.

## Tech used

Python (csv, json, datetime, requests), n8n, Webhooks, Telegram Bot API, Google Sheets API.
