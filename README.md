# Kazakhstan job market analysis (enbek.kz)

What do 22,472 vacancies from Kazakhstan's state job portal say about pay, regions and experience?

**Tools:** Python (pandas, matplotlib, scikit-learn), SQL (SQLite: CTEs, window functions, joins)
**Data:** vacancies scraped in December 2023, plus official regional wages for Q1 2023

## Main findings

1. **The portal misses the high-paying jobs in resource regions.** Atyrau has the highest official wage in the country, but vacancies on the portal advertise only 24% of it on average. In Mangystau it is 29%, in Ulytau 32%, and in the other 17 regions 45–64%.
2. **Experience pays, but less than it first seems.** Vacancies asking for 3+ years offer 64% more than those asking for none. Compared inside the same category, the typical difference is 41%. It ranges from +120% in construction to -6% in healthcare.
3. **Half of the vacancies need no experience** (51%), and 19% start at the 2023 minimum wage of 70,000 KZT.
4. **Three categories make up 45% of vacancies:** education, unskilled work and healthcare.

![Advertised salary as a share of the official wage](images/regions_gap.png)

![Median salary with and without experience](images/experience.png)

## Cleaning decisions

| Problem in the raw data | Rows | What I did |
| --- | --- | --- |
| Pages that did not load | 2,498 | Removed |
| Same vacancy scraped twice | 123 | Kept one per link |
| Category shifted into the wrong column by the scraper | 2,592 | Restored 2,192; 400 stay unknown |
| One city written in several ways ("г.Астана", "г. Астана") | 333+ | Mapped to one name |
| Experience not stated (almost all civil service) | 306 | Left empty instead of counting as zero |
| Phones, emails and names of individual entrepreneurs | - | Masked before publishing |

## Can a model guess the category?

I also trained a model that reads the skills text and suggests one of 25 categories.

| Model | Accuracy | Macro F1 |
| --- | --- | --- |
| Baseline (always the largest category) | 0.218 | 0.014 |
| Logistic regression | 0.778 | 0.671 |
| **Linear SVM** | **0.789** | **0.674** |
| Random forest | 0.762 | 0.657 |

Many vacancies share identical skills text, so I split by text: no text appears in both train and test. The model can suggest a category to a person, but it is weak on small and overlapping categories such as personal services.

## Run it

```bash
pip install -r requirements.txt
python src/clean.py          # creates data/jobs.db and data/vacancies_clean.csv
jupyter notebook notebooks/
```

| Path | Contents |
| --- | --- |
| `src/clean.py` | Cleaning and loading into SQLite |
| `sql/queries.sql` | All SQL queries |
| `notebooks/01_market_analysis.ipynb` | Main analysis and charts |
| `notebooks/02_category_model.ipynb` | Category model |
| `src/scraper.py` | Refactored scraper, not run on the live site since 2023 |

## Limits

- One month and one portal, so no trends. Only 1.7% of the vacancies are in IT.
- Advertised salaries are not actual pay. Official wages cover people already employed and exclude small businesses.
- About 4% of the rows are identical reposts. Removing them does not change the overall median.

## Background

The data was collected in December 2023 for a university team project. In December 2026 I rebuilt the project: new cleaning, SQL analysis, research questions and model evaluation.

**Author:** Parassat Zhumabayev · [GitHub](https://github.com/ParassatZ) · [LinkedIn](https://www.linkedin.com/in/parassat-zhumabayev-4209992b1/)

Official wages: Bureau of National Statistics of Kazakhstan, average monthly nominal wage, Q1 2023.
