# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingDispatchAdvicePendingReport(models.Model):
    _name = 'casting.dispatch.advice.pending.report'
    _description = 'Dispatch Advice Pending Report'
    _auto = False
    _order = 'disp_adv_date desc, id desc'

    sr_no = fields.Integer(string='Sr No', readonly=True)
    disp_adv_no = fields.Char(string='Disp. Adv. No', readonly=True)
    disp_adv_date = fields.Datetime(string='Disp. Adv. Date', readonly=True)
    customer_name = fields.Char(string='Customer Name', readonly=True)
    casting_name = fields.Char(string='Casting Name', readonly=True)
    casting_code = fields.Char(string='Casting Code', readonly=True)
    quantity = fields.Float(string='Quantity', readonly=True, digits=(16, 2))
    casting_weight = fields.Float(string='Casting Weight', readonly=True, digits=(16, 3))
    total_weight = fields.Float(string='Total Weight', readonly=True, digits=(16, 3))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_dispatch_advice_pending_report;
            CREATE OR REPLACE VIEW casting_dispatch_advice_pending_report AS (
                SELECT
                    sm.id AS id,
                    ROW_NUMBER() OVER (ORDER BY sp.scheduled_date DESC, sm.id) AS sr_no,
                    sp.name AS disp_adv_no,
                    sp.scheduled_date AS disp_adv_date,
                    rp.name AS customer_name,
                    pt.name->>'en_US' AS casting_name,
                    pt.default_code AS casting_code,
                    COALESCE(sm.product_uom_qty, 0.0) AS quantity,
                    COALESCE(pt.spec_invoice_weight, 0.0) AS casting_weight,
                    COALESCE(sm.product_uom_qty, 0.0) * COALESCE(pt.spec_invoice_weight, 0.0) AS total_weight
                FROM stock_move sm
                JOIN product_product pp ON sm.product_id = pp.id
                JOIN product_template pt ON pp.product_tmpl_id = pt.id
                JOIN stock_location sl_src ON sm.location_id = sl_src.id
                JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                LEFT JOIN stock_picking sp ON sm.picking_id = sp.id
                LEFT JOIN stock_picking_type spt ON sp.picking_type_id = spt.id
                LEFT JOIN res_partner rp ON sp.partner_id = rp.id
                WHERE sm.state NOT IN ('done', 'cancel')
                  AND sl_src.usage = 'internal'
                  AND sl_dest.usage = 'customer'
                  AND spt.code = 'outgoing'
                  AND pt.casting_ok = true
            );
        """)
