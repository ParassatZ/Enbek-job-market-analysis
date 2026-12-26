"""Collect vacancies from enbek.kz.

Refactored version of the scraper that produced the December 2023 dataset.
It has not been run against the live site since then: check the selectors and
the site's terms of use before using it. The category is not collected, because
the page shows it without a label, so clean.py works with the 2023 file only.

Usage:  python src/scraper.py --pages 5 --out new_scrape.csv
"""
import argparse
import csv
import re
import time

from bs4 import BeautifulSoup

BASE = "https://enbek.kz"
LABELS = ["Тип занятости", "График работы", "Условия труда", "Стажировка", "Опыт работы",
          "Образование", "Рабочих мест", "Профессиональные навыки", "Регион"]
FIELDS = ["Ссылка", "Название работы", "Минимальная зарплата", "Максимальная зарплата",
          "Название компаний", *LABELS]


def parse_salary(text: str) -> tuple[int | None, int | None]:
    """'100 000 - 150 000 тг.' -> (100000, 150000);  '90 000 тг.' -> (90000, 90000)."""
    numbers = [int(re.sub(r"\D", "", n)) for n in re.findall(r"\d[\d\s]*", text)]
    if not numbers:
        return None, None
    return numbers[0], numbers[1] if len(numbers) > 1 else numbers[0]


def parse_links(html: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    links = (item.find("a", class_="stretched") for item in soup.find_all(class_="item-list"))
    return [BASE + a["href"] for a in links if a and a.get("href")]


def parse_vacancy(html: str, url: str) -> dict:
    """Read fields by their label, not by position, so a missing block shifts nothing."""
    soup = BeautifulSoup(html, "html.parser")
    row = dict.fromkeys(FIELDS)
    row["Ссылка"] = url

    title = soup.select_one("h4 strong")
    row["Название работы"] = title.get_text(" ", strip=True) if title else None
    price = soup.select_one("div.price")
    if price:
        low, high = parse_salary(price.get_text(" ", strip=True))
        row["Минимальная зарплата"], row["Максимальная зарплата"] = low, high
    company = soup.select_one("a[href*='/ru/search/vacancy?pou=']")
    row["Название компаний"] = company.get_text(" ", strip=True) if company else None

    for label in soup.select(".label"):
        name = label.get_text(" ", strip=True)
        value = label.find_next_sibling(["div", "span"])
        if name in LABELS and value:
            row[name] = value.get_text(" ", strip=True)
    return row


def main() -> None:
    from selenium import webdriver  # only needed for live scraping

    args = argparse.ArgumentParser()
    args.add_argument("--pages", type=int, default=1)
    args.add_argument("--out", default="new_scrape.csv")
    args = args.parse_args()

    driver = webdriver.Chrome()
    seen = set()
    try:
        with open(args.out, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()
            for page in range(1, args.pages + 1):
                driver.get(f"{BASE}/ru/search/vacancy?page={page}")
                for url in parse_links(driver.page_source):
                    if url in seen:
                        continue
                    seen.add(url)
                    driver.get(url)
                    writer.writerow(parse_vacancy(driver.page_source, url))
                    time.sleep(1)  # be polite to the server
                print(f"page {page}: {len(seen)} vacancies so far")
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
