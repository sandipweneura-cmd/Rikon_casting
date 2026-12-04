/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { registerReportExport } from "./report_exporter";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

class CastingStockSummary extends Component {
    static template = "casting_management.CastingStockSummary";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");

        // Calculate default range matching the screenshot: 01 Jul 2026 to 31 Jul 2026
        const today = new Date();
        const y = today.getFullYear();
        const defaultFrom = `${y}-07-01`;
        const defaultTo = `${y}-07-31`;

        this.state = useState({
            rows: [],
            loading: true,
            error: null,
            searchQuery: "",
            dateFrom: defaultFrom,
            dateTo: defaultTo,
        });

        onWillStart(() => this._loadData());
    }

    async _loadData() {
        this.state.loading = true;
        this.state.error = null;
        try {
            const result = await this.orm.call(
                "casting.stock.summary.report",
                "get_stock_summary_data",
                [this.state.dateFrom, this.state.dateTo]
            );
            this.state.rows = (result || []).map((r, idx) => ({
                ...r,
                sr_no: idx + 1,
            }));
        } catch (e) {
            this.state.error = "Failed to load stock summary: " + (e.message || String(e));
        }
        this.state.loading = false;
    }

    async onFilterChange() {
        await this._loadData();
    }

    get filteredRows() {
        const q = (this.state.searchQuery || "").toLowerCase().trim();
        if (!q) return this.state.rows;
        return this.state.rows.filter(r =>
            (r.name || "").toLowerCase().includes(q) ||
            (r.code || "").toLowerCase().includes(q)
        ).map((r, idx) => ({
            ...r,
            sr_no: idx + 1,
        }));
    }

    get formattedDateFrom() {
        if (!this.state.dateFrom) return "";
        const d = new Date(this.state.dateFrom);
        return d.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' });
    }

    get formattedDateTo() {
        if (!this.state.dateTo) return "";
        const d = new Date(this.state.dateTo);
        return d.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' });
    }

    get totals() {
        const rows = this.filteredRows;
        return {
            opening:            rows.reduce((s, r) => s + (r.opening || 0), 0),
            order_qty:          rows.reduce((s, r) => s + (r.order_qty || 0), 0),
            prod_qty:           rows.reduce((s, r) => s + (r.prod_qty || 0), 0),
            inhouse_rej:        rows.reduce((s, r) => s + (r.inhouse_rej || 0), 0),
            cust_rej:           rows.reduce((s, r) => s + (r.cust_rej || 0), 0),
            ok_qty:             rows.reduce((s, r) => s + (r.ok_qty || 0), 0),
            pending_production: rows.reduce((s, r) => s + (r.pending_production || 0), 0),
            dispatch:           rows.reduce((s, r) => s + (r.dispatch || 0), 0),
            closing:            rows.reduce((s, r) => s + (r.closing || 0), 0),
            pending_dispatch:   rows.reduce((s, r) => s + (r.pending_dispatch || 0), 0),
            closing_value:      rows.reduce((s, r) => s + (r.closing_value || 0), 0),
        };
    }

    _fmt(v, dec = 0) {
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

registerReportExport(CastingStockSummary, "Stock Summary Report");

registry.category("actions").add(
    "casting_management.action_stores_stock_summary_page",
    CastingStockSummary
);
