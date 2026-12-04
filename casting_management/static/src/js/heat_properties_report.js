/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { registerReportExport } from "./report_exporter";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

class HeatPropertiesReport extends Component {
    static template = "casting_management.HeatPropertiesReport";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.state = useState({ records: [], loading: true, reading: "1" });

        onWillStart(async () => {
            await this.loadData();
        });
    }

    async loadData() {
        const records = await this.orm.searchRead(
            "casting.heat.properties.report",
            [],
            [
                "sequence", "heat_no_id", "metal_grade_id",
                "c_val", "si_val", "mn_val", "p_val", "s_val",
                "cr_val", "cu_val", "sn_val", "mg_val", "fe_val",
                "hardness_val", "uts_val", "elongation_val",
                "pearlite_val", "ferrite_val", "nodule_count_val",
                "graphite_type_val", "nodularity_val",
            ],
            {
                order: "id desc",
                context: { reading: this.state.reading }
            }
        );
        this.state.records = records;
        this.state.loading = false;
    }

    async onChangeReading(ev) {
        this.state.reading = ev.target.value;
        this.state.loading = true;
        await this.loadData();
    }

    fmt(val, digits = 4) {
        if (val === false || val === null || val === undefined) return "";
        if (typeof val === "string") return val;
        return parseFloat(val).toFixed(digits);
    }

    getName(field) {
        if (!field) return "";
        return Array.isArray(field) ? field[1] : field;
    }
}

registerReportExport(HeatPropertiesReport, "Heat Properties Report");

registry.category("actions").add(
    "casting_management.heat_properties_report",
    HeatPropertiesReport
);
