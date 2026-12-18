#[cfg(not(target_arch = "wasm32"))]
use crate::data::writer;
use anyhow::{Result, ensure};
#[cfg(not(target_arch = "wasm32"))]
use arrow::{
    array::{ArrayRef, Float64Array, RecordBatch, StringArray},
    datatypes::{Field, Schema},
};
#[cfg(not(target_arch = "wasm32"))]
use geoarrow_array::{
    GeoArrowArray,
    builder::{PointBuilder, PolygonBuilder},
};
#[cfg(not(target_arch = "wasm32"))]
use geoarrow_schema::{Dimension, PointType, PolygonType};
#[cfg(not(target_arch = "wasm32"))]
use geoparquet::writer::{GeoParquetRecordBatchEncoder, GeoParquetWriterOptions};
use serde::Deserialize;
use std::path::Path;
#[cfg(not(target_arch = "wasm32"))]
use std::sync::Arc;

#[derive(Deserialize, serde::Serialize, Debug)]
pub struct Area {
    pub id: String,
    pub centre: String,
    pub residents: f64,
    pub latitude: f64,
    pub longitude: f64,
    pub solar: f64,
    pub basin: String,
}

fn distance(a: &Area, b: &Area) -> f64 {
    let y = (a.latitude - b.latitude).to_radians() / 2.;
    let x = (a.longitude - b.longitude).to_radians() / 2.;
    let h = y.sin().powi(2)
        + a.latitude.to_radians().cos() * b.latitude.to_radians().cos() * x.sin().powi(2);
    12742.0 * h.sqrt().min(1.).asin()
}

pub const HUB_COUNTS: [usize; 4] = [1, 6, 12, 18];

#[derive(serde::Serialize)]
pub struct Plan {
    pub hub: Vec<usize>,
    pub km: Vec<f64>,
    pub mean_km: f64,
    pub farthest_km: f64,
}
/// Greedy population-weighted facility placement. Distances use area centres,
/// never imputed door-to-door trips. Each new hub must improve the same plan.
pub fn plans(areas: &[Area]) -> Result<Vec<Plan>> {
    let total = areas.iter().map(|a| a.residents).sum::<f64>();
    ensure!(
        areas.len() == 18 && total == 46118793.0,
        "incomplete census"
    );
    let mut distances = vec![];
    for a in areas {
        ensure!(
            (28.0..=38.0).contains(&a.latitude)
                && (38.0..=50.0).contains(&a.longitude)
                && a.residents > 0.,
            "invalid centre {}",
            a.id
        );
        distances.push(areas.iter().map(|b| distance(a, b)).collect::<Vec<_>>());
    }
    let mut hub = vec![0; 18];
    let mut km = vec![f64::INFINITY; 18];
    let mut options = vec![];
    let cost = |v: &[f64]| {
        areas
            .iter()
            .zip(v)
            .map(|(a, d)| a.residents * d)
            .sum::<f64>()
            / total
    };
    for n in 1..=18 {
        let best = (0..18)
            .map(|j| {
                let d = (0..18)
                    .map(|i| km[i].min(distances[i][j]))
                    .collect::<Vec<_>>();
                (j, cost(&d))
            })
            .min_by(|a, b| a.1.total_cmp(&b.1))
            .unwrap()
            .0;
        for i in 0..18 {
            if distances[i][best] < km[i] {
                hub[i] = best;
                km[i] = distances[i][best];
            }
        }
        if HUB_COUNTS.contains(&n) {
            ensure!(
                hub.iter().collect::<std::collections::HashSet<_>>().len() == n,
                "duplicate centres"
            );
            options.push(Plan {
                hub: hub.clone(),
                km: km.clone(),
                mean_km: cost(&km),
                farthest_km: km.iter().copied().fold(0., f64::max),
            });
        }
    }
    Ok(options)
}

/// WKB GeoParquet, longitude then latitude, for native RustGIS and other readers.
#[cfg(not(target_arch = "wasm32"))]
pub fn layer(
    path: &Path,
    areas: &[Area],
    selected: Option<(&Plan, u32, f64, &Path)>,
) -> Result<()> {
    let typ = PointType::new(Dimension::XY, Default::default());
    let mut geom = PointBuilder::new(typ.clone());
    for a in areas {
        geom.push_point(Some(&geo_types::Point::new(a.longitude, a.latitude)));
    }
    let mut columns: Vec<ArrayRef> = vec![];
    let mut fields = Vec::new();
    let mut add = |name: &str, arr: ArrayRef| {
        fields.push(Field::new(name, arr.data_type().clone(), false));
        columns.push(arr);
    };
    add(
        "area",
        Arc::new(StringArray::from_iter_values(areas.iter().map(|a| &a.id))),
    );
    add(
        "centre",
        Arc::new(StringArray::from_iter_values(
            areas.iter().map(|a| &a.centre),
        )),
    );
    add(
        "census_residents",
        Arc::new(Float64Array::from_iter_values(
            areas.iter().map(|a| a.residents),
        )),
    );
    add(
        "solar_kwh_m2_day",
        Arc::new(Float64Array::from_iter_values(
            areas.iter().map(|a| a.solar),
        )),
    );
    if let Some((plan, id, people_m, _)) = selected {
        add(
            "scenario",
            Arc::new(arrow::array::UInt32Array::from(vec![id; areas.len()])),
        );
        add(
            "hub",
            Arc::new(StringArray::from_iter_values(
                plan.hub.iter().map(|&i| &areas[i].centre),
            )),
        );
        add("straight_km", Arc::new(Float64Array::from(plan.km.clone())));
        add(
            "model_2050_m",
            Arc::new(Float64Array::from_iter_values(
                areas.iter().map(|a| people_m * a.residents / 46118793.),
            )),
        );
    }
    if let Some((_, _, _, root)) = selected {
        let polygon = PolygonType::new(Dimension::XY, Default::default());
        let regions = boundaries(root, areas)?
            .into_iter()
            .map(|coords| geo_types::Polygon::new(geo_types::LineString::from(coords), vec![]))
            .collect::<Vec<_>>();
        fields.push(polygon.to_field("geometry", false));
        columns.push(
            PolygonBuilder::from_polygons(&regions, polygon)
                .finish()
                .into_array_ref(),
        );
    } else {
        fields.push(typ.to_field("geometry", false));
        columns.push(geom.finish().into_array_ref());
    }
    let schema = Arc::new(Schema::new(fields));
    let batch = RecordBatch::try_new(schema.clone(), columns)?;
    let mut enc =
        GeoParquetRecordBatchEncoder::try_new(&schema, &GeoParquetWriterOptions::default())?;
    let mut w = writer(path, enc.target_schema())?;
    w.write(&enc.encode_record_batch(&batch)?)?;
    w.append_key_value_metadata(enc.into_keyvalue()?);
    w.close()?;
    Ok(())
}

/// Boundary names in the fixed geoBoundaries CC0 map differ from census labels.
pub fn boundaries(root: &Path, areas: &[Area]) -> Result<Vec<Vec<[f64; 2]>>> {
    #[derive(Deserialize)]
    struct Collection {
        features: Vec<Feature>,
    }
    #[derive(Deserialize)]
    struct Feature {
        properties: Properties,
        geometry: Geometry,
    }
    #[derive(Deserialize)]
    struct Properties {
        #[serde(rename = "shapeName")]
        name: String,
    }
    #[derive(Deserialize)]
    struct Geometry {
        coordinates: Vec<Vec<[f64; 2]>>,
        #[serde(rename = "type")]
        kind: String,
    }
    let data: Collection =
        serde_json::from_slice(&crate::data::read(root.join("boundaries.geojson"))?)?;
    ensure!(data.features.len() == areas.len(), "incomplete map");
    areas
        .iter()
        .map(|a| {
            let name = match a.id.as_str() {
                "Anbar" => "Al-Anbar",
                "Najaf" => "An-Najaf",
                "Qadisiyah" => "Al-Qadisiyah",
                "Muthanna" => "Al-Muthanna",
                "Basra" => "Al-Basrah",
                "Nineveh" => "Ninawa",
                "Duhok" => "Dohuk",
                "Sulaymaniyah" => "Al-Sulaimaniyah",
                n => n,
            };
            let f = data
                .features
                .iter()
                .find(|r| r.properties.name == name)
                .ok_or_else(|| anyhow::anyhow!("unmapped census area {name}"))?;
            ensure!(
                f.geometry.kind == "Polygon" && f.geometry.coordinates.len() == 1,
                "unexpected geometry"
            );
            let ring = &f.geometry.coordinates[0];
            ensure!(
                ring.len() >= 4 && ring.first() == ring.last(),
                "unclosed boundary"
            );
            Ok(ring.clone())
        })
        .collect()
}
