# Beyond Participation: aggregate research data and analysis code

Version 1.0.0

This repository accompanies the article *Beyond Participation: Examining the Engagement–Achievement Gap in Gamified Mobile Learning*. The study is a retrospective mixed-methods reanalysis of a quasi-experimental implementation of gamified mobile learning in a first-year information and communication technologies course.

The repository contains the aggregate statistical results reported in the article, the qualitative codebook and classification counts, the analysis code, and documentation. It does not contain participant-level data.

## Contents

| Path | Description |
| --- | --- |
| `data/` | Aggregate results as CSV files: descriptive statistics, model estimates, sensitivity analyses, class-level summaries, item diagnostics, weekly participation rates and qualitative counts |
| `Research_Data_Aggregate_Results.xlsx` | The same aggregate results in a single workbook, with the data dictionary |
| `documentation/data_dictionary.csv` | Definitions of all files and columns in `data/` |
| `documentation/provenance.md` | How the released files were derived and what was excluded |
| `documentation/restricted_inputs.md` | Structure of the participant-level analytical files required by the model script (not included) |
| `analysis/check_public.py` | Checks the internal arithmetic of the released aggregates |
| `analysis/reanalyse_restricted.py` | Model code used for the reported analyses; runs only on the participant-level files, which are not included |
| `SHA256SUMS.txt` | Checksums for all released files |

## Samples

Results are reported for three record-linkage specifications, identified by the `sample` column:

- `strict`: primary analytical samples (behavioural engagement n = 107; achievement n = 77; motivation n = 80; common sample n = 69)
- `legacy`: earlier matched sample, reported as a sensitivity analysis
- `relaxed`: alternative linkage with relaxed matching of Turkish characters, reported as a sensitivity analysis

The focus group summary is based on 18 participants from the gamified condition.

## Checking the aggregate results

Requires Python 3.13.5.

```sh
python -m pip install -r requirements.txt
python analysis/check_public.py
```

The script recomputes the participation totals, adjusted contrasts, R² increments, F and Wald p-values, the Holm adjustment and the qualitative counts from the released files, and reports whether they are internally consistent. It does not refit the models.

## Re-running the models

`analysis/reanalyse_restricted.py` reproduces the reported models from the participant-level analytical files described in `documentation/restricted_inputs.md`:

```sh
python analysis/reanalyse_restricted.py --students students.csv --participation participation.csv --out results
```

These files are not part of this repository and must not be committed to a public repository.

## Data access

Participant-level records, original assessment files and interview transcripts are not shared. Participants consented to the research use of their data, not to public release of individual records. Researchers who wish to verify the analyses may contact the author; any access to participant-level data depends on the applicable consent and institutional conditions.

## Limitations

The study is retrospective. Instructional condition was confounded with academic programme and learning platform, and each condition comprised two intact classes. Model uncertainty does not account for class-level dependence. Sensitivity analyses are exploratory and their p-values are not adjusted for multiple comparisons. See the article for details.

## Citation

Please cite the article and this repository. Citation metadata are provided in `CITATION.cff`.

## Licence

- Code (`analysis/`): MIT License, see `LICENSE`
- Data and documentation: Creative Commons Attribution 4.0 International (CC BY 4.0), see `DATA_LICENSE`

## Contact

Doğan Aydın, Istanbul University-Cerrahpaşa
ORCID: [0000-0001-6241-8187](https://orcid.org/0000-0001-6241-8187)
