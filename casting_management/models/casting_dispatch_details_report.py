# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingDispatchDetailsReport(models.Model):
    _name = 'casting.dispatch.details.report'
    _description = 'Dispatch Details Report'
    _auto = False
    _order = 'dispatch_date desc, id desc'

    sr_no = fields.Integer(string='Sr No', readonly=True)
    customer_name = fields.Char(string='Customer Name', readonly=True)
    invoice_no = fields.Char(string='Invoice No', readonly=True)
    dispatch_date = fields.Date(string='Dispatch Date', readonly=True)
    casting_code = fields.Char(string='Casting Code', readonly=True)
    casting_name = fields.Char(string='Casting Name', readonly=True)
    customer_order_no = fields.Char(string='Customer Order No', readonly=True)
    dispatch_qty = fields.Float(string='Dispatch Qty', readonly=True, digits=(16, 2))
    weight = fields.Float(string='Weight', readonly=True, digits=(16, 3))
    total_weight = fields.Float(string='Total Weight', readonly=True, digits=(16, 3))
    total_amount = fields.Float(string='Total Amount', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_dispatch_details_report;
            CREATE OR REPLACE VIEW casting_dispatch_details_report AS (
                SELECT
                    sm.id AS id,
                    ROW_NUMBER() OVER (ORDER BY sp.date_done DESC, sm.id) AS sr_no,
                    rp.name AS customer_name,
                    (
                        SELECT am.name
                        FROM account_move am
                        WHERE am.invoice_origin = so.name
                          AND am.move_type = 'out_invoice'
                          AND am.state != 'cancel'
                        ORDER BY am.id ASC
                        LIMIT 1
                    ) AS invoice_no,
                    CAST(sp.date_done AS DATE) AS dispatch_date,
                    pt.default_code AS casting_code,
                    pt.name->>'en_US' AS casting_name,
                    so.client_order_ref AS customer_order_no,
                    COALESCE(sm.quantity, 0.0) AS dispatch_qty,
                    COALESCE(pt.spec_invoice_weight, 0.0) AS weight,
                    COALESCE(sm.quantity, 0.0) * COALESCE(pt.spec_invoice_weight, 0.0) AS total_weight,
                    COALESCE(sm.quantity, 0.0) * COALESCE(sol.price_unit, 0.0) AS total_amount
                FROM stock_move sm
                JOIN product_product pp ON sm.product_id = pp.id
                JOIN product_template pt ON pp.product_tmpl_id = pt.id
                JOIN stock_location sl_src ON sm.location_id = sl_src.id
                JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                LEFT JOIN stock_picking sp ON sm.picking_id = sp.id
                LEFT JOIN res_partner rp ON sp.partner_id = rp.id
                LEFT JOIN sale_order so ON sp.sale_id = so.id
                LEFT JOIN sale_order_line sol ON sm.sale_line_id = sol.id
                WHERE sm.state = 'done'
                  AND sl_src.usage = 'internal'
                  AND sl_dest.usage = 'customer'
                  AND pt.casting_ok = true
            );
        """)
