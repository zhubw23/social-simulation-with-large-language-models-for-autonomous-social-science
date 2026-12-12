# Social simulation with large language models for autonomous social science

## Authors

Bowen Zhu, Yikai Xu, Hexi Wang, Yujia Zhou, Qingyao Ai, and Yiqun Liu.

Bowen Zhu and Yikai Xu contributed equally to this work. Yujia Zhou, Qingyao Ai, and Yiqun Liu are the corresponding authors.

## Data availability

This repository contains the search strategies, record identifiers, screening decisions, exclusion categories and publication classifications used to construct Table 1 and Figure 2. It includes the authors’ screening scripts, the original prompt, a coding form, the source of Table 1 and code to verify the counts and redraw Figure 2.

The review classifies **135 publications in 16 domains**. Table 1 and Figure 2 cover **113 publications in the six largest domains**, grouped into **36 research directions**. The other 22 publications remain in the classification file. Additional references used to update the narrative, including work published in 2026, had no separate prespecified search and do not enter these counts.

## Reproduce the results

Download or clone the entire repository. Run these commands from its root. The first command needs only Python 3.9 or later. It uses the recorded decisions and requires no network connection, database subscription or model credentials.

```sh
python code/verify.py
```

The script checks the links between records, recomputes both screening stages and the six largest domains, then checks every citation key against the source of Table 1. It writes four CSV files to [generated](generated/), covering the screening flow, exclusions, domain counts and research directions.

To redraw Figure 2, install ReportLab once and run the plotting script. We tested the figure with Python 3.12 and ReportLab 4.4.9.

```sh
python -m pip install -r requirements.txt
python code/plot_figure2.py
```

The script writes [Figure 2](generated/figure2.pdf). It uses Arial when available in the Windows fonts directory or in `code/fonts/`. Otherwise it uses Helvetica. Font substitution can affect line breaks. It does not change the counts.

## How records reached Table 1

1. **Search and deduplication.** Scopus, Web of Science and PubMed returned 2,993, 4,238 and 541 results respectively. The seven saved exports contain 7,771 records. The first Web of Science export contained 999 of the 1,000 selected records for an unknown reason. Separately, one exported record appears twice in EndNote. EndNote retained 6,496 of 7,772 entries after removing 1,276. The historical decisions are recorded. The comparison fields were inferred retrospectively.
2. **Screening.** We sought behavioural studies comparing model and human outcomes on comparable tasks. GPT-5-mini flagged 749 records and GLM-4-32B-0414 flagged 1,020. Both flagged 608. Two reviewers each screened half, referring uncertain cases to the team. They retained 90 and 115 records, respectively.
3. **Retrieval and eligibility.** Of 205 records, 70 were excluded. The shared register contributed 134 publications from 190 records. Of 15 records handled separately, one pilot study, Park et al. (2024a), was confirmed eligible during revision. This brought the classified set to 135. The [exclusion counts](generated/exclusions.csv) give one primary reason per exclusion where several notes applied.
4. **Classification.** We ranked the 16 domains by publication count and included all publications in the six largest. Each included publication contributes once to its research direction in Figure 2b and once to its parent domain in Figure 2a. The counts measure coverage. They do not estimate agreement between models and humans.

| Domain | Publications in Table 1 |
| --- | ---: |
| Psychology | 42 |
| AI ethics | 18 |
| Sociology | 17 |
| Economics | 16 |
| Political science | 14 |
| Management | 6 |
| **Total** | **113** |

## What can be checked

Use the [file and field guide](DATA_DICTIONARY.md) to trace individual records. For example, screening row 2904 links the Park study to row 5 of Table 1. Its inclusion increased the displayed count from 112 to 113.

The public data preserve the recorded decisions. The historical coding form and the original table fragment are included in [sources](sources/). Bulk database exports and workbooks containing third-party abstracts, correspondence details and working notes are excluded from this public release. The [source manifest](sources/source_manifest.csv) gives checksums for matching locally held files. Readers can use the published search strategies and available DOIs to consult the sources through their own access. Database contents and live model responses can change. Repeating a search or model call may therefore yield different results.

Historical coding explored a possible meta-analysis. This review does not pool numerical outcomes. The plotted counts come from the publication assignments in Table 1.
