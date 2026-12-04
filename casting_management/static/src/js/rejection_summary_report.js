/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { registerReportExport } from "./report_exporter";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

class RejectionSummaryReport extends Component {
    static template = "casting_management.RejectionSummaryReport";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.state = useState({ records: [], loading: true });

        onWillStart(async () => {
            await this.loadData();
        });
    }

    async loadData() {
        const records = await this.orm.searchRead(
            "casting.rejection.summary.report",
            [],
            [
                "heat_no_id", "casting_id", "production_qty", "total_rej_qty",
                "short_pouring", "extra_metal", "cold", "blow_holes", "scar",
                "mould_shift", "shrinkage", "mould_leakage", "fettling_damage",
                "extra_metal_on_core_area"
            ],
            { order: "id desc" }
        );
        this.state.records = records;
        this.state.loading = false;
    }

    fmt(val, digits = 2) {
        if (val === false || val === null || val === undefined) return "";
        if (typeof val === "string") return val;
        return parseFloat(val).toFixed(digits);
    }

    getName(field) {
        if (!field) return "";
        return Array.isArray(field) ? field[1] : field;
    }
}

registerReportExport(RejectionSummaryReport, "Rejection Summary Report");

registry.category("actions").add(
    "casting_management.rejection_summary_report",
    RejectionSummaryReport
);
