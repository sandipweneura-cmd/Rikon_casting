# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingMonthlyBillLetter(models.Model):
    _name = 'casting.monthly.bill.letter'
    _description = 'Monthly Bill Letter Report'
    _auto = False
    _order = 'grn_date desc'

    grn_no = fields.Char(string='GRN No.', readonly=True)
    grn_date = fields.Date(string='GRN Date', readonly=True)
    dc_no = fields.Char(string='D.C.No', readonly=True)
    challan_date = fields.Date(string='Challan Date', readonly=True)
    vehicle_no = fields.Char(string='Vehicle No.', readonly=True)
    weight = fields.Float(string='Weight', readonly=True, digits=(16, 3))
    
    partner_id = fields.Many2one('res.partner', string='Supplier', readonly=True)
    invoice_id = fields.Many2one('account.move', string='Invoice', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_monthly_bill_letter;
            CREATE OR REPLACE VIEW casting_monthly_bill_letter AS (
                SELECT
                    row_number() OVER (ORDER BY sp.date_done DESC, sp.id)::INT AS id,
                    sp.name AS grn_no,
                    CAST(sp.date_done AS DATE) AS grn_date,
                    COALESCE(sp.origin, sp.name) AS dc_no,
                    CAST(sp.date_done AS DATE) AS challan_date,
                    sp.motor_registration_no AS vehicle_no,
                    (
                        SELECT SUM(sm_w.quantity * COALESCE(pt_w.spec_invoice_weight, 0.0))
                        FROM stock_move sm_w
                        JOIN product_product pp_w ON sm_w.product_id = pp_w.id
                        JOIN product_template pt_w ON pp_w.product_tmpl_id = pt_w.id
                        WHERE sm_w.picking_id = sp.id
                    ) AS weight,
                    sp.partner_id AS partner_id,
                    am.id AS invoice_id
                FROM stock_picking sp
                JOIN stock_move sm ON sm.picking_id = sp.id
                JOIN purchase_order_line pol ON sm.purchase_line_id = pol.id
                JOIN account_move_line aml ON aml.purchase_line_id = pol.id
                JOIN account_move am ON aml.move_id = am.id
                WHERE am.move_type = 'in_invoice'
                  AND am.state != 'cancel'
                  AND sp.state = 'done'
                GROUP BY sp.id, sp.name, sp.date_done, sp.origin, sp.motor_registration_no, sp.partner_id, am.id
            );
        """)
