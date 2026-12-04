/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { registerReportExport } from "./report_exporter";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

class SandTypeRejectionReport extends Component {
    static template = "casting_management.SandTypeRejectionReport";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.state = useState({ records: [], loading: true });

        this.stages = [
            { key: "pouring",   label: "Pouring" },
            { key: "knockout",  label: "Knockout" },
            { key: "fettling",  label: "Fettling" },
            { key: "shotblast", label: "Shotblast" },
            { key: "grinder",   label: "Grinder" },
            { key: "visual",    label: "Visual Inspection" },
            { key: "galvanize", label: "Galvanize" },
            { key: "machining", label: "Machining" },
            { key: "painting",  label: "Painting" },
            { key: "finish",    label: "Finish Goods" },
        ];

        this.fields = [
            "casting_id", "casting_code", "pattern_code",
            "production_qty", "production_weight", "total_weight",
            "pouring_qty", "pouring_weight", "pouring_percent",
            "knockout_qty", "knockout_weight", "knockout_percent",
            "fettling_qty", "fettling_weight", "fettling_percent",
            "shotblast_qty", "shotblast_weight", "shotblast_percent",
            "grinder_qty", "grinder_weight", "grinder_percent",
            "visual_qty", "visual_weight", "visual_percent",
            "galvanize_qty", "galvanize_weight", "galvanize_percent",
            "machining_qty", "machining_weight", "machining_percent",
            "painting_qty", "painting_weight", "painting_percent",
            "finish_qty", "finish_weight", "finish_percent",
            "total_rej_qty", "total_rej_weight", "total_rej_percent",
        ];

        onWillStart(async () => {
            await this.loadData();
        });
    }

    async loadData() {
        const records = await this.orm.searchRead(
            "casting.sand.type.rejection.report",
            [],
            this.fields,
            { order: "casting_id" }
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

registerReportExport(SandTypeRejectionReport, "Sand Type Rejection Report");

registry.category("actions").add(
    "casting_management.sand_type_rejection_report",
    SandTypeRejectionReport
);
