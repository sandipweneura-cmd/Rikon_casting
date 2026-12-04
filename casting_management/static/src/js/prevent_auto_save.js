/** @odoo-module **/

import { Component, xml } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { FormController } from "@web/views/form/form_controller";
import { patch } from "@web/core/utils/patch";

const PRODUCTION_MODELS = [
    'casting.core.production',
    'casting.core.production.line',
    'casting.molding.production',
    'casting.melting.entry',
    'casting.pouring.entry',
    'casting.production.entry'
];

export class SaveDiscardDialog extends Component {
    static template = xml`
        <Dialog title="props.title || 'Unsaved Changes'">
            <div class="p-3">
                <t t-esc="props.body"/>
            </div>
            <t t-set-slot="footer">
                <button class="btn btn-primary" t-on-click="onSave">Save</button>
                <button class="btn btn-secondary" t-on-click="onDiscard">Discard</button>
                <button class="btn btn-light" t-on-click="onCancel">Cancel</button>
            </t>
        </Dialog>
    `;
    static components = { Dialog };
    static props = {
        title: { type: String, optional: true },
        body: { type: String },
        onSave: { type: Function },
        onDiscard: { type: Function },
        onCancel: { type: Function },
        close: { type: Function },
    };
    onSave() {
        this.props.onSave();
        this.props.close();
    }
    onDiscard() {
        this.props.onDiscard();
        this.props.close();
    }
    onCancel() {
        this.props.onCancel();
        this.props.close();
    }
}

patch(FormController.prototype, {
    beforeVisibilityChange() {
        const resModel = this.model.root.resModel;
        if (PRODUCTION_MODELS.includes(resModel)) {
            // Do not save when switching browser tabs
            return;
        }
        return super.beforeVisibilityChange(...arguments);
    },

    async beforeLeave({ forceLeave } = {}) {
        const resModel = this.model.root.resModel;
        const isDirty = await this.model.root.isDirty();
        if (PRODUCTION_MODELS.includes(resModel) && isDirty && !forceLeave && !this.beforeLeaveHook) {
            this.beforeLeaveHook = true;
            const result = await new Promise((resolve) => {
                this.dialogService.add(SaveDiscardDialog, {
                    title: "Unsaved Changes",
                    body: "There are unsaved changes. Do you want to save them before leaving?",
                    onSave: async () => {
                        try {
                            this.saveConfirmationHook = true;
                            const saved = await this.save({
                                reload: false,
                                onError: (error, options) => this.onSaveError(error, options, true),
                            });
                            this.saveConfirmationHook = false;
                            resolve(saved);
                        } catch (err) {
                            this.saveConfirmationHook = false;
                            resolve(false);
                        }
                    },
                    onDiscard: () => {
                        this.model.root.discard();
                        resolve(true);
                    },
                    onCancel: () => {
                        resolve(false);
                    }
                });
            });
            this.beforeLeaveHook = false;
            return result;
        }
        return super.beforeLeave(...arguments);
    },

    async save(params) {
        const resModel = this.model.root.resModel;
        if (PRODUCTION_MODELS.includes(resModel) && !this.saveConfirmationHook) {
            this.saveConfirmationHook = true;
            const result = await new Promise((resolve) => {
                this.dialogService.add(ConfirmationDialog, {
                    title: "Save Record",
                    body: "Are you sure you want to save this record?",
                    confirmLabel: "Yes",
                    cancelLabel: "No",
                    confirm: async () => {
                        try {
                            const saved = await super.save(...arguments);
                            resolve(saved);
                        } catch (err) {
                            resolve(false);
                        }
                    },
                    cancel: () => {
                        resolve(false);
                    }
                });
            });
            this.saveConfirmationHook = false;
            return result;
        }
        
        return await super.save(...arguments);
    }
});
