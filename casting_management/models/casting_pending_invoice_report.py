# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingPendingInvoiceReport(models.Model):
    _name = 'casting.pending.invoice.report'
    _description = 'Pending Invoice Report'
    _auto = False
    _order = 'inward_date desc'

    partner_id = fields.Many2one('res.partner', string='Supplier Name', readonly=True)
    inward_no = fields.Char(string='Inward No.', readonly=True)
    inward_date = fields.Date(string='Inward Date', readonly=True)
    po_no = fields.Char(string='PO No', readonly=True)
    challan_no = fields.Char(string='Challan No', readonly=True)
    challan_date = fields.Date(string='Challan Date', readonly=True)
    invoice_no = fields.Char(string='Invoice No', readonly=True)
    invoice_date = fields.Date(string='Invoice Date', readonly=True)
    item_code = fields.Char(string='Item Code', readonly=True)
    item_name = fields.Char(string='Item Name', readonly=True)
    uom_id = fields.Many2one('uom.uom', string='UOM', readonly=True)
    inward_qty = fields.Float(string='Inward Quantity', readonly=True)
    accepted_qty = fields.Float(string='Accepted Quantity', readonly=True)
    rejected_qty = fields.Float(string='Rejected Quantity', readonly=True)
    value = fields.Float(string='Value', readonly=True)
    payment_state = fields.Selection([
        ('not_paid', 'Not Paid'),
        ('in_payment', 'In Payment'),
        ('paid', 'Paid'),
        ('partial', 'Partially Paid'),
        ('reversed', 'Reversed'),
    ], string='Payment Status', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_pending_invoice_report;
            CREATE OR REPLACE VIEW casting_pending_invoice_report AS (
                SELECT
                    sm.id AS id,
                    sp.partner_id AS partner_id,
                    sp.name AS inward_no,
                    CAST(sp.date_done AS DATE) AS inward_date,
                    po.name AS po_no,
                    NULL::VARCHAR AS challan_no,
                    CAST(sp.date_done AS DATE) AS challan_date,
                    am.ref AS invoice_no,
                    am.invoice_date AS invoice_date,
                    COALESCE(pt.code, pt.default_code) AS item_code,
                    COALESCE(pt.name->>'en_US', pt.name::text) AS item_name,
                    COALESCE(pt.casting_uom_id, pt.uom_id) AS uom_id,
                    sm.quantity AS inward_qty,
                    (sm.quantity - COALESCE(returns.qty, 0.0)) AS accepted_qty,
                    COALESCE(returns.qty, 0.0) AS rejected_qty,
                    ((sm.quantity - COALESCE(returns.qty, 0.0)) * COALESCE(pol.price_unit, 0.0)) AS value,
                    am.payment_state AS payment_state
                FROM stock_move sm
                JOIN stock_picking sp ON sm.picking_id = sp.id
                JOIN stock_picking_type spt ON sp.picking_type_id = spt.id
                JOIN product_product pp ON sm.product_id = pp.id
                JOIN product_template pt ON pp.product_tmpl_id = pt.id
                LEFT JOIN purchase_order_line pol ON sm.purchase_line_id = pol.id
                LEFT JOIN purchase_order po ON pol.order_id = po.id
                LEFT JOIN (
                    -- Subquery to get the invoice linked to this PO line
                    SELECT DISTINCT ON (aml.purchase_line_id)
                        aml.purchase_line_id,
                        am.ref,
                        am.invoice_date,
                        am.payment_state
                    FROM account_move_line aml
                    JOIN account_move am ON aml.move_id = am.id
                    WHERE am.move_type = 'in_invoice' AND am.state != 'cancel'
                    ORDER BY aml.purchase_line_id, am.id DESC
                ) am ON sm.purchase_line_id = am.purchase_line_id
                LEFT JOIN (
                    -- Subquery to calculate returned quantities for this stock move
                    SELECT 
                        origin_returned_move_id,
                        SUM(quantity) AS qty
                    FROM stock_move
                    WHERE state = 'done' AND origin_returned_move_id IS NOT NULL
                    GROUP BY origin_returned_move_id
                ) returns ON returns.origin_returned_move_id = sm.id
                WHERE spt.code = 'incoming' 
                  AND sm.state = 'done'
            );
        """)
