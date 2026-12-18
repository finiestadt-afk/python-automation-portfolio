# Web Scraper → Excel / CSV

Scrapes every product from an online catalogue and delivers a clean, filterable Excel file plus a CSV.

**Demo target:** [books.toscrape.com](https://books.toscrape.com), a sandbox site built for scraping practice (1,000 products, 50 categories).

## What it does
- Walks all categories and follows pagination automatically
- Pulls title, category, price, star rating, stock status and URL
- Optional `--details`: opens each product page for the UPC, exact stock count and description
- Retries failed requests with backoff and waits between requests so it doesn't overload the site
- Exports:
  - `.csv` (UTF-8, opens cleanly in Excel)
  - `.xlsx` with a **Products** sheet (frozen header, filters, auto column widths) and a **Summary** sheet (count, average price and average rating per category)

## Run it
```bash
pip install requests beautifulsoup4 pandas openpyxl
python scraper.py                                  # everything
python scraper.py --category travel --details      # one category, full details
python scraper.py --max-pages 1 --out quick_test   # fast sample
```

## Sample output
- `sample_travel.xlsx` / `.csv`: the Travel category with full details (11 products)
- `sample_all.xlsx` / `.csv`: the full catalogue (1,000 products, 50 categories)

## Adapting it for a client
Only the CSS selectors in `parse_card` / `add_details` are site-specific. The session, retry, pagination and export logic stay the same, so a new site usually takes an hour or two.

> I only scrape publicly available data, and I respect each site's terms and robots.txt.
