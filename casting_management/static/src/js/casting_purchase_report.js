/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { registerReportExport } from "./report_exporter";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

class CastingPurchaseReport extends Component {
    static template = "casting_management.CastingPurchaseReport";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        
        // Calculate default date range
        const today = new Date();
        const y = today.getFullYear();
        // Default to July 1st of previous year to July 31st of current/next year to match the user's screenshot
        const defaultFrom = `${y - 1}-07-01`;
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
                "casting.purchase.report",
                "get_purchase_report_data",
                [this.state.dateFrom, this.state.dateTo]
            );
            this.state.rows = (result || []).map((r, idx) => ({
                ...r,
                sr_no: idx + 1,
            }));
        } catch (e) {
            this.state.error = "Failed to load purchase report data: " + (e.message || String(e));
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
            (r.party_name || "").toLowerCase().includes(q) ||
            (r.party_gstin || "").toLowerCase().includes(q) ||
            (r.voucher_no || "").toLowerCase().includes(q) ||
            (r.item_name || "").toLowerCase().includes(q)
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

    // Grand totals
    get totals() {
        const rows = this.filteredRows;
        return {
            qty: rows.reduce((s, r) => s + (r.qty || 0), 0),
            total_amount: rows.reduce((s, r) => s + (r.total_amount || 0), 0),
            total_taxes: rows.reduce((s, r) => s + (r.total_taxes || 0), 0),
            total_item_value: rows.reduce((s, r) => s + (r.total_item_value || 0), 0),
            taxable_value: rows.reduce((s, r) => s + (r.taxable_value || 0), 0),
            cgst_amount: rows.reduce((s, r) => s + (r.cgst_amount || 0), 0),
            sgst_amount: rows.reduce((s, r) => s + (r.sgst_amount || 0), 0),
            igst_amount: rows.reduce((s, r) => s + (r.igst_amount || 0), 0),
            voucher_invoice_amount: rows.reduce((s, r) => s + (r.voucher_invoice_amount || 0), 0),
        };
    }

    _fmt(v, dec = 2) {
        if (!v && v !== 0) return "—";
        return Number(v).toLocaleString("en-IN", {
            minimumFractionDigits: dec,
            maximumFractionDigits: dec,
        });
    }
}

registerReportExport(CastingPurchaseReport, "Purchase Report");

registry.category("actions").add(
    "casting_management.action_purchase_report_page",
    CastingPurchaseReport
);
