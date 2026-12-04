/** @odoo-module **/

import { registry } from "@web/core/registry";
import { FloatField, floatField } from "@web/views/fields/float/float_field";
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";

export class MinQtyConfirmField extends FloatField {
    setup() {
        super.setup();
        this.dialogService = useService("dialog");

        const originalUpdate = this.props.record.update.bind(this.props.record);
        this.props.record.update = async (changes, ...args) => {
            const fieldName = this.props.name;
            if (fieldName in changes) {
                const newValue = changes[fieldName];
                const minOrderQty = this.props.record.data.min_order_qty || 0.0;
                if (newValue < minOrderQty && minOrderQty > 0) {
                    return new Promise((resolve) => {
                        this.dialogService.add(ConfirmationDialog, {
                            title: _t("Below Minimum Order Quantity"),
                            body: _t(`The quantity entered (${newValue}) is less than the Minimum Order Quantity (${minOrderQty}) for this product. Do you want to proceed?`),
                            confirm: async () => {
                                await originalUpdate(changes, ...args);
                                resolve();
                            },
                            cancel: () => {
                                resolve();
                            },
                        });
                    });
                }
            }
            return originalUpdate(changes, ...args);
        };
    }
}

registry.category("fields").add("min_qty_confirm", {
    ...floatField,
    component: MinQtyConfirmField,
});
