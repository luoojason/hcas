# Community factor hierarchy

`community_factors_hierarchy.csv` is a transcription of
**Community_Factors_YinghuiJia.xlsx**, supplied by **Prof. Lan Wang** (author of
the sheet per its file name: **Yinghui Jia**) and posted by Prof. Xun Shi in the
AIGIS Slack on 2026-12-10. Merged cells are filled down. 37 indicator rows, five
levels (`level0` broadest to `level4` indicator).

Prof. Shi's instruction: step 2 recommends factors from this sheet and may add
others, but follows the hierarchy. The higher the level, the stronger its
guidance; the lower the level, the more freedom the AI has.
`backend/factor_sheet.py` turns that into the step 2 prompt and the
"from factor sheet / AI-added" tags.

To update: replace the CSV, keeping the header and one name per cell. A name
should appear at one level only.
