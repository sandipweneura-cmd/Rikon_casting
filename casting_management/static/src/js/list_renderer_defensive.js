/** @odoo-module **/

import { ListRenderer } from "@web/views/list/list_renderer";
import { patch } from "@web/core/utils/patch";
import { session } from "@web/session";
import { user } from "@web/core/user";
import { onWillStart, useEffect, useState } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { download } from "@web/core/network/download";

function exportTableToExcel(table, reportName, companyName) {
    const sheetName = reportName.substring(0, 31).replace(/[\\/?*\[\]]/g, "");

    let html = `
        <html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel" xmlns="http://www.w3.org/TR/REC-html40">
        <head>
            <!--[if gte mso 9]>
            <xml>
                <x:ExcelWorkbook>
                    <x:ExcelWorksheets>
                        <x:ExcelWorksheet>
                            <x:Name>${sheetName}</x:Name>
                            <x:WorksheetOptions>
                                <x:DisplayGridlines/>
                            </x:WorksheetOptions>
                        </x:ExcelWorksheet>
                    </x:ExcelWorksheets>
                </x:ExcelWorkbook>
            </xml>
            <![endif]-->
            <meta charset="utf-8"/>
            <style>
                table { border-collapse: collapse; }
                th { background-color: #2b5876; color: white; font-weight: bold; border: 1px solid #dee2e6; text-align: center; font-family: Arial, sans-serif; font-size: 10pt; }
                td { border: 1px solid #dee2e6; font-family: Arial, sans-serif; font-size: 9pt; }
                .company-title { font-size: 16pt; font-weight: bold; color: #2b5876; font-family: Arial, sans-serif; }
                .report-title { font-size: 13pt; font-weight: bold; font-family: Arial, sans-serif; }
                .header-meta { font-size: 9pt; color: #555555; font-family: Arial, sans-serif; }
            </style>
        </head>
        <body>
            <table>
                <tr><td colspan="6" class="company-title">${companyName}</td></tr>
                <tr><td colspan="6" class="report-title">${reportName}</td></tr>
                <tr><td colspan="6" class="header-meta">Generated on: ${new Date().toLocaleDateString('en-GB')}</td></tr>
                <tr><td colspan="6"></td></tr>
            </table>
            ${table.outerHTML}
        </body>
        </html>
    `;

    const blob = new Blob([html], { type: "application/vnd.ms-excel;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${reportName.replace(/\s+/g, "_")}_${new Date().toISOString().slice(0, 10)}.xls`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

patch(ListRenderer.prototype, {
    setup() {
        super.setup();
        const list = this.props.list;
        if (list && list.resModel === "purchase.order.line" && list.model && list.model.root && list.model.root.resModel === "purchase.order") {
            let originalProps = this.props;
            const proxies = new WeakMap();

            const getListProxy = (rawList) => {
                if (!rawList) return rawList;
                if (proxies.has(rawList)) {
                    return proxies.get(rawList);
                }
                const proxy = new Proxy(rawList, {
                    get(target, prop) {
                        if (prop === "records") {
                            const allRecords = target.records || [];
                            if (!rawList.domain || !rawList.domain.length) {
                                return allRecords;
                            }
                            return allRecords.filter(record => {
                                for (const condition of rawList.domain) {
                                    if (Array.isArray(condition) && condition.length === 3) {
                                        const [field, op, value] = condition;
                                        if (field in record.data) {
                                            const recValue = record.data[field];
                                            if (op === "=" && recValue !== value) {
                                                return false;
                                            }
                                            if (op === "!=" && recValue === value) {
                                                return false;
                                            }
                                        }
                                    }
                                }
                                return true;
                            });
                        }
                        const val = target[prop];
                        if (typeof val === "function") {
                            return val.bind(target);
                        }
                        return val;
                    }
                });
                proxies.set(rawList, proxy);
                return proxy;
            };

            Object.defineProperty(this, "props", {
                get() {
                    return new Proxy(originalProps, {
                        get(target, prop) {
                            if (prop === "list") {
                                return getListProxy(target.list);
                            }
                            return target[prop];
                        }
                    });
                },
                set(val) {
                    originalProps = val;
                },
                configurable: true
            });
        }

        // Initialize state for List View company details
        this.state = useState({
            companyName: user.activeCompany?.name || session.company?.name || session.company_name || "mCast Foundry",
            companyAddress: "",
            companyEmail: "",
            companyPhone: "",
            companyGstin: "",
        });

        // Resolve ORM service synchronously in setup()
        let orm = null;
        try {
            orm = this.orm || useService("orm");
        } catch (e) {
            console.warn("Could not load ORM service in ListRenderer setup: ", e);
        }

        onWillStart(async () => {
            try {
                const compId = user.activeCompany?.id || session.company_id || 1;
                if (orm && compId) {
                    const compData = await orm.searchRead(
                        "res.company",
                        [["id", "=", compId]],
                        ["name", "street", "street2", "city", "phone", "email", "vat"]
                    );
                    if (compData && compData.length > 0) {
                        const c = compData[0];
                        this.state.companyName = c.name || this.state.companyName;
                        this.state.companyAddress = [c.street, c.street2, c.city].filter(Boolean).join(", ");
                        this.state.companyEmail = c.email || "";
                        this.state.companyPhone = c.phone || "";
                        this.state.companyGstin = c.vat || "";
                    }
                }
            } catch (err) {
                console.error("Failed to load company details for ListRenderer: ", err);
            }
        });

        useEffect(() => {
            if (this.props.list?.resModel !== "casting.master.report") {
                return;
            }
            const table = this.tableRef?.el || this.root?.el?.querySelector("table.o_list_table");
            if (!table) {
                return;
            }
            table.style.tableLayout = "auto";
            table.querySelectorAll("thead tr th").forEach((th) => {
                th.style.whiteSpace = "normal";
                th.style.overflow = "visible";
                th.style.verticalAlign = "middle";
                const flexDiv = th.querySelector("div.d-flex");
                if (flexDiv) {
                    flexDiv.style.whiteSpace = "normal";
                    flexDiv.style.justifyContent = "center";
                }
                th.querySelectorAll("span.text-truncate, span").forEach((sp) => {
                    sp.classList.remove("text-truncate");
                    sp.style.whiteSpace = "normal";
                    sp.style.overflow = "visible";
                    sp.style.textOverflow = "clip";
                    sp.style.lineHeight = "1.25";
                    sp.style.textAlign = "center";
                });
            });
            table.querySelectorAll("tbody tr.o_data_row td.o_list_char, tbody tr.o_data_row td.o_list_many2one, tbody tr.o_data_row td.o_list_text").forEach((td) => {
                td.style.whiteSpace = "normal";
                td.style.overflow = "visible";
                td.style.textOverflow = "clip";
                td.style.wordBreak = "break-word";
                td.querySelectorAll("span").forEach((sp) => {
                    sp.style.whiteSpace = "normal";
                    sp.style.overflow = "visible";
                    sp.style.textOverflow = "clip";
                });
            });
        });
    },

    async exportExcel() {
        if (this.props.list?.resModel === "casting.master.report") {
            const selectedIds = this.props.list.selection?.map((r) => r.resId).filter(Boolean) || [];
            const domain = this.props.list.domain || [];
            await download({
                url: "/casting_management/export_casting_master_xlsx",
                data: {
                    data: JSON.stringify({
                        ids: selectedIds.length ? selectedIds : false,
                        domain,
                    }),
                },
            });
            return;
        }
        const rootEl = this.root?.el || this.el;
        let table = rootEl ? rootEl.querySelector("table") : null;
        if (!table) {
            table = document.querySelector("table");
        }
        if (table) {
            const compName = this.state.companyName || "mCast Foundry";
            const repName = this.env.config?.getDisplayName() || "Casting Report";
            exportTableToExcel(table, repName, compName);
        } else {
            alert("No data table found to export!");
        }
    },

    exportPDF() {
        window.print();
    },

    get reportName() {
        return this.env.config?.getDisplayName() || "Casting Report";
    },

    get currentDate() {
        return new Date().toLocaleDateString('en-GB');
    },

    get showExportHeaders() {
        const rootEl = this.root?.el || this.el;
        if (!rootEl) {
            return false;
        }
        if (rootEl.closest('.o_form_view, .o_field_x2many, .o_field_one2many, .o_field_many2many, .o_form_sheet')) {
            return false;
        }
        return true;
    },

    isSortable(column) {
        const { hasLabel, name, options } = column;
        if (!this.fields || !name || !this.fields[name]) {
            return false;
        }
        const { sortable } = this.fields[name];
        return (sortable || (options && options.allow_order)) && hasLabel;
    },

    isNumericColumn(column) {
        const { name } = column;
        if (!this.fields || !name || !this.fields[name]) {
            return false;
        }
        const { type } = this.fields[name];
        return ["float", "integer", "monetary"].includes(type);
    },

    onCellKeydownEditMode(hotkey, record, ...args) {
        if (!record) {
            return;
        }
        return super.onCellKeydownEditMode(hotkey, record, ...args);
    }
});
