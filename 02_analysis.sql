-- Import the three QC CSV files before running this script.
SELECT COUNT(*) AS rows, COUNT(DISTINCT sk_id_curr) AS unique_ids,
       COUNT(*) FILTER (WHERE target = 1) AS positive_labels,
       COUNT(*) FILTER (WHERE amt_annuity IS NULL) AS missing_annuity
FROM public.application_train_qc;

SELECT COUNT(*) AS rows, COUNT(DISTINCT sk_id_prev) AS unique_previous_ids,
       COUNT(DISTINCT sk_id_curr) AS unique_current_ids,
       COUNT(*) FILTER (WHERE name_contract_status = 'Refused') AS refused_rows
FROM public.previous_application_qc;

SELECT COUNT(*) AS rows, COUNT(DISTINCT sk_id_bureau) AS unique_bureau_ids,
       COUNT(DISTINCT sk_id_curr) AS unique_current_ids
FROM public.bureau_qc;

CREATE OR REPLACE VIEW public.application_risk_base AS
WITH previous_summary AS (
    SELECT sk_id_curr, COUNT(*) AS previous_application_count,
           COUNT(*) FILTER (WHERE name_contract_status = 'Refused') AS previous_refused_count
    FROM public.previous_application_qc
    GROUP BY sk_id_curr
), bureau_summary AS (
    SELECT sk_id_curr, COUNT(*) AS bureau_record_count
    FROM public.bureau_qc
    GROUP BY sk_id_curr
)
SELECT a.*, p.previous_application_count, p.previous_refused_count, b.bureau_record_count
FROM public.application_train_qc AS a
LEFT JOIN previous_summary AS p USING (sk_id_curr)
LEFT JOIN bureau_summary AS b USING (sk_id_curr);

SELECT COUNT(*) AS rows, COUNT(DISTINCT sk_id_curr) AS unique_application_ids,
       COUNT(*) FILTER (WHERE target = 1) AS target_1,
       COUNT(previous_application_count) AS matched_previous,
       COUNT(bureau_record_count) AS matched_bureau
FROM public.application_risk_base;

CREATE OR REPLACE VIEW public.application_risk_groups AS
SELECT target,
       CASE
           WHEN amt_annuity IS NULL OR amt_annuity <= 0
             OR amt_income_total IS NULL OR amt_income_total <= 0 THEN 5
           WHEN amt_annuity * 10 < amt_income_total THEN 1
           WHEN amt_annuity * 5 < amt_income_total THEN 2
           WHEN amt_annuity * 10 < amt_income_total * 3 THEN 3
           ELSE 4
       END AS band_order,
       CASE
           WHEN previous_refused_count IS NULL THEN '未匹配到历史申请'
           WHEN previous_refused_count = 0 THEN '有历史申请、无拒绝记录'
           ELSE '有历史拒绝记录'
       END AS history_group
FROM public.application_risk_base;

SELECT COUNT(*) AS application_count,
       COUNT(*) FILTER (WHERE target = 1) AS payment_difficulty_count,
       AVG(target) AS payment_difficulty_rate
FROM public.application_risk_base;

SELECT history_group, COUNT(*) AS application_count,
       COUNT(*) FILTER (WHERE target = 1) AS payment_difficulty_count,
       AVG(target) AS payment_difficulty_rate
FROM public.application_risk_groups
GROUP BY history_group
ORDER BY payment_difficulty_rate DESC;

SELECT band_order,
       CASE band_order
           WHEN 1 THEN '<10%'
           WHEN 2 THEN '10%–<20%'
           WHEN 3 THEN '20%–<30%'
           WHEN 4 THEN '≥30%'
           ELSE '缺失或无效'
       END AS annuity_income_group,
       COUNT(*) AS application_count,
       COUNT(*) FILTER (WHERE target = 1) AS payment_difficulty_count,
       AVG(target) AS payment_difficulty_rate
FROM public.application_risk_groups
GROUP BY band_order
ORDER BY band_order;

SELECT band_order,
       CASE band_order
           WHEN 1 THEN '<10%'
           WHEN 2 THEN '10%–<20%'
           WHEN 3 THEN '20%–<30%'
           WHEN 4 THEN '≥30%'
       END AS annuity_income_group,
       history_group, COUNT(*) AS application_count,
       COUNT(*) FILTER (WHERE target = 1) AS payment_difficulty_count,
       AVG(target) AS payment_difficulty_rate
FROM public.application_risk_groups
WHERE band_order <= 4 AND history_group <> '未匹配到历史申请'
GROUP BY band_order, history_group
ORDER BY band_order, history_group;
