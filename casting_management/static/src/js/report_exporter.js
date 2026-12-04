/** @odoo-module **/

import { session } from "@web/session";
import { user } from "@web/core/user";
import { onWillStart } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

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

export function registerReportExport(ComponentClass, reportName) {
    const originalSetup = ComponentClass.prototype.setup;

    ComponentClass.prototype.setup = function () {
        if (originalSetup) {
            originalSetup.call(this);
        }

        if (!this.state) {
            this.state = {};
        }

        // Resolve ORM service synchronously in setup()
        let orm = null;
        try {
            orm = this.orm || useService("orm");
        } catch (e) {
            console.warn("Could not load ORM service in setup: ", e);
        }

        // Company details state attributes
        this.state.companyName = user.activeCompany?.name || session.company?.name || session.company_name || "mCast Foundry";
        this.state.companyAddress = "";
        this.state.companyEmail = "";
        this.state.companyPhone = "";
        this.state.companyGstin = "";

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
                console.error("Failed to load company details: ", err);
            }
        });
    };

    ComponentClass.prototype.exportExcel = function () {
        const rootEl = this.root?.el || this.el;
        let table = rootEl ? rootEl.querySelector("table") : null;
        if (!table) {
            table = document.querySelector("table");
        }
        if (table) {
            const compName = this.state.companyName || "mCast Foundry";
            exportTableToExcel(table, reportName, compName);
        } else {
            alert("No data table found to export!");
        }
    };

    ComponentClass.prototype.exportPDF = function () {
        window.print();
    };

    Object.defineProperty(ComponentClass.prototype, "reportName", {
        get: function () { return reportName; },
        configurable: true
    });

    Object.defineProperty(ComponentClass.prototype, "currentDate", {
        get: function () {
            return new Date().toLocaleDateString('en-GB');
        },
        configurable: true
    });
}
