-- REQ-006: validated_demand_score, >=2 source rule, demographic fit

CREATE OR REPLACE VIEW v_scored_gifts AS
WITH signal_stats AS (
    SELECT
        gift_slug,
        lgd_code,
        AVG(signal_value) AS mean_signal,
        STDDEV_POP(signal_value) AS std_signal,
        COUNT(DISTINCT source_key) AS source_count
    FROM fact_trend_signal
    GROUP BY gift_slug, lgd_code
),
demographic_fit AS (
    SELECT
        g.gift_slug,
        d.lgd_code,
        COALESCE(
            MAX(
                CASE
                    WHEN d.cohort = g.primary_cohort OR g.primary_cohort = 'all_ages' THEN d.population_share
                    ELSE d.population_share * 0.85
                END
            ),
            0.1
        ) AS cohort_fit
    FROM dim_gift g
    CROSS JOIN fact_demographics d
    GROUP BY g.gift_slug, d.lgd_code
),
joined AS (
    SELECT
        ss.gift_slug,
        ss.lgd_code,
        ss.mean_signal,
        ss.std_signal,
        ss.source_count,
        df.cohort_fit,
        CASE
            WHEN ss.std_signal > 0 THEN (ss.mean_signal - 0.5) / ss.std_signal
            ELSE ss.mean_signal - 0.5
        END AS z_component
    FROM signal_stats ss
    JOIN demographic_fit df ON df.gift_slug = ss.gift_slug AND df.lgd_code = ss.lgd_code
)
SELECT
    j.gift_slug,
    g.gift_label,
    j.lgd_code,
    c.city_name,
    c.color_hex,
    g.primary_cohort AS cohort,
    j.source_count,
    ROUND(LEAST(100, GREATEST(0, (j.mean_signal * 50 + j.cohort_fit * 30 + (j.z_component + 1) * 10))), 2)
        AS validated_demand_score,
    CASE
        WHEN j.source_count >= 2 THEN 'VALIDATED'
        ELSE 'EMERGING_UNVERIFIED'
    END AS validation_status,
    CASE
        WHEN j.source_count >= 3 AND j.mean_signal >= 0.55 THEN 'HIGH'
        WHEN j.source_count >= 2 THEN 'MEDIUM'
        ELSE 'LOW'
    END AS confidence_band
FROM joined j
JOIN dim_gift g ON g.gift_slug = j.gift_slug
JOIN dim_city c ON c.lgd_code = j.lgd_code
ORDER BY validated_demand_score DESC;

CREATE OR REPLACE VIEW v_trending_gifts AS
SELECT * FROM v_scored_gifts
ORDER BY validated_demand_score DESC;