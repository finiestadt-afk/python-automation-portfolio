# Web scraper

Scrapes all products from [books.toscrape.com](https://books.toscrape.com) (a site that exists for practising scraping) and saves them as a CSV and an Excel file.

It goes through every category and every page, and saves title, category, price, rating, stock and the product URL. With `--details` it also opens each product page for the UPC, the exact stock count and the description. That's slower, so it's off by default.

The Excel file has two sheets: all products (with filters on the header row), and a summary per category with the number of products, average price and average rating.

```bash
python scraper.py                                # whole site, ~1,000 products, takes about a minute
python scraper.py --category travel --details    # one category, with details
python scraper.py --max-pages 1 --out test       # quick test run
```

`sample_all.xlsx` is the output of a full run. `sample_travel.xlsx` shows the extra columns you get with `--details`.

## Notes
- There's a 0.3 s pause between requests, and failed requests are retried a few times.
- For a different site, you mostly only need to change the selectors in `parse_card` and `add_details`.
- It reads plain HTML. Sites that load their content with JavaScript would need something like Playwright.
- I only scrape public data, and I check a site's terms first.
