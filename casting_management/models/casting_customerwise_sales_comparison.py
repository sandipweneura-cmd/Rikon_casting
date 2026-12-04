# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingCustomerwiseSalesComparison(models.Model):
    _name = 'casting.customerwise.sales.comparison'
    _description = 'Customerwise Sales Comparison'
    _auto = False
    _order = 'financial_year desc, partner_id'

    sr_no = fields.Integer(string='Sr No', readonly=True)
    financial_year = fields.Char(string='Financial Year', readonly=True)
    partner_id = fields.Many2one('res.partner', string='Customer Name', readonly=True)
    tonnage = fields.Float(string='Tonnage', readonly=True, digits=(16, 3))
    qty = fields.Float(string='Qty', readonly=True, digits=(16, 2))
    value_inr = fields.Float(string='Value (INR)', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_customerwise_sales_comparison;
            CREATE OR REPLACE VIEW casting_customerwise_sales_comparison AS (
                WITH dispatch_data AS (
                    SELECT
                        sm.id AS move_id,
                        rp.id AS partner_id,
                        rp.name AS partner_name,
                        COALESCE(sm.quantity, 0.0) AS quantity,
                        COALESCE(pt.spec_after_fettling_weight, 0.0) AS spec_weight,
                        COALESCE(sol.price_unit, 0.0) AS price_unit,
                        COALESCE(sp.date_done, sm.date) AS dispatch_date
                    FROM stock_move sm
                    JOIN product_product pp ON sm.product_id = pp.id
                    JOIN product_template pt ON pp.product_tmpl_id = pt.id
                    JOIN stock_location sl_src ON sm.location_id = sl_src.id
                    JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                    LEFT JOIN stock_picking sp ON sm.picking_id = sp.id
                    LEFT JOIN res_partner rp ON sp.partner_id = rp.id
                    LEFT JOIN sale_order_line sol ON sm.sale_line_id = sol.id
                    WHERE sm.state = 'done'
                      AND sl_src.usage = 'internal'
                      AND sl_dest.usage = 'customer'
                      AND pt.casting_ok = true
                ),
                grouped_data AS (
                    SELECT
                        partner_id,
                        partner_name,
                        CONCAT(
                            CASE WHEN EXTRACT(MONTH FROM dispatch_date) >= 4 THEN EXTRACT(YEAR FROM dispatch_date)::TEXT ELSE (EXTRACT(YEAR FROM dispatch_date) - 1)::TEXT END,
                            '-',
                            CASE WHEN EXTRACT(MONTH FROM dispatch_date) >= 4 THEN (EXTRACT(YEAR FROM dispatch_date) + 1)::TEXT ELSE EXTRACT(YEAR FROM dispatch_date)::TEXT END
                        ) AS financial_year,
                        SUM(quantity * spec_weight) / 1000.0 AS tonnage,
                        SUM(quantity) AS qty,
                        SUM(quantity * price_unit) AS value_inr
                    FROM dispatch_data
                    GROUP BY
                        partner_id,
                        partner_name,
                        CONCAT(
                            CASE WHEN EXTRACT(MONTH FROM dispatch_date) >= 4 THEN EXTRACT(YEAR FROM dispatch_date)::TEXT ELSE (EXTRACT(YEAR FROM dispatch_date) - 1)::TEXT END,
                            '-',
                            CASE WHEN EXTRACT(MONTH FROM dispatch_date) >= 4 THEN (EXTRACT(YEAR FROM dispatch_date) + 1)::TEXT ELSE EXTRACT(YEAR FROM dispatch_date)::TEXT END
                        )
                )
                SELECT
                    ROW_NUMBER() OVER (ORDER BY financial_year DESC, partner_name) AS id,
                    ROW_NUMBER() OVER (ORDER BY financial_year DESC, partner_name) AS sr_no,
                    financial_year,
                    partner_id,
                    tonnage,
                    qty,
                    value_inr
                FROM grouped_data
            );
        """)
