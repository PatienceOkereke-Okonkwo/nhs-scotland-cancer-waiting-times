# NHS Scotland Cancer Waiting Times Analysis

![tests](https://github.com/YOUR-GITHUB-USERNAME/nhs-scotland-cancer-waiting-times/actions/workflows/tests.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.11-blue)
![License](https://img.shields.io/badge/License-MIT-green)

A Python pipeline that measures how well each NHS Scotland Health Board meets the
national cancer treatment standards, by quarter and by cancer type.

This project builds on my MSc Business Analytics dissertation at Robert Gordon
University, where I analysed Public Health Scotland data on cancer waiting times
(43,722 records) and cancer mortality (20,577 records). It turns that one-off
analysis into a repeatable, tested pipeline that anyone can run.

## The question

Scotland has two cancer waiting-time standards. The target for both is that **95% of
patients** are treated within the time limit:

| Standard | Measures |
|---|---|
| **31-day** | From the decision to treat to the first treatment |
| **62-day** | From urgent suspicion of cancer referral to the first treatment |

Which boards and cancer types fall short, and is performance getting better or worse?

## What the pipeline does

1. **Downloads** the Cancer Waiting Times dataset from the
   [Public Health Scotland open data portal](https://www.opendata.nhs.scot) using its CKAN API.
2. **Cleans** it: finds the right columns, keeps the 14 Health Boards, removes
   "all cancer" total rows, and turns monthly or quarterly dates into quarters.
3. **Measures** the % of patients treated within target. Counts are added up *before*
   dividing, so a small board's percentage does not count as much as a large board's.
4. **Produces** CSV tables and charts in `outputs/`.

## Example output

> The charts below were made with the **synthetic sample** included in this repo (so the
> project runs without internet access). Run `python src/fetch_data.py` first to use the
> real Public Health Scotland data.

| National trend | By Health Board (62-day) |
|---|---|
| ![trend](outputs/national_trend.png) | ![heatmap](outputs/board_heatmap_62day.png) |

![cancer types](outputs/cancer_types_62day.png)

## How to run

```bash
git clone https://github.com/YOUR-GITHUB-USERNAME/nhs-scotland-cancer-waiting-times.git
cd nhs-scotland-cancer-waiting-times
pip install -r requirements.txt

python src/fetch_data.py        # download real PHS data into data/raw/
python src/analysis.py          # analyse it (uses data/raw/ if present)

# or, offline:
python src/make_sample_data.py
python src/analysis.py --sample

pytest                          # run the tests
```

## Project structure

```
src/
  boards.py            Health Board codes and the 95% target
  fetch_data.py        download from the PHS open data API
  make_sample_data.py  synthetic data in the same shape as the PHS data
  analysis.py          cleaning, metrics and charts
tests/                 unit tests (run automatically on every push)
outputs/               tables and charts
```

## Limitations

- Board-level counts show *where* the system is under pressure. They cannot show
  how waiting affects an individual patient's survival. That needs linked
  patient-level data (see my
  [cancer-survival-analysis](https://github.com/YOUR-GITHUB-USERNAME/cancer-survival-analysis) project).
- Small boards (Orkney, Shetland, Western Isles) have few patients, so their
  percentages move a lot from quarter to quarter.

## Data and licence

Real data: Public Health Scotland, released under the
[Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
Code: MIT licence.

## Author

**Patience Okereke-Okonkwo**, MSc Business Analytics (Robert Gordon University)
