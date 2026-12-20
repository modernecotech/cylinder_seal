#![recursion_limit = "256"]
mod annual;
mod automation;
mod benchmarks;
mod claims;
mod construction;
mod credentials;
mod data;
mod decisions;
mod desktop;
mod economy;
mod engine;
mod equipment;
mod evidence;
mod explore;
mod frontier;
mod graph;
mod grid_finance;
mod imports;
mod industry;
mod input_orders;
mod inputs;
mod journal;
mod makers;
mod markets;
mod materials;
mod monthly;
mod national_accounts;
mod necessities;
mod networks;
mod participation;
mod places;
mod portfolio;
mod power;
mod production;
mod progress;
mod projects;
mod residents;
mod search;
mod services;
mod settlement;
mod shocks;
mod stress;
mod suppliers;
mod trade;
mod transport;
mod treasury;
mod utilities;
mod wallets;
mod workload;
use anyhow::{Context, Result, ensure};
use clap::{Parser, Subcommand};
use engine::{Country, Grid};
use std::{fs, path::PathBuf, time::Instant};

#[derive(Parser)]
#[command(version, about = "Cylinder Seal • Iraq's offline national planner")]
struct Args {
    /// Portable package. Defaults to iraq beside the executable or in the current directory.
    #[arg(long, global = true)]
    data: Option<PathBuf>,
    /// Override economic, service and financing assumptions using a local JSON grid.
    #[arg(long, global = true)]
    grid: Option<PathBuf>,
    #[command(subcommand)]
    action: Option<Action>,
}
#[derive(Subcommand)]
enum Action {
    /// Convert the national source directory into a portable Parquet package.
    Pack { source: PathBuf, output: PathBuf },
    /// Reconcile every path, year, month and service replay.
    Verify,
    /// Print default assumptions for editing.
    Assumptions,
    /// Explore a chain of requirements and follow-on products.
    Trace {
        name: String,
        #[arg(long, default_value_t = 3)]
        depth: usize,
    },
    /// Test national responses to shortages and compare complete economic accounts.
    Decide {
        output: PathBuf,
        #[arg(long, default_value_t = engine::REFERENCE)]
        id: u32,
        #[arg(long)]
        study: Option<PathBuf>,
    },
    /// Match economic shocks across all 32 production configurations.
    Stress { output: PathBuf },
    /// Compare user-defined national assumptions or replay one experiment case.
    Explore {
        specification: PathBuf,
        output: PathBuf,
        #[arg(long)]
        case: Option<u64>,
    },
    /// Compare the original 1,048,576 policy and stress combinations.
    Search { output: PathBuf },
    /// Export year and monthly ledgers, map and report for a scenario.
    Replay { id: u32, output: PathBuf },
    /// Query local Arrow tables with embedded DataFusion. Output is CSV.
    Sql {
        query: String,
        #[arg(long)]
        results: Option<PathBuf>,
    },
    /// Open the desktop application. Runs without an HTTP server.
    Desktop {
        #[arg(long)]
        results: Option<PathBuf>,
    },
}
fn main() -> Result<()> {
    let args = Args::parse();
    let root = args.data.unwrap_or_else(|| {
        let local = std::env::current_exe()
            .unwrap_or_default()
            .with_file_name("iraq");
        if local.is_dir() {
            local
        } else {
            PathBuf::from("iraq")
        }
    });
    let override_grid = args.grid.is_some();
    let grid: Grid = if let Some(path) = args.grid {
        serde_json::from_slice(&fs::read(path)?)?
    } else {
        Grid::default()
    };
    match args.action.unwrap_or(Action::Desktop { results: None }) {
        Action::Explore {
            specification,
            output,
            case,
        } => {
            let mut study: explore::Experiment = serde_json::from_slice(&fs::read(specification)?)?;
            if override_grid {
                study.grid = grid;
            }
            if let Some(i) = case {
                let (id, g, _) = study.select(i)?;
                search::detail(&Country::open(&root, g)?, id, &output)?;
            } else {
                search::explore(&root, &study, &output)?;
            }
        }
        Action::Pack { source, output } => {
            data::pack(&source, &output)?;
            Country::open(&output, grid)?.verify()?;
            println!("Created {}", output.display());
        }
        Action::Assumptions => println!("{}", serde_json::to_string_pretty(&Grid::default())?),
        Action::Trace { name, depth } => {
            data::verify(&root)?;
            let network = graph::Network::open(&root)?;
            let node = network
                .names
                .iter()
                .find(|n| n.eq_ignore_ascii_case(&name))
                .context("unknown capability")?;
            for (level, link) in network.trace(node, depth) {
                println!(
                    "{}{} → {} → {}",
                    "  ".repeat(level),
                    link.source,
                    link.relation,
                    link.target
                );
            }
        }
        Action::Sql { query, results } => data::query(
            &Country::open(&root, grid)?,
            results.as_deref(),
            &query,
            std::io::stdout().lock(),
        )?,
        action => {
            let country = Country::open(&root, grid)?;
            match action {
                Action::Verify => {
                    country.verify()?;
                    println!(
                        "Verified 32 national paths, 9,216 months, 768 years and 18 reporting areas"
                    )
                }
                Action::Decide { output, id, study } => {
                    let spec = if let Some(input) = study {
                        serde_json::from_slice(&fs::read(input)?)?
                    } else {
                        decisions::Study {
                            register: decisions::Register {
                                rules: country.grid.economy.response.clone().unwrap_or_default(),
                                ..Default::default()
                            },
                            ..Default::default()
                        }
                    };
                    let report = decisions::run(&country.root, &country.grid, id, &spec)?;
                    use std::io::Write;
                    fs::File::create_new(&output)?.write_all(&serde_json::to_vec(&report)?)?;
                    println!("16 policies, 4,608 national months · {}", output.display());
                }
                Action::Stress { output } => stress::run(country, &output)?,
                Action::Search { output } => {
                    let start = Instant::now();
                    let front = search::sweep(&country, &output, |_| {})?;
                    println!(
                        "{} scenarios, {} robust alternatives, {:.2}s on {} Rayon workers",
                        engine::COUNT,
                        front.len(),
                        start.elapsed().as_secs_f64(),
                        rayon::current_num_threads()
                    );
                }
                Action::Replay { id, output } => search::detail(&country, id, &output)?,
                Action::Desktop { results } => {
                    if let Some(dir) = &results {
                        ensure!(
                            search::check_source(&root, dir)?.grid == country.grid,
                            "different stress grid"
                        );
                    }
                    desktop::run(country, results)?;
                }
                _ => unreachable!(),
            }
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests;
