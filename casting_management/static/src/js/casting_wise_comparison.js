/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { registerReportExport } from "./report_exporter";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

const MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
];

class CastingWiseComparison extends Component {
    static template = "casting_management.CastingWiseComparison";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.state = useState({
            rows: [],       // [{ casting_id, casting_name, casting_code, months: { 'Apr/2026': { prod_qty, ... } } }]
            months: [],     // ordered list of month labels e.g. ['Apr/2026', 'May/2026']
            loading: true,
            error: null,
            searchQuery: "",
            yearFilter: String(new Date().getFullYear()),
        });
        onWillStart(() => this._loadData());
    }

    // ── helpers ─────────────────────────────────────────────────────────────

    _monthLabel(year, month) {
        return `${MONTH_NAMES[month - 1].substring(0, 3)}/${year}`;
    }

    _sortedMonthLabels(labelSet) {
        // Sort chronologically: year first, then month index
        return [...labelSet].sort((a, b) => {
            const [mA, yA] = a.split("/");
            const [mB, yB] = b.split("/");
            const y = parseInt(yA) - parseInt(yB);
            if (y !== 0) return y;
            return MONTH_NAMES.findIndex(m => m.startsWith(mA)) -
                   MONTH_NAMES.findIndex(m => m.startsWith(mB));
        });
    }

    _emptyMonth() {
        return {
            prod_qty: 0, prod_wt: 0,
            rej_qty: 0, rej_wt: 0,
            cust_rej_qty: 0, cust_rej_wt: 0,
            dispatch_qty: 0, dispatch_wt: 0,
            total_amount: 0,
        };
    }

    _fmt(v, dec = 2) {
        if (v === undefined || v === null || v === 0) return "—";
        return Number(v).toLocaleString("en-IN", {
            minimumFractionDigits: dec,
            maximumFractionDigits: dec,
        });
    }

    _fmtAmt(v) {
        if (!v) return "—";
        return "₹" + Number(v).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    }

    // ── data loading ─────────────────────────────────────────────────────────

    async _loadData() {
        this.state.loading = true;
        this.state.error = null;
        try {
            const yr = parseInt(this.state.yearFilter) || new Date().getFullYear();

            // 1) Production data (monthly, casting-wise)
            const prodData = await this.orm.call(
                "casting.wise.comparison.report",
                "get_comparison_data",
                [yr]
            );

            this.state.months = prodData.months || [];
            this.state.rows = prodData.rows || [];
        } catch (e) {
            this.state.error = "Failed to load data: " + (e.message || String(e));
        }
        this.state.loading = false;
    }

    async onYearChange(ev) {
        this.state.yearFilter = ev.target.value;
        await this._loadData();
    }

    get filteredRows() {
        const q = (this.state.searchQuery || "").toLowerCase().trim();
        if (!q) return this.state.rows;
        return this.state.rows.filter(r =>
            (r.casting_name || "").toLowerCase().includes(q) ||
            (r.casting_code || "").toLowerCase().includes(q)
        );
    }

    get availableYears() {
        const cur = new Date().getFullYear();
        const years = [];
        for (let y = cur; y >= cur - 5; y--) years.push(String(y));
        return years;
    }
}

registerReportExport(CastingWiseComparison, "Casting Wise Comparison Report");

registry.category("actions").add("casting_management.action_analysis_casting_comparison", CastingWiseComparison);
