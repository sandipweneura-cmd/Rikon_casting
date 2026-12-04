/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { registerReportExport } from "./report_exporter";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

class CastingOpdReport extends Component {
    static template = "casting_management.CastingOpdReport";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.state = useState({
            rows: [],
            loading: true,
            error: null,
            searchQuery: "",
            yearFilter: String(new Date().getFullYear()),
        });
        onWillStart(() => this._loadData());
    }

    async _loadData() {
        this.state.loading = true;
        this.state.error = null;
        try {
            const result = await this.orm.call(
                "casting.opd.report",
                "get_opd_data",
                [parseInt(this.state.yearFilter)]
            );
            this.state.rows = (result || []).map((r, i) => ({ ...r, sr_no: i + 1 }));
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
            (r.name || "").toLowerCase().includes(q) ||
            (r.code || "").toLowerCase().includes(q)
        ).map((r, i) => ({ ...r, sr_no: i + 1 }));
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
            order_qty: rows.reduce((s, r) => s + (r.order_qty || 0), 0),
            order_wt:  rows.reduce((s, r) => s + (r.order_wt || 0), 0),
            order_val: rows.reduce((s, r) => s + (r.order_val || 0), 0),
            prod_qty:  rows.reduce((s, r) => s + (r.prod_qty || 0), 0),
            prod_wt:   rows.reduce((s, r) => s + (r.prod_wt || 0), 0),
            rej_qty:   rows.reduce((s, r) => s + (r.rej_qty || 0), 0),
            rej_wt:    rows.reduce((s, r) => s + (r.rej_wt || 0), 0),
            stock:     rows.reduce((s, r) => s + (r.stock || 0), 0),
            disp_qty:  rows.reduce((s, r) => s + (r.disp_qty || 0), 0),
            disp_wt:   rows.reduce((s, r) => s + (r.disp_wt || 0), 0),
            disp_amt:  rows.reduce((s, r) => s + (r.disp_amt || 0), 0),
            pend_qty:  rows.reduce((s, r) => s + (r.pend_qty || 0), 0),
            pend_wt:   rows.reduce((s, r) => s + (r.pend_wt || 0), 0),
            pend_amt:  rows.reduce((s, r) => s + (r.pend_amt || 0), 0),
        };
    }

    get totalCompletePercent() {
        const t = this.totals;
        if (t.order_qty > 0) {
            return Math.min(100.0, (t.disp_qty / t.order_qty) * 100.0).toFixed(2);
        }
        return t.disp_qty > 0 ? "100.00" : "0.00";
    }

    _fmt(v, dec = 2) {
        if (!v && v !== 0) return "—";
        return Number(v).toLocaleString("en-IN", {
            minimumFractionDigits: dec,
            maximumFractionDigits: dec,
        });
    }

    _fmtAmt(v) {
        if (!v && v !== 0) return "—";
        return "₹" + Number(v).toLocaleString("en-IN", {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2,
        });
    }
}

registerReportExport(CastingOpdReport, "OPD Report");

registry.category("actions").add(
    "casting_management.action_opd_report_page",
    CastingOpdReport
);
