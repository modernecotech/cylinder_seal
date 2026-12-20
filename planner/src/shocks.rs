use crate::engine::Grid;
pub const CASES: [&str; 10] = [
    "As configured",
    "No crude receipts",
    "Half new demand",
    "No new buyers",
    "No equipment credit",
    "Costlier imports (+50%)",
    "No automation gain",
    "No export receipts",
    "No exports or loans",
    "Additional imported inputs (18% before localisation)",
];
pub fn change(grid: &Grid, k: usize) -> Grid {
    let mut result = grid.clone();
    let e = &mut result.economy;
    match k {
        0 => {}
        1 => e.oil_fraction = 0.,
        2 => e.new_orders_factor *= 0.5,
        3 => e.new_orders_factor = 0.,
        4 => e.equipment_financed = 0.,
        5 => e.imported_price *= 1.5,
        6 => {
            e.automation_efficiency = 0.;
            if e.world.enabled {
                e.world.automated = false;
            }
        }
        7 | 8 => {
            e.new_orders_factor = 0.;
            e.existing_exports_fraction = 0.;
            e.oil_fraction = 0.;
            if k == 8 {
                e.equipment_financed = 0.;
                e.essential_shortfall_financed = 0.;
                // A matched award still requires its loan tranche. Pure grants
                // remain available, but never replace missing credit.
                e.grid_finance.loan_line_m = 0.;
            }
        }
        9 => e.domestic_inputs_share = 0.18,
        _ => unreachable!(),
    }
    result
}
