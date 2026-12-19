//! Counterparty postings from settled invoices. Monetary columns show two
//! valuations of the same transaction. Only the settlement currency moves.
use crate::{engine::Ledger, inputs::Economy};
use anyhow::{Result, ensure};
use serde::Serialize;
use std::collections::{BTreeMap, BTreeSet};

#[derive(Clone, Serialize)]
pub struct Payment {
    package: &'static str,
    scenario: &'static str,
    pub year: u32,
    pub month: u32,
    pub item: &'static str,
    pub payer: &'static str,
    pub recipient: &'static str,
    pub usd_m: f64,
    pub iqd_m: f64,
    pub transaction_id: String,
    pub currency: &'static str,
    rights: &'static str,
    ownership: f64,
}

#[derive(Serialize)]
pub struct CashCheck {
    pub year: u32,
    pub month: u32,
    pub wallet_change_m: f64,
    pub reserve_change_m: f64,
    pub outstanding_change_m: f64,
    pub bank_funding_change_m: f64,
    pub insurance_change_m: f64,
    pub producer_journal_change_m: f64,
    pub producer_retained_change_m: f64,
    pub producer_difference_m: f64,
    pub producer_cash_m: f64,
    pub unfunded_cash_m: f64,
    pub public_work_net_m: f64,
    pub producer_investment_net_m: f64,
    pub working_credit_net_m: f64,
    pub protected_import_net_m: f64,
    pub reserve_provision_m: f64,
    pub excluded_losses_m: f64,
}

// Budget instructions follow settlement order. A standing authorisation may
// be unused. Cash postings are a separate, strictly positive journal that
// also shows the dealer legs and separates marketing from the export bill.
const SEQUENCE: &[&str] = &[
    "export receipts",
    "reserve oil proceeds",
    "oil receipts",
    "export and programme tax",
    "domestic sales tax",
    "ordinary customs duty",
    "export equity distribution",
    "term funding",
    "loss provision",
    "refinancing and draw",
    "principal",
    "contingency draw",
    "contingency deposit",
    "retire digital IQD",
    "guaranteed IQD",
    "prior guarantee",
    "capital",
    "training",
    "overlap",
    "protection",
    "contract",
    "interest",
    "services",
    "pensions",
    "transfers",
    "salary",
    "prior interest",
    "prior services",
    "prior pensions",
    "prior transfers",
    "prior salary",
    "new credit",
    "credit repayment",
    "credit interest",
    "off-peak electricity",
    "renewal contributions",
    "renewal purchases",
    "reserve deposit",
    "reserve use",
    "AI equipment provision",
    "AI equipment replacement",
    "domestic AI costs",
    "citizen distribution",
    "employee distribution",
    "grid and task service",
    "export costs",
    "programme machinery",
    "provider imports",
    "private earnings",
    "resident distribution",
    "Iraqi technology return",
    "household purchases",
    "household imports",
    "redeem circulating IQD",
    "foreign loan interest",
    "foreign loan principal",
    "foreign equipment credit",
    "industrial order",
    "industrial installation",
    "industrial machinery",
    "digital IQD issue",
    "additional local deliveries",
    "sales tax withheld",
    "public programme contribution",
    "Iraqi public contracts",
    "international public contracts",
    "additional family issue",
    "additional family purchases",
    "family sales tax withheld",
    "capital order",
    "domestic construction",
    "Iraqi machinery",
    "raw materials for local orders",
    "specialist components for local orders",
    "machinery imports",
    "overseas market development",
    "earmark common return",
    "prior worker rights",
    "transition assessment",
    "transition insurance",
    "contract training",
    "personal FX conversion",
    "personal FX acquired",
    "specialist tuition",
    "earmark resident distribution",
    "open wallet allocation",
    "family supplier redemption",
    "processor parts",
    "foreign returns",
];
pub fn post(book: &mut Ledger, e: &Economy) -> Result<()> {
    let mut cash = 0.;
    let mut tax_due = 0.;
    for (i, m) in book.months.iter_mut().enumerate() {
        let fiscal = &book.treasury[i];
        let f = &book.foreign[i];
        let benefit = &book.benefits[i];
        let start = book.transactions.len();
        let auth = book.instructions.len();
        let processing = book.processor_invoices.iter().any(|s| s.year == m.year);
        let sales_cost = f.fees_m - m.market_fx_m;
        let (year, month) = (m.year, m.month);
        let mut pay = |item: &'static str,
                       payer: &'static str,
                       recipient: &'static str,
                       amount: f64|
         -> Result<()> {
            ensure!(
                amount.is_finite() && amount >= -1e-6,
                "invalid {item} at {year}-{month}"
            );
            // Never book an unfunded request or fabricate empty counterparties.
            // Amounts are in millions of dollars. Keep sub-cent postings:
            // suppressing a recurring nine-cent payment can accumulate to a
            // real producer cash discrepancy over the national calendar.
            let currency = if payer == "external"
                || recipient == "external"
                || payer == "personal FX"
                || recipient == "exchange"
            {
                "USD"
            } else {
                "IQD"
            };
            let mut posting = Payment {
                package: "integrated",
                scenario: "reference",
                year,
                month,
                item,
                payer,
                recipient,
                usd_m: amount,
                iqd_m: amount * m.rate,
                transaction_id: format!("{year}-{month:02}/{item}"),
                currency,
                rights: "limited",
                ownership: 1.,
            };
            if amount >= 1e-9 {
                book.transactions.push(posting.clone());
            }
            match item {
                "export payroll FX sale"
                | "export payroll IQD settlement"
                | "overseas sales and support" => return Ok(()),
                "export equity distribution"
                | "earmark common return"
                | "Iraqi technology return"
                    if amount <= 0. =>
                {
                    return Ok(());
                }
                "processor parts" | "foreign returns" if !processing && amount <= 0. => {
                    return Ok(());
                }
                "export costs" => {
                    posting.usd_m += sales_cost;
                    posting.iqd_m = posting.usd_m * m.rate;
                }
                "voluntary FX sale" => {
                    posting.item = "personal FX acquired";
                    posting.payer = "external";
                    posting.recipient = "dealer FX";
                }
                "personal IQD settlement" => {
                    posting.item = "personal FX conversion";
                    posting.payer = "firms";
                }
                _ if amount < 1e-9 && !SEQUENCE.contains(&item) => return Ok(()),
                _ => {}
            }
            if posting.item != item {
                posting.transaction_id = format!("{year}-{month:02}/{}", posting.item);
            }
            book.instructions.push(posting);
            Ok(())
        };
        pay("export receipts", "external", "firms", m.exports_m)?;
        pay(
            "reserve oil proceeds",
            "firms",
            "oil payable",
            fiscal.oil_allocated_m,
        )?;
        pay("oil receipts", "oil payable", "central", fiscal.oil_m)?;
        pay(
            "export and programme tax",
            "firms",
            "central",
            fiscal.export_tax_m,
        )?;
        pay(
            "domestic sales tax",
            "tax payable",
            "central",
            fiscal.other_tax_m,
        )?;
        pay("term funding", "depositors", "banks", fiscal.bank_funding_m)?;
        pay(
            "loss provision",
            "banks",
            "loss reserve",
            fiscal.bank_loss_m,
        )?;
        pay(
            "refinancing and draw",
            "banks",
            "central",
            fiscal.gross_borrowing_m,
        )?;
        pay("principal", "central", "banks", fiscal.principal_m)?;
        pay(
            "contingency draw",
            "contingency",
            "central",
            fiscal.contingency_draw_m,
        )?;
        pay(
            "contingency deposit",
            "central",
            "contingency",
            fiscal.contingency_deposit_m,
        )?;
        pay(
            "retire digital IQD",
            "central",
            "IQD issuer",
            m.public_retired_m,
        )?;
        pay("interest", "central", "banks", fiscal.interest_m)?;
        pay(
            "grid and task service",
            "firms",
            "technology providers",
            m.task_local_service_m + m.station_local_m,
        )?;
        pay(
            "Iraqi technology return",
            "technology providers",
            "households",
            m.technology_return_m,
        )?;
        pay("credit interest", "firms", "banks", m.project_interest_m)?;
        pay("services", "central", "firms", fiscal.services_m)?;
        pay(
            "renewal contributions",
            "firms",
            "replacement fund",
            m.programme_deposit_m,
        )?;
        pay(
            "renewal purchases",
            "replacement fund",
            "firms",
            m.programme_renewal_m,
        )?;
        pay(
            "reserve deposit",
            "firms",
            "operating reserves",
            m.programme_reserve_m,
        )?;
        pay(
            "reserve use",
            "operating reserves",
            "firms",
            m.programme_draw_m,
        )?;
        pay(
            "citizen distribution",
            "firms",
            "households",
            m.programme_dividend_m,
        )?;
        let grid_capital = m.grid_grant_m + m.grid_loan_m;
        pay("grid grant", "external", "central", m.grid_grant_m)?;
        pay("grid loan", "external", "central", m.grid_loan_m)?;
        pay(
            "grid amortisation",
            "central",
            "external",
            m.grid_principal_m,
        )?;
        pay("grid interest", "central", "external", m.grid_interest_m)?;
        pay(
            "additional grid investment",
            "central",
            "firms",
            grid_capital,
        )?;
        pay(
            "capital",
            "central",
            "firms",
            (m.capital_m - grid_capital).max(0.),
        )?;
        pay("training", "central", "firms", m.programme_training_m)?;
        pay("overlap", "central", "firms", m.programme_overlap_m)?;
        pay("contract", "central", "firms", m.contract_paid_m)?;
        pay(
            "protection",
            "central",
            "households",
            m.programme_protection_m,
        )?;
        pay(
            "programme machinery",
            "firms",
            "external",
            m.programme_machinery_m,
        )?;
        pay(
            "off-peak electricity",
            "firms",
            "grid operators",
            m.shift_invoice_m,
        )?;
        pay(
            "public programme contribution",
            "firms",
            "public programme",
            f.partnership_m,
        )?;
        pay(
            "Iraqi public contracts",
            "public programme",
            "firms",
            m.partnership_local_m,
        )?;
        pay(
            "international public contracts",
            "public programme",
            "external",
            f.partnership_foreign_m,
        )?;
        pay(
            "specialist tuition",
            "firms",
            "training providers",
            m.specialist_paid_m,
        )?;
        pay("pensions", "central", "households", fiscal.pensions_m)?;
        pay("transfers", "central", "households", fiscal.transfers_m)?;
        pay("salary", "central", "households", fiscal.salary_m)?;
        pay(
            "prior interest",
            "central",
            "banks",
            fiscal.prior_interest_m,
        )?;
        pay(
            "prior services",
            "central",
            "firms",
            fiscal.old_services_settled_m,
        )?;
        pay(
            "prior pensions",
            "central",
            "households",
            fiscal.prior_pensions_m,
        )?;
        pay(
            "prior transfers",
            "central",
            "households",
            fiscal.prior_transfers_m,
        )?;
        pay(
            "prior salary",
            "central",
            "households",
            fiscal.salary_catchup_m,
        )?;
        pay("new credit", "banks", "firms", fiscal.new_credit_m)?;
        pay("credit repayment", "firms", "banks", fiscal.repaid_credit_m)?;
        pay(
            "overseas sales and support",
            "firms",
            "external",
            f.fees_m - m.market_fx_m,
        )?;
        pay(
            "overseas market development",
            "firms",
            "external",
            m.market_fx_m,
        )?;
        pay(
            "export costs",
            "firms",
            "external",
            f.oil_cost_m + f.imported_inputs_m - m.processor_export_parts_m
                + m.source_export_saving_m
                - m.source_factory_m
                - m.source_business_m,
        )?;
        pay(
            "provider imports",
            "firms",
            "external",
            f.service_imports_m + m.equipment_imports_m - f.partnership_foreign_m
                + f.operating_imports_m
                + m.source_service_saving_m
                - m.source_service_m,
        )?;
        // Convert through the same clearing account as personal FX. The
        // local leg returns to the employer before the payroll is paid once.
        pay(
            "export payroll FX sale",
            "firms",
            "exchange",
            f.export_payroll_exchange_m,
        )?;
        pay(
            "export payroll IQD settlement",
            "exchange",
            "firms",
            f.export_payroll_iqd_m / m.rate,
        )?;
        pay(
            "private earnings",
            "firms",
            "households",
            m.private_earnings_m,
        )?;
        pay(
            "export equity distribution",
            "owner payable",
            "households",
            m.common_dividend_m,
        )?;
        pay(
            "resident distribution",
            "resident payable",
            "households",
            m.resident_distribution_m,
        )?;
        pay(
            "transition assessment",
            "firms",
            "transition fund",
            benefit.contribution_m,
        )?;
        pay(
            "transition insurance",
            "transition fund",
            "households",
            benefit.paid_m,
        )?;
        pay(
            "voluntary FX sale",
            "personal FX",
            "exchange",
            f.personal_fx_sold_m,
        )?;
        pay(
            "personal IQD settlement",
            "exchange",
            "households",
            m.personal_conversion_m,
        )?;
        pay(
            "household purchases",
            "households",
            "firms",
            (m.ordinary_filled_m - m.food_rebate_m) * m.retail_price,
        )?;
        pay(
            "household imports",
            "firms",
            "external",
            m.wallet_imported_m - m.equipment_imports_m - m.source_household_m,
        )?;
        pay(
            "protected imports",
            "firms",
            "external",
            m.consumer_imports_m - m.wallet_imported_m + m.source_household_saving_m,
        )?;
        pay(
            "foreign loan interest",
            "firms",
            "external",
            m.bridge_interest_m,
        )?;
        pay(
            "foreign loan principal",
            "firms",
            "external",
            m.bridge_principal_m,
        )?;
        pay(
            "foreign equipment credit",
            "external",
            "firms",
            m.equipment_draw_m,
        )?;
        pay(
            "emergency import credit",
            "external",
            "firms",
            m.essential_draw_m,
        )?;
        pay(
            "industrial order",
            "firms",
            "builders",
            f.industrial_order_m,
        )?;
        pay(
            "industrial installation",
            "builders",
            "firms",
            f.industrial_order_m - f.industrial_imports_m,
        )?;
        pay(
            "industrial machinery",
            "builders",
            "external",
            f.industrial_imports_m,
        )?;
        // The protected order and the extra family order have different
        // funding tests. Keep both legs of each settlement identifiable.
        let protected = m.current_issue_m + m.claim_issue_m;
        ensure!(
            (protected + m.family_issue_m - m.issued_m).abs() < 1e-6,
            "unreconciled IQD deliveries {year}-{month}"
        );
        pay("digital IQD issue", "IQD issuer", "households", protected)?;
        pay(
            "additional local deliveries",
            "households",
            "firms",
            protected,
        )?;
        let withheld = e.sales_tax * (m.issued_m + m.wallet_local_m * m.retail_price);
        let family_tax = e.sales_tax * m.family_issue_m;
        pay(
            "sales tax withheld",
            "firms",
            "tax payable",
            withheld - family_tax,
        )?;
        pay(
            "additional family issue",
            "IQD issuer",
            "households",
            m.family_issue_m,
        )?;
        pay(
            "additional family purchases",
            "households",
            "firms",
            m.family_issue_m,
        )?;
        pay(
            "family sales tax withheld",
            "firms",
            "tax payable",
            family_tax,
        )?;
        pay(
            "redeem circulating IQD",
            "firms",
            "IQD issuer",
            m.merchant_retired_m,
        )?;
        pay(
            "family supplier redemption",
            "firms",
            "IQD issuer",
            m.family_retired_m,
        )?;
        let other = m.investment_m - f.industrial_order_m - m.capital_m - m.programme_renewal_m;
        let imported = m.capital_imports_m
            - m.programme_machinery_m
            - f.industrial_imports_m
            - m.processor_asset_parts_m;
        pay(
            "processor parts",
            "firms",
            "external",
            m.processor_asset_parts_m + m.processor_export_parts_m,
        )?;
        pay(
            "raw materials for local orders",
            "firms",
            "external",
            m.source_raw_m,
        )?;
        pay(
            "specialist components for local orders",
            "firms",
            "external",
            m.source_advanced_m,
        )?;
        pay("Iraqi machinery", "builders", "firms", m.source_machines_m)?;
        pay("capital order", "firms", "builders", other)?;
        pay(
            "domestic construction",
            "builders",
            "firms",
            other - imported - m.source_machine_saving_m,
        )?;
        pay(
            "machinery imports",
            "builders",
            "external",
            imported + m.source_machine_saving_m - m.source_machines_m,
        )?;
        pay("foreign returns", "firms", "external", m.foreign_returns_m)?;
        pay(
            "open wallet allocation",
            "firms",
            "resident payable",
            m.wallet_due_m,
        )?;
        pay(
            "earmark common return",
            "firms",
            "owner payable",
            m.owner_due_m,
        )?;
        pay(
            "earmark resident distribution",
            "firms",
            "resident payable",
            m.resident_due_m,
        )?;

        pay(
            "ordinary customs duty",
            "firms",
            "central",
            m.customs_paid_m,
        )?;
        pay(
            "guaranteed IQD",
            "central",
            "households",
            m.treasury_credit_m,
        )?;
        // Production settlement issues against deliveries. No Treasury
        // arrears, separate host contract or employee equity are authorised
        // under the resident ownership mandate.
        pay("prior guarantee", "central", "households", 0.)?;
        pay("AI equipment provision", "firms", "host renewal fund", 0.)?;
        pay("AI equipment replacement", "host renewal fund", "firms", 0.)?;
        pay("domestic AI costs", "firms", "digital providers", 0.)?;
        pay("employee distribution", "firms", "households", 0.)?;
        pay(
            "prior worker rights",
            "firms",
            "households",
            benefit.rights_paid_m,
        )?;
        pay(
            "contract training",
            "firms",
            "training providers",
            benefit.training_cost_m,
        )?;
        let instructions = &mut book.instructions[auth..];
        instructions.sort_by_cached_key(|p| {
            SEQUENCE
                .iter()
                .position(|&label| label == p.item)
                .unwrap_or(SEQUENCE.len())
        });
        let totals = |rows: &[Payment]| rows.iter().map(|p| p.usd_m).sum::<f64>();
        let authorised = totals(instructions);
        let paid = totals(&book.transactions[start..]);
        ensure!(
            (authorised + f.export_payroll_exchange_m + f.export_payroll_iqd_m / m.rate - paid)
                .abs()
                < 1e-6,
            "unreconciled settlement instructions {year}-{month}"
        );
        let mut flows = BTreeMap::new();
        let mut names = BTreeSet::new();
        for p in &book.transactions[start..] {
            ensure!(
                names.insert(p.item) && p.payer != p.recipient,
                "duplicate or circular payment {}",
                p.transaction_id
            );
            *flows.entry(p.payer).or_insert(0.) -= p.usd_m;
            *flows.entry(p.recipient).or_insert(0.) += p.usd_m;
        }
        let net = |a: &str| flows.get(a).copied().unwrap_or_default();
        m.cash_residual = flows.values().sum();
        m.government_residual = net("central");
        ensure!(
            m.cash_residual.abs() < 1e-6,
            "unbalanced journal {year}-{month}"
        );
        let fx = -net("external") - net("personal FX");
        let bank =
            net("banks") - m.project_interest_m - fiscal.interest_m - fiscal.prior_interest_m;
        let eq = |a: f64, b: f64| (a - b).abs() < 1e-6 + 1e-12 * b.abs();
        ensure!(
            eq(net("training providers"), m.specialist_paid_m)
                && eq(net("central"), 0.)
                && eq(net("public programme"), 0.)
                && eq(net("builders"), 0.)
                && eq(net("tax payable"), withheld - tax_due)
                && eq(net("exchange"), 0.)
                && eq(net("owner payable"), m.owner_due_m - m.common_dividend_m)
                && eq(net("households"), m.household_cash_change_m)
                && eq(
                    net("transition fund"),
                    benefit.closing_reserve_m - benefit.opening_reserve_m
                )
                && eq(-net("IQD issuer"), m.issue_stock_m - m.issue_open_m)
                && eq(
                    net("resident payable"),
                    m.resident_due_m + m.wallet_due_m - m.resident_distribution_m
                )
                && eq(
                    net("oil payable"),
                    fiscal.oil_due_m - fiscal.opening_oil_due_m
                )
                && eq(
                    net("contingency"),
                    fiscal.contingency_m - fiscal.opening_contingency_m
                )
                && eq(bank, fiscal.bank_cash_m - fiscal.bank_open_m)
                && eq(fx, m.reserves_m - m.opening_fx_m),
            "counterparties do not clear at {year}-{month:02}"
        );
        let retained = m.producer_close_m - m.producer_opening_m;
        tax_due = withheld;
        // A margin provision is not a cash transfer. Construction receipts
        // return locally while kit payments leave the country. Reconcile the
        // scopes explicitly without introducing a balancing transfer.
        cash += net("firms");
        let public_work = fiscal.services_m + fiscal.old_services_settled_m - m.service_imports_m;
        let investment = m.equipment_draw_m - m.capital_imports_m;
        let credit = fiscal.new_credit_m - fiscal.repaid_credit_m;
        let protected = m.essential_draw_m
            - (m.consumer_imports_m - m.wallet_imported_m + m.source_household_saving_m);
        let losses = m.operating_loss_m + m.redemption_shortfall_m;
        let difference = net("firms") - retained;
        ensure!(
            eq(net("firms"), retained)
                && eq(cash, m.firm_cash_m)
                && eq(net("firms"), m.firm_cash_change_m)
                && eq(
                    m.expansion_charge_m,
                    m.capital_imports_m + m.local_capital_saving_m
                )
                && eq(m.other_investment_m, other)
                && eq(m.renewal_reserve_m, (m.renewal_provision_m - other).max(0.)),
            "unexplained producer cash at {year}-{month:02} net {difference}, stock {}, change {}, kit {}, other {}, reserve {}",
            cash - m.firm_cash_m,
            net("firms") - m.firm_cash_change_m,
            m.expansion_charge_m - m.capital_imports_m - m.local_capital_saving_m,
            m.other_investment_m - other,
            m.renewal_reserve_m - (m.renewal_provision_m - other).max(0.)
        );
        book.cash_checks.push(CashCheck {
            year,
            month,
            wallet_change_m: net("households"),
            reserve_change_m: fx,
            outstanding_change_m: -net("IQD issuer"),
            bank_funding_change_m: bank,
            insurance_change_m: net("transition fund"),
            producer_journal_change_m: net("firms"),
            producer_retained_change_m: retained,
            producer_difference_m: difference,
            producer_cash_m: cash,
            unfunded_cash_m: (-cash).max(0.),
            public_work_net_m: public_work,
            producer_investment_net_m: investment,
            working_credit_net_m: credit,
            protected_import_net_m: protected,
            reserve_provision_m: m.renewal_provision_m,
            excluded_losses_m: losses,
        });
    }
    Ok(())
}
