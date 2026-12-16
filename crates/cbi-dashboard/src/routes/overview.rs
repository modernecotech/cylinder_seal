//! Economic overview dashboard endpoint
use sqlx::Row;

use crate::state::AppState;
use axum::{extract::State, http::StatusCode, Json};
use serde::{Deserialize, Serialize};
use std::sync::Arc;

#[derive(Serialize, Deserialize)]
pub struct EconomicOverviewResponse {
    pub gdp_estimate_usd: Option<f64>,
    pub gdp_year: Option<i16>,
    pub m2_growth_pct: Option<f64>,
    pub m2_year: Option<i32>,
    pub inflation_rate_pct: Option<f64>,
    pub inflation_year: Option<i16>,
    pub active_users: i32,
    pub transaction_volume_7day_owc: i64,
    pub pending_compliance_items: i32,
    pub active_emergency_directives: i32,
    pub operational_projects_count: i32,
    pub total_project_employment: i32,
}

/// GET /api/overview
/// Returns KPI data for the economic command center dashboard
pub async fn overview_data(
    State(app_state): State<Arc<AppState>>,
) -> Result<Json<EconomicOverviewResponse>, StatusCode> {
    // GDP is stored in billions of IQD. Use that year's own conversion
    // and label each series independently because publication dates differ.
    let gdp: Option<(i16, f64)> = sqlx::query_as(
        "SELECT year, (gdp_nominal_iqd * 1000000000 / avg_exchange_rate)::float8
         FROM cbi_macro_indicators WHERE gdp_nominal_iqd IS NOT NULL AND avg_exchange_rate > 0
         ORDER BY year DESC LIMIT 1",
    )
    .fetch_optional(&app_state.db_pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;
    let inflation: Option<(i16, f64)> = sqlx::query_as(
        "SELECT year, inflation_pct::float8 FROM cbi_macro_indicators ORDER BY year DESC LIMIT 1",
    )
    .fetch_optional(&app_state.db_pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;
    // Compare reported December levels one year apart. Never label the
    // stock itself or a multi-year change as annual growth.
    let growth: Option<(i32, f64)> = sqlx::query_as(
        "WITH annual AS (
             SELECT right(period, 4)::int AS year, m2 FROM cbi_monetary_snapshots
             WHERE period ~ '^Dec [0-9]{4}$' AND m2 IS NOT NULL
         )
         SELECT a.year, ((a.m2 / b.m2 - 1) * 100)::float8
         FROM annual a JOIN annual b ON b.year = a.year - 1
         WHERE b.m2 > 0 ORDER BY a.year DESC LIMIT 1",
    )
    .fetch_optional(&app_state.db_pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;

    // Count active users (balance > 0)
    let user_row = sqlx::query(
        r#"
        SELECT COUNT(*) as active_count
        FROM users WHERE balance_owc > 0 AND kyc_tier != 'anonymous'
        "#,
    )
    .fetch_one(&app_state.db_pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;

    let active_users = user_row.get::<Option<i64>, _>("active_count").unwrap_or(0) as i32;

    // Sum 7-day transaction volume
    let tx_row = sqlx::query(
        r#"
        SELECT COALESCE(SUM((tx->>'amount_owc')::BIGINT), 0)::bigint as total_owc
        FROM ledger_entries
        CROSS JOIN LATERAL jsonb_array_elements(
            CASE WHEN jsonb_typeof(entry_data->'transactions') = 'array'
                 THEN entry_data->'transactions' ELSE jsonb_build_array(entry_data) END
        ) tx
        WHERE confirmed_at >= NOW() - INTERVAL '7 days'
        "#,
    )
    .fetch_one(&app_state.db_pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;

    let tx_volume = tx_row.get::<Option<i64>, _>("total_owc").unwrap_or(0);

    // Count pending regulatory reports
    let reports_row = sqlx::query(
        r#"
        SELECT COUNT(*) as pending_count FROM regulatory_reports
        WHERE status IN ('Draft', 'UnderReview')
        "#,
    )
    .fetch_one(&app_state.db_pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;

    let pending_reports = reports_row
        .get::<Option<i64>, _>("pending_count")
        .unwrap_or(0) as i32;

    // Count active emergency directives
    let directives_row = sqlx::query(
        r#"
        SELECT COUNT(*) as active_count FROM emergency_directives
        WHERE revoked_at IS NULL AND effective_from <= NOW() AND expires_at > NOW()
        "#,
    )
    .fetch_one(&app_state.db_pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;

    let active_directives = directives_row
        .get::<Option<i64>, _>("active_count")
        .unwrap_or(0) as i32;

    // Query industrial projects
    let projects_row = sqlx::query(
        r#"
        SELECT COUNT(*) as total_count,
               COALESCE(SUM(employment_count), 0) as total_employment
        FROM industrial_projects
        WHERE status = 'operational'
        "#,
    )
    .fetch_one(&app_state.db_pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;

    let projects_count = projects_row
        .get::<Option<i64>, _>("total_count")
        .unwrap_or(0) as i32;
    let project_employment = projects_row
        .get::<Option<i64>, _>("total_employment")
        .unwrap_or(0) as i32;

    Ok(Json(EconomicOverviewResponse {
        gdp_estimate_usd: gdp.map(|v| v.1),
        gdp_year: gdp.map(|v| v.0),
        m2_growth_pct: growth.map(|v| v.1),
        m2_year: growth.map(|v| v.0),
        inflation_rate_pct: inflation.map(|v| v.1),
        inflation_year: inflation.map(|v| v.0),
        active_users,
        transaction_volume_7day_owc: tx_volume,
        pending_compliance_items: pending_reports,
        active_emergency_directives: active_directives,
        operational_projects_count: projects_count,
        total_project_employment: project_employment,
    }))
}
