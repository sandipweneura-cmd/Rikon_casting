# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingCustomerTonnageReport(models.Model):
    _name = 'casting.customer.tonnage.report'
    _description = 'Customer Tonnage Report'
    _auto = False
    _order = 'financial_year desc, partner_id, casting_code'

    sr_no = fields.Integer(string='Sr No', readonly=True)
    financial_year = fields.Char(string='Financial Year', readonly=True)
    partner_id = fields.Many2one('res.partner', string='Customer Name', readonly=True)
    product_id = fields.Many2one('product.product', string='Casting Name', readonly=True)
    casting_code = fields.Char(string='Casting Code', readonly=True)
    dispatch_qty = fields.Float(string='Dispatch Qty', readonly=True, digits=(16, 2))
    dispatch_wt_ton = fields.Float(string='Dispatch wt in ton', readonly=True, digits=(16, 3))
    avg_wt_ton = fields.Float(string='Avg wt in ton', readonly=True, digits=(16, 3))
    
    month_apr = fields.Float(string='Apr', readonly=True, digits=(16, 3))
    month_may = fields.Float(string='May', readonly=True, digits=(16, 3))
    month_jun = fields.Float(string='Jun', readonly=True, digits=(16, 3))
    month_jul = fields.Float(string='Jul', readonly=True, digits=(16, 3))
    month_aug = fields.Float(string='Aug', readonly=True, digits=(16, 3))
    month_sep = fields.Float(string='Sep', readonly=True, digits=(16, 3))
    month_oct = fields.Float(string='Oct', readonly=True, digits=(16, 3))
    month_nov = fields.Float(string='Nov', readonly=True, digits=(16, 3))
    month_dec = fields.Float(string='Dec', readonly=True, digits=(16, 3))
    month_jan = fields.Float(string='Jan', readonly=True, digits=(16, 3))
    month_feb = fields.Float(string='Feb', readonly=True, digits=(16, 3))
    month_mar = fields.Float(string='Mar', readonly=True, digits=(16, 3))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_customer_tonnage_report;
            CREATE OR REPLACE VIEW casting_customer_tonnage_report AS (
                WITH dispatch_data AS (
                    SELECT
                        sm.id AS move_id,
                        rp.id AS partner_id,
                        rp.name AS partner_name,
                        pp.id AS product_id,
                        pt.default_code AS casting_code,
                        COALESCE(sm.quantity, 0.0) AS quantity,
                        COALESCE(pt.spec_after_fettling_weight, 0.0) AS spec_weight,
                        COALESCE(sp.date_done, sm.date) AS dispatch_date
                    FROM stock_move sm
                    JOIN product_product pp ON sm.product_id = pp.id
                    JOIN product_template pt ON pp.product_tmpl_id = pt.id
                    JOIN stock_location sl_src ON sm.location_id = sl_src.id
                    JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                    LEFT JOIN stock_picking sp ON sm.picking_id = sp.id
                    LEFT JOIN res_partner rp ON sp.partner_id = rp.id
                    WHERE sm.state = 'done'
                      AND sl_src.usage = 'internal'
                      AND sl_dest.usage = 'customer'
                      AND pt.casting_ok = true
                ),
                grouped_data AS (
                    SELECT
                        partner_id,
                        partner_name,
                        product_id,
                        casting_code,
                        spec_weight,
                        CONCAT(
                            CASE WHEN EXTRACT(MONTH FROM dispatch_date) >= 4 THEN EXTRACT(YEAR FROM dispatch_date)::TEXT ELSE (EXTRACT(YEAR FROM dispatch_date) - 1)::TEXT END,
                            '-',
                            CASE WHEN EXTRACT(MONTH FROM dispatch_date) >= 4 THEN (EXTRACT(YEAR FROM dispatch_date) + 1)::TEXT ELSE EXTRACT(YEAR FROM dispatch_date)::TEXT END
                        ) AS financial_year,
                        SUM(quantity) AS dispatch_qty,
                        SUM(quantity * spec_weight) / 1000.0 AS dispatch_wt_ton,
                        spec_weight / 1000.0 AS avg_wt_ton,
                        
                        SUM(CASE WHEN EXTRACT(MONTH FROM dispatch_date) = 4 THEN quantity * spec_weight ELSE 0.0 END) / 1000.0 AS month_apr,
                        SUM(CASE WHEN EXTRACT(MONTH FROM dispatch_date) = 5 THEN quantity * spec_weight ELSE 0.0 END) / 1000.0 AS month_may,
                        SUM(CASE WHEN EXTRACT(MONTH FROM dispatch_date) = 6 THEN quantity * spec_weight ELSE 0.0 END) / 1000.0 AS month_jun,
                        SUM(CASE WHEN EXTRACT(MONTH FROM dispatch_date) = 7 THEN quantity * spec_weight ELSE 0.0 END) / 1000.0 AS month_jul,
                        SUM(CASE WHEN EXTRACT(MONTH FROM dispatch_date) = 8 THEN quantity * spec_weight ELSE 0.0 END) / 1000.0 AS month_aug,
                        SUM(CASE WHEN EXTRACT(MONTH FROM dispatch_date) = 9 THEN quantity * spec_weight ELSE 0.0 END) / 1000.0 AS month_sep,
                        SUM(CASE WHEN EXTRACT(MONTH FROM dispatch_date) = 10 THEN quantity * spec_weight ELSE 0.0 END) / 1000.0 AS month_oct,
                        SUM(CASE WHEN EXTRACT(MONTH FROM dispatch_date) = 11 THEN quantity * spec_weight ELSE 0.0 END) / 1000.0 AS month_nov,
                        SUM(CASE WHEN EXTRACT(MONTH FROM dispatch_date) = 12 THEN quantity * spec_weight ELSE 0.0 END) / 1000.0 AS month_dec,
                        SUM(CASE WHEN EXTRACT(MONTH FROM dispatch_date) = 1 THEN quantity * spec_weight ELSE 0.0 END) / 1000.0 AS month_jan,
                        SUM(CASE WHEN EXTRACT(MONTH FROM dispatch_date) = 2 THEN quantity * spec_weight ELSE 0.0 END) / 1000.0 AS month_feb,
                        SUM(CASE WHEN EXTRACT(MONTH FROM dispatch_date) = 3 THEN quantity * spec_weight ELSE 0.0 END) / 1000.0 AS month_mar
                    FROM dispatch_data
                    GROUP BY
                        partner_id,
                        partner_name,
                        product_id,
                        casting_code,
                        spec_weight,
                        CONCAT(
                            CASE WHEN EXTRACT(MONTH FROM dispatch_date) >= 4 THEN EXTRACT(YEAR FROM dispatch_date)::TEXT ELSE (EXTRACT(YEAR FROM dispatch_date) - 1)::TEXT END,
                            '-',
                            CASE WHEN EXTRACT(MONTH FROM dispatch_date) >= 4 THEN (EXTRACT(YEAR FROM dispatch_date) + 1)::TEXT ELSE EXTRACT(YEAR FROM dispatch_date)::TEXT END
                        )
                )
                SELECT
                    ROW_NUMBER() OVER (ORDER BY financial_year DESC, partner_name, casting_code) AS id,
                    ROW_NUMBER() OVER (ORDER BY financial_year DESC, partner_name, casting_code) AS sr_no,
                    financial_year,
                    partner_id,
                    product_id,
                    casting_code,
                    dispatch_qty,
                    dispatch_wt_ton,
                    avg_wt_ton,
                    month_apr,
                    month_may,
                    month_jun,
                    month_jul,
                    month_aug,
                    month_sep,
                    month_oct,
                    month_nov,
                    month_dec,
                    month_jan,
                    month_feb,
                    month_mar
                FROM grouped_data
            );
        """)
