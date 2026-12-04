# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingSalesVsReturn(models.Model):
    _name = 'casting.sales.vs.return'
    _description = 'Sales Vs Return Report'
    _auto = False
    _order = 'invoice_no desc, id asc'

    sr_no = fields.Integer(string='Sr No', readonly=True)
    customer_name = fields.Char(string='Customer Name', readonly=True)
    invoice_no = fields.Char(string='Invoice No', readonly=True)
    casting_name = fields.Char(string='Casting Name', readonly=True)
    casting_code = fields.Char(string='Casting Code', readonly=True)
    invoice_qty = fields.Float(string='Invoice Qty', readonly=True, digits=(16, 2))
    return_qty = fields.Float(string='Return Qty', readonly=True, digits=(16, 2))
    invoice_rate = fields.Float(string='Invoice Rate', readonly=True, digits=(16, 2))
    return_rate = fields.Float(string='Return Rate', readonly=True, digits=(16, 2))
    uom = fields.Char(string='UOM', readonly=True)
    invoice_value = fields.Float(string='Invoice Value', readonly=True, digits=(16, 2))
    return_value = fields.Float(string='Return Value', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_sales_vs_return;
            CREATE OR REPLACE VIEW casting_sales_vs_return AS (
                SELECT
                    aml.id AS id,
                    ROW_NUMBER() OVER (ORDER BY am.invoice_date DESC, am.id, aml.id) AS sr_no,
                    rp.name AS customer_name,
                    am.name AS invoice_no,
                    pt.name->>'en_US' AS casting_name,
                    pt.default_code AS casting_code,
                    COALESCE(aml.quantity, 0.0) AS invoice_qty,
                    COALESCE(returns.quantity, 0.0) AS return_qty,
                    COALESCE(aml.price_unit, 0.0) AS invoice_rate,
                    COALESCE(returns.price_unit, 0.0) AS return_rate,
                    COALESCE(uom.name->>'en_US', '') AS uom,
                    COALESCE(aml.price_subtotal, 0.0) AS invoice_value,
                    COALESCE(returns.price_subtotal, 0.0) AS return_value
                FROM account_move_line aml
                JOIN account_move am ON aml.move_id = am.id
                LEFT JOIN res_partner rp ON am.partner_id = rp.id
                LEFT JOIN product_product pp ON aml.product_id = pp.id
                LEFT JOIN product_template pt ON pp.product_tmpl_id = pt.id
                LEFT JOIN uom_uom uom ON aml.product_uom_id = uom.id
                LEFT JOIN (
                    SELECT 
                        am_ret.reversed_entry_id AS original_move_id,
                        aml_ret.product_id,
                        SUM(aml_ret.quantity) AS quantity,
                        AVG(aml_ret.price_unit) AS price_unit,
                        SUM(aml_ret.price_subtotal) AS price_subtotal
                    FROM account_move_line aml_ret
                    JOIN account_move am_ret ON aml_ret.move_id = am_ret.id
                    WHERE am_ret.move_type = 'out_refund'
                      AND am_ret.state = 'posted'
                      AND aml_ret.display_type = 'product'
                    GROUP BY am_ret.reversed_entry_id, aml_ret.product_id
                ) returns ON am.id = returns.original_move_id AND aml.product_id = returns.product_id
                WHERE am.move_type = 'out_invoice'
                  AND am.state = 'posted'
                  AND aml.display_type = 'product'
                  AND pt.casting_ok = true
            );
        """)
