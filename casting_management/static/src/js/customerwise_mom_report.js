/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { registerReportExport } from "./report_exporter";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

class CustomerWiseMomReport extends Component {
    static template = "casting_management.CustomerWiseMomReport";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.state = useState({
            rows: [],
            months: [],
            loading: true,
            error: null,
            searchQuery: "",
            yearFilter: String(new Date().getFullYear()),
            selectedMonth: "all",
        });
        onWillStart(() => this._loadData());
    }

    async _loadData() {
        this.state.loading = true;
        this.state.error = null;
        try {
            const result = await this.orm.call(
                "casting.customerwise.mom.report",
                "get_mom_data",
                [parseInt(this.state.yearFilter)]
            );
            this.state.months = result.months || [];
            this.state.rows = (result.rows || []).map((r, i) => ({ ...r, sr_no: i + 1 }));
            this.state.selectedMonth = "all";
        } catch (e) {
            this.state.error = "Failed to load data: " + (e.message || String(e));
        }
        this.state.loading = false;
    }

    async onYearChange(ev) {
        this.state.yearFilter = ev.target.value;
        await this._loadData();
    }

    onMonthChange(ev) {
        this.state.selectedMonth = ev.target.value;
    }

    get filteredRows() {
        let rows = this.state.rows;
        // Filter by month
        if (this.state.selectedMonth !== "all") {
            rows = rows.filter(r => r.month === this.state.selectedMonth);
        }
        // Filter by search
        const q = (this.state.searchQuery || "").toLowerCase().trim();
        if (q) {
            rows = rows.filter(r =>
                (r.customer_name || "").toLowerCase().includes(q)
            );
        }
        return rows.map((r, i) => ({ ...r, sr_no: i + 1 }));
    }

    get availableYears() {
        const cur = new Date().getFullYear();
        const years = [];
        for (let y = cur; y >= cur - 5; y--) years.push(String(y));
        return years;
    }

    // Compute totals for footer
    get totals() {
        const rows = this.filteredRows;
        return {
            pro_qty:      rows.reduce((s, r) => s + (r.pro_qty || 0), 0),
            pro_wt:       rows.reduce((s, r) => s + (r.pro_wt || 0), 0),
            rej_qty:      rows.reduce((s, r) => s + (r.rej_qty || 0), 0),
            rej_wt:       rows.reduce((s, r) => s + (r.rej_wt || 0), 0),
            cust_rej_qty: rows.reduce((s, r) => s + (r.cust_rej_qty || 0), 0),
            cust_rej_wt:  rows.reduce((s, r) => s + (r.cust_rej_wt || 0), 0),
        };
    }

    get totalRejPercent() {
        const t = this.totals;
        const total_rej = t.rej_qty + t.cust_rej_qty;
        return t.pro_qty > 0 ? ((total_rej / t.pro_qty) * 100).toFixed(2) : "—";
    }

    _fmt(v, dec = 2) {
        if (!v && v !== 0) return "—";
        return Number(v).toFixed(dec);
    }
}

registerReportExport(CustomerWiseMomReport, "Customer Wise MoM Report");

registry.category("actions").add(
    "casting_management.action_customerwise_mom_page",
    CustomerWiseMomReport
);
