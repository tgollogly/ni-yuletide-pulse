-- REQ-005: Star schema for NI yuletide gift trends

CREATE TABLE IF NOT EXISTS dim_city (
    lgd_code VARCHAR PRIMARY KEY,
    city_name VARCHAR NOT NULL,
    color_hex VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_cohort (
    cohort VARCHAR PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS dim_gift (
    gift_slug VARCHAR PRIMARY KEY,
    gift_label VARCHAR NOT NULL,
    primary_cohort VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_source (
    source_key VARCHAR PRIMARY KEY,
    source_family VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_demographics (
    lgd_code VARCHAR NOT NULL,
    cohort VARCHAR NOT NULL,
    population_share DOUBLE,
    households_with_children_pct DOUBLE,
    source VARCHAR,
    PRIMARY KEY (lgd_code, cohort)
);

CREATE TABLE IF NOT EXISTS fact_trend_signal (
    lgd_code VARCHAR NOT NULL,
    gift_slug VARCHAR NOT NULL,
    source_key VARCHAR NOT NULL,
    signal_value DOUBLE NOT NULL,
    captured_at TIMESTAMP,
    PRIMARY KEY (lgd_code, gift_slug, source_key)
);

CREATE VIEW IF NOT EXISTS v_gift_city_signals AS
SELECT
    g.gift_slug,
    g.gift_label,
    c.lgd_code,
    c.city_name,
    c.color_hex,
    s.source_key,
    s.source_family,
    f.signal_value
FROM fact_trend_signal f
JOIN dim_gift g ON g.gift_slug = f.gift_slug
JOIN dim_city c ON c.lgd_code = f.lgd_code
JOIN dim_source s ON s.source_key = f.source_key;