/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { registerReportExport } from "./report_exporter";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

class UserLogHistory extends Component {
    static template = "casting_management.UserLogHistory";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.state = useState({
            summaryRows: [],
            detailRows: [],
            loading: true,
            error: null,
            selectedDate: null,
            searchUser: "",
        });

        onWillStart(async () => {
            await this._loadData();
        });
    }

    async _loadData(dateFilter = null) {
        this.state.loading = true;
        this.state.error = null;
        try {
            // Load summary data
            const summaryDomain = [];
            const summaryData = await this.orm.searchRead(
                "casting.user.log.summary",
                summaryDomain,
                ["log_date", "max_login"],
                { order: "log_date desc", limit: 100 }
            );
            this.state.summaryRows = summaryData.map((r, idx) => ({
                ...r,
                srno: idx + 1,
            }));

            // Load detail data — optionally filter by date
            const detailDomain = dateFilter
                ? [
                      ["login_date", ">=", dateFilter + " 00:00:00"],
                      ["login_date", "<=", dateFilter + " 23:59:59"],
                  ]
                : [];
            const detailData = await this.orm.searchRead(
                "casting.user.log.detail",
                detailDomain,
                [
                    "user_name",
                    "login_date",
                    "logout_date",
                    "duration",
                    "ip_address",
                    "machine_name",
                ],
                { order: "login_date desc", limit: 500 }
            );
            this.state.detailRows = detailData.map((r, idx) => ({
                ...r,
                srno: idx + 1,
                login_date_fmt: r.login_date
                    ? this._formatDatetime(r.login_date)
                    : "-",
                logout_date_fmt: r.logout_date
                    ? this._formatDatetime(r.logout_date)
                    : "-",
            }));
        } catch (e) {
            this.state.error = "Failed to load data: " + (e.message || e);
        }
        this.state.loading = false;
    }

    _formatDatetime(dt) {
        if (!dt) return "-";
        const d = new Date(dt);
        const pad = (n) => String(n).padStart(2, "0");
        return (
            `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ` +
            `${pad(d.getHours())}:${pad(d.getMinutes())}`
        );
    }

    _formatDate(dt) {
        if (!dt) return "-";
        return String(dt);
    }

    async onDateClick(row) {
        if (this.state.selectedDate === row.log_date) {
            // Deselect — show all
            this.state.selectedDate = null;
            await this._loadData(null);
        } else {
            this.state.selectedDate = row.log_date;
            await this._loadData(row.log_date);
        }
    }

    async onClearFilter() {
        this.state.selectedDate = null;
        await this._loadData(null);
    }

    get filteredDetailRows() {
        const q = (this.state.searchUser || "").toLowerCase().trim();
        if (!q) return this.state.detailRows;
        return this.state.detailRows.filter(
            (r) => r.user_name && r.user_name.toLowerCase().includes(q)
        );
    }
}

registerReportExport(UserLogHistory, "User Log History Report");

registry.category("actions").add("casting_management.action_user_log_history_page", UserLogHistory);
