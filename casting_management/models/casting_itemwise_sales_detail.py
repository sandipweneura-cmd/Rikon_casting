# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingItemwiseSalesDetail(models.Model):
    _name = 'casting.itemwise.sales.detail'
    _description = 'Item Wise Sales Detail'
    _auto = False
    _order = 'total_sales_inr desc'

    sr_no = fields.Integer(string='Sr No', readonly=True)
    casting_name = fields.Char(string='Casting Name', readonly=True)
    casting_code = fields.Char(string='Casting Code', readonly=True)
    dispatch_qty = fields.Float(string='Dispatch Qty', readonly=True, digits=(16, 2))
    total_weight = fields.Float(string='Total Weight', readonly=True, digits=(16, 3))
    total_sales_inr = fields.Float(string='Total Sales (INR)', readonly=True, digits=(16, 2))
    export_total_amount = fields.Float(string='Export Total Amount', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_itemwise_sales_detail;
            CREATE OR REPLACE VIEW casting_itemwise_sales_detail AS (
                SELECT
                    pp.id AS id,
                    ROW_NUMBER() OVER (ORDER BY SUM(aml.credit - aml.debit) DESC) AS sr_no,
                    pt.name->>'en_US' AS casting_name,
                    pt.default_code AS casting_code,
                    SUM(COALESCE(aml.quantity, 0.0)) AS dispatch_qty,
                    SUM(COALESCE(aml.quantity, 0.0) * COALESCE(pt.spec_invoice_weight, 0.0)) AS total_weight,
                    SUM(COALESCE(aml.credit - aml.debit, 0.0)) AS total_sales_inr,
                    SUM(CASE WHEN am.currency_id != comp.currency_id THEN COALESCE(aml.price_subtotal, 0.0) ELSE 0.0 END) AS export_total_amount
                FROM account_move_line aml
                JOIN account_move am ON aml.move_id = am.id
                JOIN product_product pp ON aml.product_id = pp.id
                JOIN product_template pt ON pp.product_tmpl_id = pt.id
                JOIN res_company comp ON am.company_id = comp.id
                WHERE am.move_type = 'out_invoice'
                  AND am.state = 'posted'
                  AND aml.display_type = 'product'
                  AND pt.casting_ok = true
                GROUP BY pp.id, pt.name, pt.default_code
            );
        """)
