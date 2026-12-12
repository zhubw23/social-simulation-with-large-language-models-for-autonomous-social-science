# File and field guide

## Joining the files

Use `endnote_id` for one library entry and `screening_row` for its position in the screening worksheet. Never join by title. A row number includes the original header as row 1. A publication may have been retrieved from several sources.

| File | Rows | Role |
| --- | ---: | --- |
| [search.csv](data/search.csv) | 3 | Reported hits, saved exports, EndNote counts and search dates, in UTC+8. |
| [library.csv](data/library.csv) | 7,772 | One row per library entry. The database, export batch and position identify a saved source record. IDs 7512 and 7564 share a Web of Science source record. |
| [model_labels.csv](data/model_labels.csv) | 6,501 | Original GLM and GPT label columns aligned by worksheet row. Exclude the five lines with a value in `continuation_of` to obtain 6,496 records. |
| [human_screening.csv](data/human_screening.csv) | 608 | Original decision codes for the records flagged by both models, with the resulting retention flag. |
| [retrieval.csv](data/retrieval.csv) | 205 | Retrieval route, original flags, the current classification decision and the primary reason for each of the 70 exclusions. |
| [classification.csv](data/classification.csv) | 135 | One record per classified publication. Filter `in_table1` to Yes for the 113 entries linked to Table 1. |
| [table1.csv](data/table1.csv) | 36 | The six fields of the synthesis table with a row number added. A comma separates the citation keys within the last field. |

## Decisions and missing values

- **Library.** A removed record has no screening row. The DOI field contains the identifier when available in a recognisable DOI format in the archived export. Missing values have not been guessed. Some publications have no DOI in these files.
- **Models.** A value of 1 is a positive label. GPT returned no recorded label for 292 records without abstracts. Blanks remain blank. The historical GLM script also coded failed calls as 0. An individual zero cannot always be attributed to a particular cause. Only two positive labels triggered human review.
- **Human decisions.** Screener A handled the first 304 records in intersection order. In BD, 1 means retain, 0 means exclude and 2 means a preliminary pass followed by exclusion. For screener B, BD holds the preliminary code, with −1 marking duplicates. Only BF = 1 counts as final retention for B. A blank BF has no recorded final code. Routine decisions were coded without individual written reasons.
- **Retrieval.** A blank register row indicates a separately handled record. For screener A, the download codes are 1 for the shared register, 0 for exclusion after viewing the full text, 无全文 for unavailable full text and 非英文 for a non-English publication. An assessment number is present for 181 of the 190 registered records. The primary reason is a retrospective grouping of the recorded notes and author clarifications. Where the original record did not specify a criterion, the reason remains general. A blank reason identifies a classified publication.
- **History.** The fields `original_register_retained` and `originally_in_table1` preserve the previous counts, 134 and 112. Use `classified` and `in_table1` for the revised counts, 135 and 113. The prior labels for row 2904 reflect separate pilot coding. The review also maps related applications such as decision support and safety evaluation. Inclusion in Table 1 does not imply that a publication directly tests human simulation accuracy.

## Source files and code

The [sources](sources/) folder includes the search methods, three query files, the Chinese screening prompt and an English translation. The field-qualified expressions document the search settings. The original query histories were not preserved in full. The coding form is the historical template with personal document properties removed.

The two screening scripts are the review copies. They preserve the prompt and model settings and read the first 52 columns of a separately prepared `Screening_records.xlsx`. The title is in D and the abstract in AM. The original GLM input workbook was not available separately. The corresponding text fields were checked against the GLM output. The public analysis uses the archived labels and does not require these scripts. A live run needs authorised inputs, endpoints and credentials and may incur charges.

The LaTeX fragment [table1.tex](sources/table1.tex) is copied directly from the revised manuscript and uses its macros. To compile the fragment, use the macros from the manuscript. The CSV preserves the synthesis text without LaTeX formatting. The public plotting script reads the publication assignments from CSV.

The [source manifest](sources/source_manifest.csv) identifies the seven saved database exports and the two original model outputs by filename, size and SHA-256. The separate `SHA256.txt` covers the public files as distributed. Regenerating the figure with different fonts or library versions may change its checksum.
