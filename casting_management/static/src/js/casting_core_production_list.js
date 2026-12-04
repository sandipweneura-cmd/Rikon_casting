/** @odoo-module **/

import { listView } from "@web/views/list/list_view";
import { ListController } from "@web/views/list/list_controller";
import { registry } from "@web/core/registry";

class CastingCoreProductionListController extends ListController {
    async openRecord(record) {
        const productionId = record.data.production_id;
        let resId = null;
        if (Array.isArray(productionId)) {
            resId = productionId[0];
        } else if (productionId && typeof productionId === 'object') {
            resId = productionId.id || productionId.res_id;
        } else {
            resId = productionId;
        }
        
        if (resId) {
            this.actionService.doAction({
                type: 'ir.actions.act_window',
                res_model: 'casting.core.production',
                res_id: resId,
                views: [[false, 'form']],
                target: 'current',
            });
        }
    }

    async createRecord() {
        this.actionService.doAction({
            type: 'ir.actions.act_window',
            res_model: 'casting.core.production',
            views: [[false, 'form']],
            target: 'current',
        });
    }
}

export const CastingCoreProductionListView = {
    ...listView,
    Controller: CastingCoreProductionListController,
};

registry.category("views").add("casting_core_production_list", CastingCoreProductionListView);
