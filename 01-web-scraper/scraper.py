"""
Product scraper -> clean Excel/CSV export.

Demo target: https://books.toscrape.com (a sandbox site built for scraping practice).
The same structure (listing pages -> detail pages -> table) fits most
e-commerce, directory and listings sites.

Usage:
    python scraper.py                       # all categories, all pages
    python scraper.py --category travel     # one category
    python scraper.py --max-pages 2 --details --out books
"""

from __future__ import annotations

import argparse
import logging
import re
import time
from dataclasses import dataclass, asdict, field
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE_URL = "https://books.toscrape.com/"
RATING_WORDS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

log = logging.getLogger("scraper")


@dataclass
class Product:
    title: str
    category: str
    price_gbp: float
    rating: int
    in_stock: bool
    url: str
    stock_count: int | None = None
    upc: str | None = None
    description: str | None = field(default=None, repr=False)


def make_session() -> requests.Session:
    """HTTP session with retries, backoff and an honest user agent."""
    session = requests.Session()
    retry = Retry(total=4, backoff_factor=0.8, status_forcelist=(429, 500, 502, 503, 504))
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.headers["User-Agent"] = "portfolio-scraper/1.0 (demo)"
    return session


class Scraper:
    def __init__(self, delay: float = 0.3, fetch_details: bool = False):
        self.session = make_session()
        self.delay = delay
        self.fetch_details = fetch_details

    def get_soup(self, url: str) -> BeautifulSoup:
        resp = self.session.get(url, timeout=15)
        resp.raise_for_status()
        resp.encoding = "utf-8"
        time.sleep(self.delay)  # be polite to the server
        return BeautifulSoup(resp.text, "html.parser")

    def categories(self) -> dict[str, str]:
        soup = self.get_soup(BASE_URL)
        links = soup.select("div.side_categories ul li ul li a")
        return {a.get_text(strip=True): urljoin(BASE_URL, a["href"]) for a in links}

    def scrape_category(self, name: str, url: str, max_pages: int | None) -> list[Product]:
        products: list[Product] = []
        page = 0
        while url and (max_pages is None or page < max_pages):
            page += 1
            log.info("%s - page %d", name, page)
            soup = self.get_soup(url)
            for card in soup.select("article.product_pod"):
                products.append(self.parse_card(card, name, url))
            nxt = soup.select_one("li.next a")
            url = urljoin(url, nxt["href"]) if nxt else None
        return products

    def parse_card(self, card, category: str, page_url: str) -> Product:
        link = card.select_one("h3 a")
        rating_cls = card.select_one("p.star-rating")["class"]
        rating = next((RATING_WORDS[c] for c in rating_cls if c in RATING_WORDS), 0)
        price = float(re.sub(r"[^\d.]", "", card.select_one("p.price_color").get_text()))
        product = Product(
            title=link["title"].strip(),
            category=category,
            price_gbp=price,
            rating=rating,
            in_stock="In stock" in card.select_one("p.availability").get_text(),
            url=urljoin(page_url, link["href"]),
        )
        if self.fetch_details:
            self.add_details(product)
        return product

    def add_details(self, product: Product) -> None:
        soup = self.get_soup(product.url)
        table = {th.get_text(strip=True): td.get_text(strip=True)
                 for th, td in zip(soup.select("table th"), soup.select("table td"))}
        product.upc = table.get("UPC")
        m = re.search(r"(\d+) available", table.get("Availability", ""))
        product.stock_count = int(m.group(1)) if m else 0
        desc = soup.select_one("#product_description ~ p")
        product.description = desc.get_text(strip=True) if desc else None


def export(products: list[Product], out: str) -> tuple[str, str]:
    df = pd.DataFrame(asdict(p) for p in products)
    df = df.drop_duplicates(subset="url").sort_values(["category", "title"])
    df = df.dropna(axis=1, how="all")  # drop detail columns when not fetched

    csv_path, xlsx_path = f"{out}.csv", f"{out}.xlsx"
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")  # utf-8-sig: opens cleanly in Excel

    summary = (df.groupby("category")
                 .agg(products=("title", "count"),
                      avg_price=("price_gbp", "mean"),
                      avg_rating=("rating", "mean"))
                 .round(2).sort_values("products", ascending=False).reset_index())

    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as xl:
        df.to_excel(xl, sheet_name="Products", index=False)
        summary.to_excel(xl, sheet_name="Summary", index=False)
        for ws in xl.book.worksheets:
            ws.freeze_panes = "A2"
            ws.auto_filter.ref = ws.dimensions
            for col in ws.columns:
                width = max(len(str(c.value or "")) for c in col[:200])
                ws.column_dimensions[col[0].column_letter].width = min(max(width + 2, 10), 60)
    return csv_path, xlsx_path


def main() -> None:
    ap = argparse.ArgumentParser(description="Scrape products into Excel/CSV.")
    ap.add_argument("--category", help="only this category (case-insensitive)")
    ap.add_argument("--max-pages", type=int, help="max listing pages per category")
    ap.add_argument("--details", action="store_true", help="also open each product page (slower)")
    ap.add_argument("--delay", type=float, default=0.3, help="seconds between requests")
    ap.add_argument("--out", default="products", help="output file name without extension")
    args = ap.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    scraper = Scraper(delay=args.delay, fetch_details=args.details)

    cats = scraper.categories()
    if args.category:
        cats = {k: v for k, v in cats.items() if k.lower() == args.category.lower()}
        if not cats:
            raise SystemExit(f"Unknown category: {args.category}")

    products: list[Product] = []
    for name, url in cats.items():
        try:
            products += scraper.scrape_category(name, url, args.max_pages)
        except requests.RequestException as e:
            log.warning("Skipped %s: %s", name, e)

    csv_path, xlsx_path = export(products, args.out)
    log.info("Done: %d products -> %s, %s", len(products), csv_path, xlsx_path)


if __name__ == "__main__":
    main()
