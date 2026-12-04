# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingPurchaseSummaryReport(models.Model):
    _name = 'casting.purchase.summary.report'
    _description = 'Purchase Summary Report'
    _auto = False
    _order = 'po_no desc, pol_id'

    pol_id = fields.Integer(string='PO Line ID', readonly=True)
    sr_no = fields.Integer(string='Sr No', readonly=True)
    partner_id = fields.Many2one('res.partner', string='Supplier Name', readonly=True)
    po_no = fields.Char(string='PO NO', readonly=True)
    order_date = fields.Date(string='Order Date', readonly=True)
    item_code = fields.Char(string='Item Code', readonly=True)
    item_name = fields.Char(string='Item Name', readonly=True)
    casting_uom_id = fields.Many2one('uom.uom', string='UOM', readonly=True)
    order_qty = fields.Float(string='Order Qty', readonly=True)
    received_qty = fields.Float(string='Received Qty', readonly=True)
    pending_qty = fields.Float(string='Pending Qty', readonly=True)
    short_close_qty = fields.Float(string='Short Close Qty', readonly=True)
    rate = fields.Float(string='Rates', readonly=True)
    total_value = fields.Float(string='TotalValue (INR)', readonly=True)
    delivery_date = fields.Date(string='Delivery Date', readonly=True)
    state = fields.Selection([
        ('draft', 'RFQ'),
        ('sent', 'RFQ Sent'),
        ('to approve', 'To Approve'),
        ('purchase', 'Purchase Order'),
        ('done', 'Locked'),
        ('cancel', 'Cancelled'),
    ], string='PO Status', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_purchase_summary_report;
            CREATE OR REPLACE VIEW casting_purchase_summary_report AS (
                SELECT
                    pol.id AS id,
                    pol.id AS pol_id,
                    ROW_NUMBER() OVER (ORDER BY po.date_order DESC, pol.id) AS sr_no,
                    po.partner_id AS partner_id,
                    po.name AS po_no,
                    CAST(po.date_order AS DATE) AS order_date,
                    COALESCE(pt.code, pt.default_code) AS item_code,
                    COALESCE(pt.name->>'en_US', pt.name::text) AS item_name,
                    COALESCE(pt.casting_uom_id, pt.uom_id) AS casting_uom_id,
                    pol.product_qty AS order_qty,
                    pol.qty_received AS received_qty,
                    CASE 
                        WHEN po.state = 'done' THEN 0.0
                        ELSE GREATEST(0.0, pol.product_qty - pol.qty_received)
                    END AS pending_qty,
                    CASE 
                        WHEN po.state = 'done' THEN GREATEST(0.0, pol.product_qty - pol.qty_received)
                        ELSE 0.0
                    END AS short_close_qty,
                    pol.price_unit AS rate,
                    (pol.product_qty * pol.price_unit) AS total_value,
                    CAST(pol.date_planned AS DATE) AS delivery_date,
                    po.state AS state
                FROM purchase_order_line pol
                JOIN purchase_order po ON pol.order_id = po.id
                JOIN product_product pp ON pol.product_id = pp.id
                JOIN product_template pt ON pp.product_tmpl_id = pt.id
            );
        """)
