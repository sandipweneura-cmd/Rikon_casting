/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

class ReportsDirectory extends Component {
    static template = "casting_management.ReportsDirectory";
    static props = ["*"];

    setup() {
        this.action = useService("action");
        this.state = useState({
            searchQuery: "",
            activeCategory: "all",
        });

        // Detailed catalogue of all reports by category, ordered to match Odoo's Reports dropdown menu structure
        this.categories = [
            {
                id: "masters",
                name: "Masters",
                icon: "fa-database",
                class: "cat-masters",
                color: "#2c3e50",
                reports: [
                    { name: "Casting Master", action: "casting_management.action_casting_master_report", icon: "fa-list-alt", desc: "Complete casting master specification and machining details." }
                ]
            },
            {
                id: "pattern",
                name: "Pattern Shop",
                icon: "fa-cube",
                class: "cat-pattern",
                color: "#e67e22",
                reports: [
                    { name: "Pattern Age Report", action: "casting_management.action_pattern_age_report", icon: "fa-calendar-o", desc: "Calculated wear and age of patterns." },
                    { name: "Pattern Amortise Cost Report", action: "casting_management.action_pattern_amortise_cost_report", icon: "fa-money", desc: "Pattern tool amortization cost rates." }
                ]
            },
            {
                id: "marketing",
                name: "Marketing",
                icon: "fa-bullhorn",
                class: "cat-marketing",
                color: "#16a085",
                reports: [
                    { name: "Casting Rate History", action: "casting_management.action_marketing_casting_rate_history", icon: "fa-history", desc: "Pricing rates history per casting." },
                    { name: "Delivery Status", action: "casting_management.action_marketing_delivery_status", icon: "fa-truck", desc: "Consignments shipping milestones." },
                    { name: "Order Status Report", action: "casting_management.action_marketing_order_status_report", icon: "fa-check-circle", desc: "Order execution status tracking." },
                    { name: "Pending Order Status", action: "casting_management.action_marketing_pending_order_status", icon: "fa-hourglass-half", desc: "Unfilled/partially filled orders." },
                    { name: "Ready for Dispatch Report", action: "casting_management.action_marketing_ready_for_dispatch", icon: "fa-cube", desc: "Passed QA items ready to ship." },
                    { name: "Schedule Report", action: "casting_management.action_marketing_schedule_report", icon: "fa-calendar", desc: "Planned customer delivery schedules." },
                    { name: "Scheduled Deliveries", action: "casting_management.action_marketing_scheduled_deliveries", icon: "fa-calendar-check-o", desc: "Upcoming deliveries lists." }
                ]
            },
            {
                id: "purchase",
                name: "Purchase",
                icon: "fa-shopping-bag",
                class: "cat-purchase",
                color: "#1a8a5a",
                reports: [
                    { name: "Avg Purchase Rate", action: "casting_management.action_purchase_avg_purchase_rate", icon: "fa-money", desc: "Average unit purchase prices of items." },
                    { name: "Form No 27c", action: "casting_management.action_purchase_form_27c", icon: "fa-file-text-o", desc: "Form 27c declaration compliance." },
                    { name: "Monthly Bill Letter", action: "casting_management.action_purchase_monthly_bill_letter", icon: "fa-envelope-o", desc: "Supplier monthly statements." },
                    { name: "Pending Bill Pass Report", action: "casting_management.action_purchase_pending_bill_pass", icon: "fa-clock-o", desc: "Supplier bills awaiting approvals." },
                    { name: "Pending Invoice", action: "casting_management.action_purchase_pending_invoice", icon: "fa-calendar-times-o", desc: "Inward receipts with pending invoices." },
                    { name: "Pending Inward", action: "casting_management.action_purchase_pending_inward", icon: "fa-hourglass-2", desc: "PO line items pending delivery." },
                    { name: "PO Follow Up List", action: "casting_management.action_purchase_po_follow_up", icon: "fa-phone", desc: "Awaiting supplier replies or confirmation." },
                    { name: "Purchase Report", action: "casting_management.action_purchase_report_page", icon: "fa-cart-arrow-down", desc: "Detailed purchase orders logs." },
                    { name: "Purchase Summary", action: "casting_management.action_purchase_purchase_summary", icon: "fa-file-archive-o", desc: "Category-wise purchase summaries." },
                    { name: "Raw Material Rate History", action: "casting_management.action_purchase_raw_material_rate", icon: "fa-history", desc: "Additives & scrap rate logs." },
                    { name: "Supplier Evaluation Report", action: "casting_management.action_purchase_supplier_evaluation", icon: "fa-star-half-o", desc: "Quality and delivery performance ratings." },
                    { name: "Top Suppliers By Amount", action: "casting_management.action_purchase_top_suppliers", icon: "fa-group", desc: "Key vendor relationships metrics." }
                ]
            },
            {
                id: "stores",
                name: "Stores & Stock",
                icon: "fa-database",
                class: "cat-stores",
                color: "#5b6b7c",
                reports: [
                    { name: "Casting Transaction", action: "casting_management.action_stores_casting_transaction", icon: "fa-retweet", desc: "Daily casting stock transaction logs." },
                    { name: "Casting Value Report", action: "casting_management.action_stores_casting_value_report", icon: "fa-usd", desc: "Value of raw, WIP & finished castings." },
                    { name: "Casting Wise Stock Breakup", action: "casting_management.action_stores_casting_wise_stock", icon: "fa-cubes", desc: "Detailed product stock splits." },
                    { name: "Consumption Report Value Wise", action: "casting_management.action_stores_consumption_value", icon: "fa-cutlery", desc: "Additives and consumables value used." },
                    { name: "Core Stock Report", action: "casting_management.action_stores_core_stock", icon: "fa-th-large", desc: "Current stock of core types." },
                    { name: "Customer Wise Stock Breakup", action: "casting_management.action_stores_customer_wise_stock", icon: "fa-user-circle", desc: "Stock reserved per customer." },
                    { name: "Dead Inventory Report", action: "casting_management.action_stores_dead_inventory_page", icon: "fa-trash", desc: "Non-moving stock logs." },
                    { name: "Excess Stock Report", action: "casting_management.action_stores_excess_stock", icon: "fa-plus-circle", desc: "Overstocked inventory alert." },
                    { name: "Heat Wise Inventory Report", action: "casting_management.action_stores_heat_wise_inventory", icon: "fa-bookmark", desc: "Inventory tracked back to heat numbers." },
                    { name: "Inhouse Vs Purchased Casting Stock", action: "casting_management.action_stores_inhouse_vs_purchased", icon: "fa-exchange", desc: "In-house vs outsourced stock breakdown." },
                    { name: "Inventory Report By Value", action: "casting_management.action_stores_inventory_by_value", icon: "fa-money", desc: "Valuation of entire stores inventory." },
                    { name: "Issue Report Value Wise", action: "casting_management.action_stores_issue_value_wise", icon: "fa-arrow-circle-right", desc: "Material issuances value details." },
                    { name: "Material With Exp Date", action: "casting_management.action_stores_material_exp_date", icon: "fa-warning", desc: "Chemicals/binders nearing expiry." },
                    { name: "Mold Required For Production", action: "casting_management.action_stores_mold_required", icon: "fa-cube", desc: "Molds needed for planning." },
                    { name: "Mold Stock Breakup", action: "casting_management.action_stores_mold_stock", icon: "fa-table", desc: "Current mold box counts." },
                    { name: "Pattern Log", action: "casting_management.action_stores_pattern_log", icon: "fa-book", desc: "Pattern moves and audits logs." },
                    { name: "Pending Returnable Gatepass Report", action: "casting_management.action_stores_pending_returnable_gatepass", icon: "fa-ticket", desc: "Outward items awaiting return." },
                    { name: "Stock Out Items", action: "casting_management.action_stores_stock_out_items", icon: "fa-times-circle", desc: "List of items currently out of stock." },
                    { name: "Stock Summary", action: "casting_management.action_stores_stock_summary_page", icon: "fa-th-list", desc: "Summary view of stores items." },
                    { name: "Stock Transaction", action: "casting_management.action_stores_stock_transaction", icon: "fa-random", desc: "Item ledger logs." },
                    { name: "Stock Value Report", action: "casting_management.action_stores_stock_value", icon: "fa-diamond", desc: "Standard valuation per store item." },
                    { name: "Stock Value Report (Floor)", action: "casting_management.action_stores_stock_value_floor", icon: "fa-level-down", desc: "Shopfloor inventory value log." },
                    { name: "Top 5 Sales Inventory Item", action: "casting_management.action_stores_top_sales_inventory", icon: "fa-list-ol", desc: "Highest velocity stock items." },
                    { name: "Wip Report", action: "casting_management.action_casting_wip_report", icon: "fa-spinner", desc: "Work in progress items quantities." },
                    { name: "Wip Report Value Wise", action: "casting_management.action_stores_wip_report_value_wise", icon: "fa-percent", desc: "Valuation of items under process." }
                ]
            },
            {
                id: "production",
                name: "Production",
                icon: "fa-industry",
                class: "cat-production",
                color: "#1a6fa8",
                reports: [
                    { name: "Heat Properties Report", action: "casting_management.action_production_heat_properties_client", icon: "fa-thermometer-half", desc: "Chemical, mechanical & micro-structure heat data." },
                    { name: "Avg Heat Time", action: "casting_management.action_production_avg_heat_time", icon: "fa-clock-o", desc: "Average melting heat time logs." },
                    { name: "Casting Traceability Report", action: "casting_management.action_production_casting_traceability", icon: "fa-search", desc: "Trace casting items back to specific heat logs." },
                    { name: "Casting Wise Melting Consumption", action: "casting_management.action_production_casting_melting_cons", icon: "fa-tint", desc: "Melting and power consumption per casting." },
                    { name: "CED Coating Report", action: "casting_management.action_production_ced_coating", icon: "fa-paint-brush", desc: "CED coating stage quality and records." },
                    { name: "Chemical Analysis Report", action: "casting_management.action_production_chemical_analysis", icon: "fa-flask", desc: "Detailed metal element composition records." },
                    { name: "Core Required For Production", action: "casting_management.action_production_core_required", icon: "fa-th-large", desc: "Calculate core units needed for production." },
                    { name: "Fettling Report", action: "casting_management.action_production_fettling", icon: "fa-gavel", desc: "Fettling process status and operator logs." },
                    { name: "Finish Goods Report", action: "casting_management.action_production_finish_goods", icon: "fa-check-circle-o", desc: "Final inspected casting inventory." },
                    { name: "First Stage Inspection Report", action: "casting_management.action_production_first_stage_inspection", icon: "fa-eye", desc: "Initial inspection check sheet." },
                    { name: "Furnace Lining Report", action: "casting_management.action_production_furnace_lining", icon: "fa-shield", desc: "Lining life and patching logs of furnaces." },
                    { name: "Galvanize Report", action: "casting_management.action_production_galvanize", icon: "fa-sun-o", desc: "Galvanizing treatment logs." },
                    { name: "Grade Wise Production Chart", action: "casting_management.action_production_grade_wise", icon: "fa-bar-chart", desc: "Metal grade production distribution." },
                    { name: "Grinder Report", action: "casting_management.action_production_grinder", icon: "fa-cogs", desc: "Grinding work logs and output details." },
                    { name: "Heat Code Transaction", action: "casting_management.action_production_heat_code_trans", icon: "fa-exchange", desc: "Transaction history for heat codes." },
                    { name: "Heat Treatment Report", action: "casting_management.action_production_heat_treatment", icon: "fa-fire", desc: "Annealing, normalizing & tempering cycles." },
                    { name: "Highest And No Rejection Chart", action: "casting_management.action_production_highest_rejection", icon: "fa-pie-chart", desc: "Compare clean vs rejected batches." },
                    { name: "Itemwise Production Report", action: "casting_management.action_production_itemwise", icon: "fa-list-ol", desc: "Casting item quantity logs." },
                    { name: "Knockout Report", action: "casting_management.action_production_knockout", icon: "fa-legal", desc: "Pouring knockout weight and timing logs." },
                    { name: "Machining Report", action: "casting_management.action_production_machining", icon: "fa-scissors", desc: "Machining process operations." },
                    { name: "Mechanical Analysis Report", action: "casting_management.action_production_mechanical_analysis", icon: "fa-wrench", desc: "Hardness, UTS, and elongation records." },
                    { name: "Melting Summary Report", action: "casting_management.action_production_melting_summary", icon: "fa-fire-extinguisher", desc: "Charge, scrap & chemical additives summary." },
                    { name: "Micro Structure Analysis Report", action: "casting_management.action_production_micro_structure", icon: "fa-search-plus", desc: "Pearlite, ferrite & nodularity analysis." },
                    { name: "Moldline Wise Production Analysis", action: "casting_management.action_production_moldline_wise", icon: "fa-align-left", desc: "Molding line production efficiency." },
                    { name: "Month Wise Loss(%)", action: "casting_management.action_production_month_wise_loss", icon: "fa-percent", desc: "Monthly production loss percentage trends." },
                    { name: "Month Wise Production Detail Report", action: "casting_management.action_production_month_wise_detail", icon: "fa-calendar", desc: "Detailed breakdown of monthly output." },
                    { name: "OEE Report", action: "casting_management.action_production_oee", icon: "fa-tachometer", desc: "Overall Equipment Effectiveness metrics." },
                    { name: "Oil Deeping Report", action: "casting_management.action_production_oil_deeping", icon: "fa-tint", desc: "Rust preventive oil dipping logs." },
                    { name: "Painting Report", action: "casting_management.action_production_painting", icon: "fa-paint-brush", desc: "Final painting finish records." },
                    { name: "Pending Production", action: "casting_management.action_production_pending_production", icon: "fa-hourglass-half", desc: "List of pending casting orders." },
                    { name: "Pending Production Processes", action: "casting_management.action_production_pending_processes", icon: "fa-spinner", desc: "Work in progress operations pending." },
                    { name: "Power Factor Report", action: "casting_management.action_production_power_factor", icon: "fa-bolt", desc: "Melting furnace electrical power factor logs." },
                    { name: "Production Difference", action: "casting_management.action_production_difference", icon: "fa-balance-scale", desc: "Target vs. actual production variance." },
                    { name: "Production Report", action: "casting_management.action_production_production_report", icon: "fa-clipboard", desc: "Daily casting shop production sheets." },
                    { name: "Production Summary", action: "casting_management.action_production_production_summary", icon: "fa-list-alt", desc: "High-level summary of total casted weight." },
                    { name: "Production Target Vs Actual Report", action: "casting_management.action_production_target_vs_actual", icon: "fa-crosshairs", desc: "Target vs actual weight comparisons." },
                    { name: "Production Vs Dispatch", action: "casting_management.action_production_production_vs_dispatch", icon: "fa-truck", desc: "Compare produced quantities with shipped ones." },
                    { name: "Second Stage Inspection Report", action: "casting_management.action_production_second_stage_inspection", icon: "fa-check-square-o", desc: "Final pre-dispatch quality checks." },
                    { name: "Shotblast Report", action: "casting_management.action_production_shotblast", icon: "fa-magic", desc: "Shotblasting machine runs and times." },
                    { name: "Standard Recipe Vs Actual Material Consumption Report", action: "casting_management.action_production_standard_recipe_cons", icon: "fa-cutlery", desc: "Standard recipe target vs actual raw materials." },
                    { name: "Visual Inspection Report", action: "casting_management.action_production_visual_inspection", icon: "fa-eye-slash", desc: "Visual defects and surface checks." }
                ]
            },
            {
                id: "rejection",
                name: "Rejections",
                icon: "fa-ban",
                class: "cat-rejection",
                color: "#c0392b",
                reports: [
                    { name: "Casting Wise Rejection", action: "casting_management.action_rejection_casting_wise", icon: "fa-thumbs-down", desc: "Defects categorized by casting." },
                    { name: "Core Rejection Report", action: "casting_management.action_rejection_core", icon: "fa-minus-square", desc: "Damaged cores details." },
                    { name: "Customer Rejection Report", action: "casting_management.action_rejection_customer", icon: "fa-frown-o", desc: "Items rejected at customer ends." },
                    { name: "Job Work Rejection", action: "casting_management.action_rejection_job_work", icon: "fa-unlink", desc: "Outsourced machining rejections." },
                    { name: "On Hold Reason Wise Rejection", action: "casting_management.action_rejection_on_hold", icon: "fa-pause", desc: "Quality hold lists and reasons." },
                    { name: "Operator Wise Casting Rejection Report", action: "casting_management.action_rejection_operator_wise", icon: "fa-user-times", desc: "Caster/molder defect tracking." },
                    { name: "Process Wise Rejection Report", action: "casting_management.action_rejection_process_wise", icon: "fa-cogs", desc: "Defects broken by process stages." },
                    { name: "Reason Wise Rejection", action: "casting_management.action_rejection_reason_wise", icon: "fa-question-circle", desc: "Root causes analysis of rejections." },
                    { name: "Rejection Against Inspection Report", action: "casting_management.action_rejection_against_inspection", icon: "fa-search-minus", desc: "Inspectors rejection reports." },
                    { name: "Rejection Pareto Chart", action: "casting_management.action_rejection_pareto", icon: "fa-line-chart", desc: "Pareto analysis of defect codes." },
                    { name: "Rejection Report", action: "casting_management.action_rejection_report", icon: "fa-trash", desc: "Detailed rejections ledger." },
                    { name: "Rejection Summary", action: "casting_management.action_rejection_summary", icon: "fa-file-excel-o", desc: "Rejection percentage summaries." },
                    { name: "Sand Type Wise Rejection", action: "casting_management.action_rejection_sand_type_client", icon: "fa-hourglass", desc: "Defects linked to sand types used." },
                    { name: "Shell Rejection Report", action: "casting_management.action_shell_rejection_report", icon: "fa-window-close-o", desc: "Shell core/molding rejections." }
                ]
            },
            {
                id: "jobwork",
                name: "Job Work",
                icon: "fa-handshake-o",
                class: "cat-jobwork",
                color: "#d35400",
                reports: [
                    { name: "Casting Transaction For Jobwork", action: "casting_management.action_jobwork_casting_transaction", icon: "fa-truck", desc: "Job work items issued/received." },
                    { name: "ITC Report", action: "casting_management.action_jobwork_itc_report", icon: "fa-university", desc: "Input Tax Credit reconciliation log." },
                    { name: "Job Out Performance", action: "casting_management.action_jobwork_out_performance", icon: "fa-area-chart", desc: "Subcontractor delivery rates." },
                    { name: "Jobwork Payment Report", action: "casting_management.action_jobwork_payment", icon: "fa-credit-card", desc: "Awaiting payments/processing bills." },
                    { name: "Material Consumption At Jobwork", action: "casting_management.action_jobwork_material_consumption", icon: "fa-fire", desc: "Additives/scrap sent to contractors." },
                    { name: "Pending Job Work Status", action: "casting_management.action_jobwork_pending_status", icon: "fa-hourglass-start", desc: "Quantities pending at subcontracting." }
                ]
            },
            {
                id: "sales",
                name: "Sales",
                icon: "fa-line-chart",
                class: "cat-sales",
                color: "#7b3fa0",
                reports: [
                    { name: "Casting Dispatch Report", action: "casting_management.action_sales_casting_dispatch", icon: "fa-truck", desc: "Details of all dispatched casting items." },
                    { name: "Customer Tonnage Report", action: "casting_management.action_sales_customer_tonnage", icon: "fa-anchor", desc: "Shipped tonnage grouped by customer." },
                    { name: "Customerwise Sales Comparison", action: "casting_management.action_sales_customerwise_comparison", icon: "fa-users", desc: "Compare sales performance across customers." },
                    { name: "Dispatch Advice Pending Report", action: "casting_management.action_sales_dispatch_advice_pending", icon: "fa-hourglass-start", desc: "Pending dispatch requests and status." },
                    { name: "Dispatch Details Report", action: "casting_management.action_sales_dispatch_details", icon: "fa-file-text-o", desc: "Item-wise shipping details." },
                    { name: "Dispatch Vs Return Report", action: "casting_management.action_sales_dispatch_vs_return", icon: "fa-exchange", desc: "Sales dispatch returns analytics." },
                    { name: "Export Summary", action: "casting_management.action_sales_export_summary", icon: "fa-globe", desc: "International/export shipments details." },
                    { name: "Gstr-1 Hsn/sac Summary", action: "casting_management.action_sales_gstr1_hsn", icon: "fa-percent", desc: "GSTR-1 tax compliance summary." },
                    { name: "Invoice Report", action: "casting_management.action_sales_invoice_report", icon: "fa-calculator", desc: "Detailed customer invoicing history." },
                    { name: "Item Wise Sales Detail", action: "casting_management.action_sales_itemwise_detail", icon: "fa-list", desc: "Product-wise sales quantities." },
                    { name: "Metal Group Wise Sales Chart", action: "casting_management.action_sales_metal_group_wise", icon: "fa-bar-chart", desc: "Sales distributed by metal grades." },
                    { name: "Order Vs Sales Chart", action: "casting_management.action_sales_order_vs_sales", icon: "fa-area-chart", desc: "Compare orders booked vs actual invoiced sales." },
                    { name: "Sales Report", action: "casting_management.action_sales_sales_report", icon: "fa-shopping-cart", desc: "Overall sales performance details." },
                    { name: "Sales Vs Return", action: "casting_management.action_sales_sales_vs_return", icon: "fa-undo", desc: "Sales returns ratio and reasons." },
                    { name: "Stock Transfer Report", action: "casting_management.action_sales_stock_transfer", icon: "fa-share-square-o", desc: "Inter-warehouse stock movements." },
                    { name: "Top 10 Sales Items Chart", action: "casting_management.action_sales_top_sales_items", icon: "fa-trophy", desc: "Top products by value and volume." }
                ]
            },
            {
                id: "qc",
                name: "QC",
                icon: "fa-star",
                class: "cat-qc",
                color: "#27ae60",
                reports: [
                    { name: "Supplier Delivery Performance", action: "casting_management.action_qc_supplier_delivery_performance", icon: "fa-star", desc: "QC inbound supplier ratings." }
                ]
            },
            {
                id: "analysis",
                name: "Analysis & Charts",
                icon: "fa-area-chart",
                class: "cat-analysis",
                color: "#2980b9",
                reports: [
                    { name: "Casting Production Trend Chart", action: "casting_management.action_analysis_casting_production_trend", icon: "fa-line-chart", desc: "MOM/YOY production charts." },
                    { name: "Casting Sales Trend Chart", action: "casting_management.action_analysis_casting_sales_trend", icon: "fa-bar-chart", desc: "Sales trend comparison chart." },
                    { name: "Casting Wise Comparison Analysis", action: "casting_management.action_casting_wise_comparison_page", icon: "fa-columns", desc: "Compare production vs target per casting." },
                    { name: "Costing Report", action: "casting_management.action_analysis_costing", icon: "fa-usd", desc: "Metal, additives & power costing metrics." },
                    { name: "Customerwise Comparison (MOM)", action: "casting_management.action_customerwise_mom_page", icon: "fa-users", desc: "MOM sales trends per customer." },
                    { name: "Daily Production Chart", action: "casting_management.action_analysis_daily_production", icon: "fa-calendar", desc: "Day-wise output weight trends." },
                    { name: "Day Wise No Of Heat Chart", action: "casting_management.action_analysis_daywise_heat", icon: "fa-fire", desc: "Number of heats processed daily chart." },
                    { name: "OPD Report", action: "casting_management.action_opd_report_page", icon: "fa-pie-chart", desc: "On Time Delivery performance indexes." },
                    { name: "Power Consumption Report", action: "casting_management.action_analysis_power_consumption", icon: "fa-bolt", desc: "Furnace electricity consumption charts." },
                    { name: "Production Vs Rejection Trend Chart", action: "casting_management.action_analysis_production_vs_rejection", icon: "fa-area-chart", desc: "Visual Clean vs Rejection ratio trends." },
                    { name: "Purchase Amount Trend Chart", action: "casting_management.action_analysis_purchase_amount_trend", icon: "fa-bar-chart", desc: "Monthly purchasing volume values." },
                    { name: "Purchase Price Trend Chart", action: "casting_management.action_analysis_purchase_price_trend", icon: "fa-line-chart", desc: "Price commodity index movement." },
                    { name: "Sales Amount Trend Chart", action: "casting_management.action_analysis_sales_amount_trend", icon: "fa-money", desc: "Billing trends per month." }
                ]
            },
            {
                id: "logs",
                name: "System Logs",
                icon: "fa-file-text-o",
                class: "cat-logs",
                color: "#8e44ad",
                reports: [
                    { name: "Email Log", action: "casting_management.action_logs_email", icon: "fa-envelope", desc: "Email sending status and history." },
                    { name: "Notification Log", action: "casting_management.action_logs_notification", icon: "fa-bell", desc: "In-app notifications audit log." },
                    { name: "Reminder Log", action: "casting_management.action_logs_reminder", icon: "fa-clock-o", desc: "Auto-scheduler reminders log." },
                    { name: "Sender Confirmation Log", action: "casting_management.action_logs_sender_confirmation", icon: "fa-check", desc: "Document sendings confirmation log." },
                    { name: "User Log History", action: "casting_management.action_user_log_history_page", icon: "fa-user-secret", desc: "User audit trails and logins." }
                ]
            },
            {
                id: "maintenance",
                name: "Maintenance",
                icon: "fa-wrench",
                class: "cat-maintenance",
                color: "#27ae60",
                reports: [
                    { name: "Breakdown Report", action: "casting_management.action_maintenance_breakdown", icon: "fa-cogs", desc: "Equipment failure breakdowns and repair times." },
                    { name: "Equipment Pareto Analysis", action: "casting_management.action_maintenance_equipment_pareto", icon: "fa-pie-chart", desc: "Pareto chart of high downtime machines." },
                    { name: "MTTR MTBF MTTF Report", action: "casting_management.action_maintenance_mttr_mtbf", icon: "fa-calculator", desc: "Mean Time to Repair/Failure indicators." }
                ]
            }
        ];
    }

    // Dynamic filtering based on search query and category tab
    getFilteredCategories() {
        const query = this.state.searchQuery.toLowerCase().trim();
        const active = this.state.activeCategory;

        return this.categories
            .map((cat) => {
                // If a tab is active and doesn't match this category, skip
                if (active !== "all" && cat.id !== active) {
                    return null;
                }

                // Filter reports inside the category
                const filteredReports = cat.reports.filter((rep) => {
                    const matchName = rep.name.toLowerCase().includes(query);
                    const matchDesc = rep.desc && rep.desc.toLowerCase().includes(query);
                    return matchName || matchDesc;
                });

                if (filteredReports.length === 0) {
                    return null;
                }

                return {
                    ...cat,
                    reports: filteredReports
                };
            })
            .filter(Boolean);
    }

    // Count reports in database or local state for display
    getReportsCount() {
        let count = 0;
        this.categories.forEach(cat => {
            count += cat.reports.length;
        });
        return count;
    }

    // Set category focus
    setCategory(catId) {
        this.state.activeCategory = catId;
    }

    // Trigger action in Odoo
    openReport(report) {
        this.action.doAction(report.action);
    }
}

registry.category("actions").add(
    "casting_management.reports_directory",
    ReportsDirectory
);

export default ReportsDirectory;
