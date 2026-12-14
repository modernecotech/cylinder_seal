use crate::state::AppState;
use axum::{extract::State, http::StatusCode};
use cs_analytics::national::NationalReport;
use std::sync::Arc;

/// Publish only a locally configured, validated simulation. No operational data.
pub async fn national() -> Result<axum::Json<NationalReport>, StatusCode> {
    let path = std::env::var_os("CYLINDER_SEAL_NATIONAL_REPORT").ok_or(StatusCode::NOT_FOUND)?;
    let bytes = tokio::fs::read(path)
        .await
        .map_err(|_| StatusCode::SERVICE_UNAVAILABLE)?;
    NationalReport::parse(&bytes)
        .map(axum::Json)
        .map_err(|_| StatusCode::UNPROCESSABLE_ENTITY)
}

pub async fn import_substitution(_: State<Arc<AppState>>) -> StatusCode {
    StatusCode::NOT_IMPLEMENTED
}

pub async fn sector_breakdown(_: State<Arc<AppState>>) -> StatusCode {
    StatusCode::NOT_IMPLEMENTED
}
