# -*- coding: utf-8 -*-
from odoo import fields, models


class CastingSupplierDeliveryPerformanceReport(models.Model):
    _name = 'casting.supplier.delivery.performance.report'
    _description = 'Supplier Delivery Performance'
    _auto = False
    _order = 'po_date desc, id desc'

    sr_no = fields.Integer(string='Sr No', readonly=True)
    po_no = fields.Char(string='PO No', readonly=True)
    po_date = fields.Date(string='PO Date', readonly=True)
    supplier_name = fields.Char(string='Supplier Name', readonly=True)
    item_code = fields.Char(string='Item Code', readonly=True)
    item_name = fields.Char(string='Item Name', readonly=True)
    required_date = fields.Date(string='Required Date', readonly=True)
    inward_no = fields.Char(string='Inward No', readonly=True)
    inward_date = fields.Date(string='Inward Date', readonly=True)
    delay = fields.Integer(string='Delay', readonly=True)
    uom = fields.Char(string='UOM', readonly=True)
    po_qty = fields.Float(string='PO Qty', readonly=True, digits=(16, 2))
    inward_qty = fields.Float(string='Inward Qty', readonly=True, digits=(16, 2))
    ok_qty = fields.Float(string='Ok Qty', readonly=True, digits=(16, 2))
    rej_qty = fields.Float(string='Rej Qty', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_supplier_delivery_performance_report;
            CREATE OR REPLACE VIEW casting_supplier_delivery_performance_report AS (
                SELECT
                    sm.id AS id,
                    ROW_NUMBER() OVER (ORDER BY po.date_order DESC, sm.id DESC) AS sr_no,
                    po.name AS po_no,
                    CAST(po.date_order AS DATE) AS po_date,
                    rp.name AS supplier_name,
                    pt.code AS item_code,
                    pt.name->>'en_US' AS item_name,
                    CAST(pol.date_planned AS DATE) AS required_date,
                    sp.name AS inward_no,
                    CAST(sp.date_done AS DATE) AS inward_date,
                    CASE
                        WHEN sp.date_done IS NOT NULL AND pol.date_planned IS NOT NULL
                        THEN GREATEST(0, EXTRACT(DAY FROM (sp.date_done - pol.date_planned))::INTEGER)
                        ELSE 0
                    END AS delay,
                    uom.name->>'en_US' AS uom,
                    COALESCE(pol.product_qty, 0.0) AS po_qty,
                    COALESCE(sm.quantity, 0.0) AS inward_qty,
                    -- Ok Qty = Inward Qty - Returns
                    GREATEST(0.0, COALESCE(sm.quantity, 0.0) - COALESCE(ret.qty, 0.0)) AS ok_qty,
                    -- Rej Qty = returned quantity
                    COALESCE(ret.qty, 0.0) AS rej_qty
                FROM stock_move sm
                JOIN purchase_order_line pol ON sm.purchase_line_id = pol.id
                JOIN purchase_order po ON pol.order_id = po.id
                JOIN res_partner rp ON po.partner_id = rp.id
                JOIN product_product pp ON sm.product_id = pp.id
                JOIN product_template pt ON pp.product_tmpl_id = pt.id
                LEFT JOIN stock_picking sp ON sm.picking_id = sp.id
                LEFT JOIN uom_uom uom ON pol.product_uom_id = uom.id
                LEFT JOIN (
                    SELECT
                        origin_returned_move_id,
                        SUM(quantity) AS qty
                    FROM stock_move
                    WHERE state = 'done'
                      AND origin_returned_move_id IS NOT NULL
                    GROUP BY origin_returned_move_id
                ) ret ON ret.origin_returned_move_id = sm.id
                WHERE sm.state = 'done'
                  AND sm.purchase_line_id IS NOT NULL
            );
        """)
