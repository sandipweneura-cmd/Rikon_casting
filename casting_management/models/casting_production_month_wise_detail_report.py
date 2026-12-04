# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingProductionMonthWiseDetailReport(models.Model):
    _name = 'casting.production.month.wise.detail.report'
    _description = 'Month Wise Production Detail Report'
    _auto = False
    _order = 'month_date desc'

    month_date = fields.Date(string='Months', readonly=True)
    production_qty = fields.Float(string='Production Qty', readonly=True, digits=(16, 2))
    production_weight = fields.Float(string='Production Weight', readonly=True, digits=(16, 3))
    rej_qty = fields.Float(string='Rej Qty', readonly=True, digits=(16, 2))
    rej_weight = fields.Float(string='Rej Weight', readonly=True, digits=(16, 3))
    party_rej_qty = fields.Float(string='Party Rej Qty', readonly=True, digits=(16, 2))
    party_rej_weight = fields.Float(string='Party Rej Weight', readonly=True, digits=(16, 3))
    dispatch_qty = fields.Float(string='Dispatch Qty', readonly=True, digits=(16, 2))
    dispatch_weight = fields.Float(string='Dispatch Weight', readonly=True, digits=(16, 3))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_production_month_wise_detail_report;
            CREATE OR REPLACE VIEW casting_production_month_wise_detail_report AS (
                WITH casting_moves AS (
                    SELECT 
                        date_trunc('month', sm.date)::date AS month_date,
                        sm.quantity,
                        sm.quantity * COALESCE(pt.spec_after_fettling_weight, 0.0) AS weight,
                        sl_src.usage AS src_usage,
                        sl_dest.usage AS dest_usage,
                        sm.scrap_id
                    FROM stock_move sm
                    JOIN product_product pp ON sm.product_id = pp.id
                    JOIN product_template pt ON pp.product_tmpl_id = pt.id
                    JOIN stock_location sl_src ON sm.location_id = sl_src.id
                    JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                    WHERE sm.state = 'done'
                      AND pt.casting_ok = true
                )
                SELECT 
                    row_number() OVER (ORDER BY month_date DESC)::int AS id,
                    month_date,
                    SUM(CASE WHEN src_usage = 'production' AND dest_usage = 'internal' THEN quantity ELSE 0.0 END) AS production_qty,
                    SUM(CASE WHEN src_usage = 'production' AND dest_usage = 'internal' THEN weight ELSE 0.0 END) AS production_weight,
                    SUM(CASE WHEN src_usage = 'internal' AND scrap_id IS NOT NULL THEN quantity ELSE 0.0 END) AS rej_qty,
                    SUM(CASE WHEN src_usage = 'internal' AND scrap_id IS NOT NULL THEN weight ELSE 0.0 END) AS rej_weight,
                    SUM(CASE WHEN src_usage = 'customer' AND dest_usage = 'internal' THEN quantity ELSE 0.0 END) AS party_rej_qty,
                    SUM(CASE WHEN src_usage = 'customer' AND dest_usage = 'internal' THEN weight ELSE 0.0 END) AS party_rej_weight,
                    SUM(CASE WHEN src_usage = 'internal' AND dest_usage = 'customer' THEN quantity ELSE 0.0 END) AS dispatch_qty,
                    SUM(CASE WHEN src_usage = 'internal' AND dest_usage = 'customer' THEN weight ELSE 0.0 END) AS dispatch_weight
                FROM casting_moves
                GROUP BY month_date
            );
        """)
