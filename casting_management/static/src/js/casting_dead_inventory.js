/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { registerReportExport } from "./report_exporter";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

class CastingDeadInventory extends Component {
    static template = "casting_management.CastingDeadInventory";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");

        this.state = useState({
            rows: [],
            loading: true,
            error: null,
            searchQuery: "",
            daysLimit: 30,
        });

        onWillStart(() => this._loadData());
    }

    async _loadData() {
        this.state.loading = true;
        this.state.error = null;
        try {
            const limit = parseInt(this.state.daysLimit) || 30;
            const result = await this.orm.call(
                "casting.dead.inventory.report",
                "get_dead_inventory_data",
                [limit]
            );
            this.state.rows = (result || []).map((r, idx) => ({
                ...r,
                sr_no: idx + 1,
            }));
        } catch (e) {
            this.state.error = "Failed to load dead inventory: " + (e.message || String(e));
        }
        this.state.loading = false;
    }

    async onDaysChange(ev) {
        this.state.daysLimit = ev.target.value;
        await this._loadData();
    }

    get filteredRows() {
        const q = (this.state.searchQuery || "").toLowerCase().trim();
        if (!q) return this.state.rows;
        return this.state.rows.filter(r =>
            (r.item_name || "").toLowerCase().includes(q) ||
            (r.item_code || "").toLowerCase().includes(q)
        ).map((r, idx) => ({
            ...r,
            sr_no: idx + 1,
        }));
    }

    get totalStock() {
        return this.filteredRows.reduce((s, r) => s + (r.stock || 0), 0);
    }

    _fmt(v, dec = 0) {
        if (!v && v !== 0) return "—";
        return Number(v).toLocaleString("en-IN", {
            minimumFractionDigits: dec,
            maximumFractionDigits: dec,
        });
    }
}

registerReportExport(CastingDeadInventory, "Dead Inventory Report");

registry.category("actions").add(
    "casting_management.action_stores_dead_inventory_page",
    CastingDeadInventory
);
