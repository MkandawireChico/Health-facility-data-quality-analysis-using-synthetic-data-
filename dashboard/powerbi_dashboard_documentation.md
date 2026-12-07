# Power BI Dashboard — Implementation Documentation

**Status: report layout built; data refresh and visual correction pending.** The PBIX contains four pages: Data Quality Overview, Facility Performance, Source Consistency, and Programme Monitoring. The current imported snapshot and screenshots are outdated and must not be presented as the current results.

This documentation describes the report's data model, measures and design. The current Power BI input is `data/processed/health_facility_data_processed.csv`, rebuilt through the shared assessment pipeline.

The report uses generated case-study records for demonstration and method testing. The records do not represent actual patient, facility or Ministry of Health reporting.

---

## 1. Data source

Import `data/processed/health_facility_data_processed.csv`. Rebuild this file from the committed raw source CSV with `python scripts/rebuild_processed_dataset.py` before refreshing the Power BI report. The rebuild uses the shared `src/reporting.py` assessment pipeline. The processed file contains:
- `Calculated_Completeness` (0-1 scale, based on actual field presence)
- `Calculated_Timeliness` ("On Time" or "Late", based on reporting dates)
- `Consistency_Flag` ("Consistent", "Review Required", or "Unknown Sources", using a 20% relative AND 5-unit absolute threshold)
- `Outlier_Flag` (boolean, using IQR method grouped by indicator)
- `Reported_Value_Missing` (boolean, derived from whether `Reported_Value` is missing)
- Source comparison fields: `Source_Max`, `Source_Min`, `Source_Discrepancy`, `Source_Discrepancy_Pct`
- `Month` (period field for time-based analysis)

### Verified baseline for the 960-row case-study dataset

After rebuilding the processed CSV, the expected unfiltered baseline is: 99.5% calculated field completeness; 80.8% on-time reporting (776/960); 93.3% source consistency (896/960); 64 source reviews; 28 missing reported values; 184 late reports; 14 IQR outliers; and 271 distinct records with at least one primary quality issue (28.2%). Issue categories overlap, so their counts must not be added to obtain the distinct-record total. These are case-study results, not real facility or Ministry of Health findings.

### Refreshing the report

The `.pbix` file stores its own imported data snapshot. Updating the processed CSV does not automatically update an already-saved Power BI report. The checked-in screenshots currently show 87% completeness, 81% timely reporting, 64% source consistency and 537 records requiring review. These values conflict with the verified Python baseline above. The Source Consistency page also contains an old callout describing a 10% threshold. Do not publish the current PBIX or screenshots as current results.

In Power BI Desktop, complete this sequence:
1. Open the PBIX and confirm its source points to `data/processed/health_facility_data_processed.csv`.
2. Refresh the imported data.
3. Replace the Timely Reporting % and Source Consistency % measures with the DAX definitions in Section 3. These denominators exclude records with unknown status.
4. Update the Records Requiring Review card to count rows where `Primary_Issue` is not `No Major Issue`.
5. Replace the Source Consistency page's old 10% callout with the current hybrid rule: for positive source minima, flag only when relative discrepancy exceeds 20% AND absolute discrepancy exceeds 5 units; when the minimum is zero, apply the 5-unit absolute tolerance.
6. Confirm the unfiltered KPI cards against the baseline above: 99.5% completeness, 80.8% on-time reporting, 93.3% source consistency, 271 records requiring review, 28 missing values, 184 late reports, 64 source reviews and 14 outliers.
7. Save the PBIX and export fresh screenshots of all four pages, replacing the old PNG files in `dashboard/`.

## 2. Data model

A single flat table is sufficient for this dataset's size and structure — one row per Facility x Month x Programme x Indicator. Add a **Calendar** date table related to `Month`, marked as a Date Table, so month-over-month and trend visuals use proper time intelligence rather than the raw text/date column directly.

```
Calendar (date dimension) ---1:*--- health_facility_data_processed (fact/flat table)
```

## 3. Measures (DAX)

Only measures the dataset actually supports:

```dax
Overall Completeness = AVERAGE(health_facility_data_processed[Calculated_Completeness])

Timely Reporting % = 
    DIVIDE(
        CALCULATE(COUNTROWS(health_facility_data_processed), health_facility_data_processed[Calculated_Timeliness] = "On Time"),
        CALCULATE(
            COUNTROWS(health_facility_data_processed),
            health_facility_data_processed[Calculated_Timeliness] IN {"On Time", "Late"}
        )
    )

Source Consistency % = 
    DIVIDE(
        CALCULATE(COUNTROWS(health_facility_data_processed), health_facility_data_processed[Consistency_Flag] = "Consistent"),
        CALCULATE(
            COUNTROWS(health_facility_data_processed),
            health_facility_data_processed[Consistency_Flag] IN {"Consistent", "Review Required"}
        )
    )

Missing Reports = CALCULATE(COUNTROWS(health_facility_data_processed), health_facility_data_processed[Reported_Value_Missing] = TRUE)

Late Reports = CALCULATE(COUNTROWS(health_facility_data_processed), health_facility_data_processed[Calculated_Timeliness] = "Late")

Outlier Count = CALCULATE(COUNTROWS(health_facility_data_processed), health_facility_data_processed[Outlier_Flag] = TRUE)

Records Requiring Review =
    CALCULATE(
        COUNTROWS(health_facility_data_processed),
        health_facility_data_processed[Primary_Issue] <> "No Major Issue"
    )
```

**Why `DIVIDE()` instead of `/`:** returns `BLANK()` rather than erroring when a filter/slicer selection produces a zero-row context (e.g. a facility/month combination with no records).

## 4. Facility risk table (calculated in Power Query or DAX)

The per-facility `Risk_Score` calculated in Section 10 of the notebook uses rate-based metrics (normalized by reporting volume) rather than raw counts. The summary includes:
- `Missing_Rate` (proportion of records with missing values)
- `Inconsistent_Rate` (proportion flagged as inconsistent)
- `Late_Rate` (proportion submitted late)
- `Outlier_Rate` (proportion flagged as outliers)
- `Avg_Completeness` (average calculated completeness)
- `Risk_Score` (0-100 scale, weighted sum of the five dimensions)

Build this as either:
- a **Power Query summarized table**, replicating the notebook's `groupby().agg()`, or
- a **DAX summarize table** using `SUMMARIZE`/`ADDCOLUMNS` over the fact table.

This table drives Page 2 (Facility Performance) and the risk ranking visual.

## 5. Pages

### Page 1 — Data Quality Overview

KPI cards: `[Overall Completeness]`, `[Timely Reporting %]`, `[Source Consistency %]`, `[Missing Reports]`, `[Late Reports]`, `[Outlier Count]`.

Visuals:
- Data-quality issue trend by month (line chart, showing rates of missing, late, inconsistent, and outlier records over `Month`)
- Completeness by facility (bar chart using `Calculated_Completeness`)
- Issue breakdown by type (bar/donut chart showing counts of missing, late, inconsistent, outlier records)
- Completeness by programme (bar chart using `Calculated_Completeness`)

Slicers: Month, Facility, Programme, Indicator, Data_Source.

### Page 2 — Facility Performance

Selecting a facility (via slicer or a facility-list visual) filters:
- Risk score, completeness rate, timeliness rate, inconsistency rate, outlier rate (cards from facility risk table)
- Monthly completeness/timeliness trend for the selected facility (line chart using rates)
- A detail table: Programme, Indicator, Month, Reported_Value, Target_Value, Calculated_Completeness, Calculated_Timeliness, Consistency_Flag, Outlier_Flag — this is the actual follow-up worklist an M&E Officer would use.

### Page 3 — Source Consistency

The strongest page, since source reconciliation is the core data-quality question here:
- Average `Source_Discrepancy_Pct` by facility (bar)
- Inconsistent records count by facility and by programme (bar)
- Monthly inconsistency rate trend (line chart using rates)
- Scatter: `Source_Min` vs `Source_Max` per record, colored by `Consistency_Flag`, to visually show how far apart the three systems land

### Page 4 — Programme Monitoring

- Reported value vs. target, over time, filterable by Programme and Indicator (line/combo chart)
- Small multiples or a matrix for HIV / TB / Maternal Health / Child Health / Outpatient side by side

## 6. An honest caveat worth building into Page 3 directly

The notebook initially found that using a simple 10% discrepancy threshold flagged a large majority of records as inconsistent due to natural random variation between the three independent sources. This was particularly problematic for low-volume indicators where small absolute differences resulted in large percentage swings.

**The production rule flags a record when the relative difference exceeds 20% AND the absolute difference exceeds 5 units** (when the minimum source value is zero, the 5-unit absolute threshold is used). The 10% relative-only baseline is retained separately for comparison. This dual threshold approach:
- Reduces false positives for high-volume indicators (where 20% is meaningful)
- Reduces false positives for low-volume indicators (where 5 absolute units is a meaningful threshold)
- Better reflects operational M&E practice where thresholds are often volume-adjusted

**This is worth a callout box directly on Page 3**, because it explains why the current consistency rate is more usable than a simple 10% threshold would be. Users should understand that the threshold choice significantly affects what gets flagged for review.

## 7. Build order

1. Import data, build the Calendar table, build the Facility Risk summary table
2. Write the core measures (Section 3)
3. Build Page 1's KPI cards, checking each against the Python notebook's printed summary numbers
4. Build Pages 2–4 one visual at a time, sense-checking against the notebook
5. Add the Page 3 threshold-sensitivity callout (Section 6) — don't skip this; it's the difference between a dashboard that looks complete and one that's actually trustworthy
6. Add slicers last
7. Screenshot into `visuals/` and link from the main README
