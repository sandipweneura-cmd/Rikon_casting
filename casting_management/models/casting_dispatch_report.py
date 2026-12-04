# -*- coding: utf-8 -*-
from odoo import fields, models


class CastingDispatchReport(models.Model):
    _name = 'casting.dispatch.report'
    _description = 'Casting Dispatch Report'
    _auto = False
    _order = 'dispatch_date desc, id desc'

    customer_name = fields.Char(string='Customer Name', readonly=True)
    invoice_no = fields.Char(string='Invoice No', readonly=True)
    dispatch_date = fields.Date(string='Dispatch Date', readonly=True)
    casting_code = fields.Char(string='Casting Code', readonly=True)
    casting_name = fields.Char(string='Casting Name', readonly=True)
    drawing_no = fields.Char(string='Drawing No', readonly=True)
    metal_name = fields.Char(string='Metal Name', readonly=True)
    heat_no = fields.Char(string='Heat No', readonly=True)
    production_date = fields.Date(string='Production Date', readonly=True)
    dispatch_qty = fields.Float(string='Dispatch Qty', readonly=True, digits=(16, 2))
    weight = fields.Float(string='Weight', readonly=True, digits=(16, 3))
    customer_order_no = fields.Char(string='Customer Order No', readonly=True)
    order_date = fields.Date(string='Order Date', readonly=True)
    oa_no = fields.Char(string='OA No', readonly=True)
    received_date = fields.Date(string='Received Date', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_dispatch_report;
            CREATE OR REPLACE VIEW casting_dispatch_report AS (
                SELECT
                    sm.id AS id,
                    rp.name AS customer_name,
                    -- Invoice No: first invoice linked to the sale order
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
                    pt.code AS casting_code,
                    pt.name->>'en_US' AS casting_name,
                    pt.spec_casting_drawing AS drawing_no,
                    cmg.name AS metal_name,
                    -- Heat No from lot tracking (if available)
                    (
                        SELECT sl.name
                        FROM stock_move_line sml
                        JOIN stock_lot sl ON sml.lot_id = sl.id
                        WHERE sml.move_id = sm.id
                        LIMIT 1
                    ) AS heat_no,
                    -- Production Date from lot creation date
                    (
                        SELECT CAST(sl.create_date AS DATE)
                        FROM stock_move_line sml
                        JOIN stock_lot sl ON sml.lot_id = sl.id
                        WHERE sml.move_id = sm.id
                        LIMIT 1
                    ) AS production_date,
                    COALESCE(sm.quantity, 0.0) AS dispatch_qty,
                    COALESCE(sm.quantity, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS weight,
                    so.client_order_ref AS customer_order_no,
                    CAST(so.customer_order_date AS DATE) AS order_date,
                    so.order_sr_no AS oa_no,
                    CAST(so.date_order AS DATE) AS received_date
                FROM stock_move sm
                JOIN product_product pp ON sm.product_id = pp.id
                JOIN product_template pt ON pp.product_tmpl_id = pt.id
                JOIN stock_location sl_src ON sm.location_id = sl_src.id
                JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                LEFT JOIN casting_metal_grade cmg ON pt.spec_metal_name_id = cmg.id
                LEFT JOIN stock_picking sp ON sm.picking_id = sp.id
                LEFT JOIN res_partner rp ON sp.partner_id = rp.id
                LEFT JOIN sale_order so ON sp.sale_id = so.id
                WHERE sm.state = 'done'
                  AND sl_src.usage = 'internal'
                  AND sl_dest.usage = 'customer'
                  AND pt.casting_ok = true
            );
        """)
