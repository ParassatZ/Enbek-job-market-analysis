"""Clean the raw enbek.kz scrape and load it into SQLite.

Run from the repository root:  python src/clean.py
"""
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"

COLUMNS = {
    "Ссылка": "url",
    "Название работы": "title",
    "Должность": "position",
    "Категория": "category_ru",
    "Минимальная зарплата": "salary_min",
    "Максимальная зарплата": "salary_max",
    "Вакансия опубликована": "published_raw",
    "Название компаний": "company",
    "Тип занятости": "employment_type",
    "График работы": "schedule",
    "Опыт работы": "experience_raw",
    "Образование": "education_ru",
    "Рабочих мест": "openings",
    "Регион": "region_raw",
    "Профессиональные навыки": "skills",
}

CATEGORIES = {
    "Образование и воспитание": "Education",
    "Медицина и фармацевтика": "Healthcare",
    "Профессии без квалификации": "Unskilled work",
    "Производство": "Manufacturing",
    "Транспорт и логистика": "Transport & logistics",
    "Финансы и бухучет": "Finance & accounting",
    "Торговля и складирование": "Retail & warehousing",
    "HR и секретариат": "HR & office admin",
    "Энергетика": "Energy",
    "Строительство и архитектура": "Construction",
    "ЖКХ и благоустройство": "Utilities & housing",
    "Культура и спорт": "Culture & sport",
    "Проживание и питание": "Hotels & food",
    "Госслужба": "Civil service",
    "Индивидуальные услуги и сервис": "Personal services",
    "IT и телекоммуникации": "IT & telecom",
    "Сельское хозяйство": "Agriculture",
    "Безопасность и ЧС": "Security & emergency",
    "Руководители": "Management",
    "Нефть, газ, добыча ресурсов": "Oil, gas & mining",
    "Социальное обслуживание": "Social services",
    "Наука и консалтинг": "Science & consulting",
    "Маркетинг и СМИ": "Marketing & media",
    "Юриспруденция": "Legal",
    "Туризм": "Tourism",
}

REGIONS = {
    "Карагандинская": "Karaganda", "Алматы": "Almaty city", "Костанайская": "Kostanay",
    "Восточно-Казахстанская": "East Kazakhstan", "Павлодарская": "Pavlodar",
    "Астана": "Astana city", "Западно-Казахстанская": "West Kazakhstan",
    "Атырауская": "Atyrau", "Атырау": "Atyrau", "Акмолинская": "Akmola",
    "Алматинская": "Almaty region", "Актюбинская": "Aktobe",
    "Северо-Казахстанская": "North Kazakhstan", "Туркестанская": "Turkistan",
    "Абай": "Abai", "Жамбылская": "Zhambyl", "Шымкент": "Shymkent city",
    "Мангистауская": "Mangystau", "Жетісу": "Zhetisu", "Ұлытау": "Ulytau",
    "Кызылординская": "Kyzylorda",
}

EDUCATION = {
    "высшее": "Higher",
    "послевузовское": "Postgraduate",
    "техническое и профессиональное": "Vocational",
    "послесреднее": "Post-secondary",
}


def region_key(value: pd.Series) -> pd.Series:
    """'г.Астана, район ...' -> 'Астана';  'Область Абай, ...' -> 'Абай'."""
    return (
        value.str.split(",").str[0]
        .str.replace(r"^(?:[га]\.\s*)+", "", regex=True)
        .str.replace(r"\s*[Оо]бласть\s*", "", regex=True)
        .str.strip()
    )


def clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    log = {"raw rows": len(raw)}
    df = raw[list(COLUMNS)].rename(columns=COLUMNS)

    # 1. Pages that failed to load have a URL but no title.
    df = df.dropna(subset=["title"])
    log["after removing empty pages"] = len(df)

    # 2. The sessions overlap, so the same vacancy can appear twice.
    df = df.drop_duplicates("url").copy()
    log["after removing duplicate vacancies"] = len(df)

    # 3. When a page had no 'position' block, the scraper shifted by one element:
    #    the real category landed in 'position'. Move it back.
    shifted = ~df["category_ru"].isin(CATEGORIES)
    log["rows with a shifted category"] = int(shifted.sum())
    df.loc[shifted, "category_ru"] = df.loc[shifted, "position"]
    df["category"] = df["category_ru"].map(CATEGORIES)
    log["category still unknown"] = int(df["category"].isna().sum())

    # 4. One spelling per region.
    df["region"] = region_key(df["region_raw"]).map(REGIONS)

    # 5. Experience in years. Missing stays missing: it is not the same as zero.
    df["experience_years"] = (
        df["experience_raw"].replace("Опыт не требуется", "0 лет")
        .str.extract(r"(\d+)")[0].astype(float)
    )
    df.loc[df["experience_years"] > 20, "experience_years"] = None

    # 6. Education, dates, salary midpoint.
    df["education"] = df["education_ru"].map(EDUCATION).fillna("School or other")
    df.loc[df["education_ru"].isna(), "education"] = None
    df["published"] = pd.to_datetime(
        df["published_raw"].str.extract(r"(\d{2}\.\d{2}\.\d{4})")[0], format="%d.%m.%Y"
    ).dt.strftime("%Y-%m-%d")
    df["salary_mid"] = (df["salary_min"] + df["salary_max"]) / 2
    df["openings"] = df["openings"].astype(int)

    columns = ["url", "title", "category", "region", "company", "salary_min", "salary_max",
               "salary_mid", "experience_years", "education", "employment_type", "schedule",
               "openings", "published", "skills"]
    return df[columns].reset_index(drop=True), log


def main() -> None:
    raw = pd.read_csv(RAW / "enbek_2023_raw.csv.gz")
    vacancies, log = clean(raw)
    for step, value in log.items():
        print(f"{step:<38}{value:>8,}")

    wages = pd.read_csv(RAW / "official_wages_q1_2023.csv")
    wages["region"] = region_key(wages["region_ru"]).map(REGIONS)
    wages = wages.dropna(subset=["region"])[["region", "avg_wage_kzt"]]

    vacancies.to_csv(ROOT / "data" / "vacancies_clean.csv", index=False)
    with sqlite3.connect(ROOT / "data" / "jobs.db") as con:
        vacancies.to_sql("vacancies", con, if_exists="replace", index=False)
        wages.to_sql("official_wages", con, if_exists="replace", index=False)
    print(f"\nSaved {len(vacancies):,} vacancies and {len(wages)} regions to data/jobs.db")


if __name__ == "__main__":
    main()
