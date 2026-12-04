# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingRejectionReport(models.Model):
    _name = 'casting.rejection.report'
    _description = 'Rejection Report Summary'
    _auto = False
    _order = 'casting_id'

    casting_code = fields.Char(string='Casting Code', readonly=True)
    casting_id = fields.Many2one('product.template', string='Casting Name', readonly=True)
    metal_name = fields.Char(string='Metal Name', readonly=True)
    prod_qty = fields.Float(string='Production Qty', readonly=True, digits=(16, 2))
    prod_weight = fields.Float(string='Production Weight', readonly=True, digits=(16, 3))
    inhouse_rej_qty = fields.Float(string='Inhouse Rej. Qty', readonly=True, digits=(16, 2))
    inhouse_rej_weight = fields.Float(string='Inhouse Rej. Weight', readonly=True, digits=(16, 3))
    jobwork_rej_qty = fields.Float(string='JobWork Rej. Qty', readonly=True, digits=(16, 2))
    jobwork_rej_weight = fields.Float(string='JobWork Rej. Wt', readonly=True, digits=(16, 3))
    cust_return_qty = fields.Float(string='Cust. Return Qty', readonly=True, digits=(16, 2))
    cust_return_weight = fields.Float(string='Cust. Return Weight', readonly=True, digits=(16, 3))
    total_percent = fields.Float(string='Total (%)', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_rejection_report;
            CREATE OR REPLACE VIEW casting_rejection_report AS (
                WITH
                prod_stats AS (
                    SELECT pp.product_tmpl_id AS pt_id, SUM(sm.quantity) AS qty
                    FROM stock_move sm
                    JOIN product_product pp ON sm.product_id = pp.id
                    JOIN stock_location sl_src ON sm.location_id = sl_src.id
                    JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                    WHERE sm.state = 'done'
                      AND sl_src.usage = 'production'
                      AND sl_dest.usage = 'internal'
                    GROUP BY pp.product_tmpl_id
                ),
                inhouse_stats AS (
                    SELECT casting_id AS pt_id, SUM(COALESCE(rej_qty, 0.0)) AS qty
                    FROM casting_production_entry
                    WHERE stage IN ('knockout', 'fettling', 'shotblast', 'grinder', 'visual_inspection', 'painting', 'galvanize', 'machining', 'ced_coating', 'oil_deeping', 'first_stage_inspection', 'second_stage_inspection')
                    GROUP BY casting_id
                ),
                jobwork_stats AS (
                    SELECT pp.product_tmpl_id AS pt_id, SUM(COALESCE(returns.qty, 0.0)) AS qty
                    FROM stock_move sm
                    JOIN product_product pp ON sm.product_id = pp.id
                    JOIN purchase_order_line pol ON sm.purchase_line_id = pol.id
                    JOIN (
                        SELECT origin_returned_move_id, SUM(quantity) AS qty
                        FROM stock_move
                        WHERE state = 'done' AND origin_returned_move_id IS NOT NULL
                        GROUP BY origin_returned_move_id
                    ) returns ON returns.origin_returned_move_id = sm.id
                    WHERE sm.state = 'done'
                    GROUP BY pp.product_tmpl_id
                ),
                customer_stats AS (
                    SELECT pp.product_tmpl_id AS pt_id, SUM(sm.quantity) AS qty
                    FROM stock_move sm
                    JOIN product_product pp ON sm.product_id = pp.id
                    JOIN stock_location sl_src ON sm.location_id = sl_src.id
                    JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                    WHERE sm.state = 'done'
                      AND sl_src.usage = 'customer'
                      AND sl_dest.usage = 'internal'
                    GROUP BY pp.product_tmpl_id
                )
                SELECT
                    ROW_NUMBER() OVER (ORDER BY pt.id)::BIGINT AS id,
                    pt.default_code AS casting_code,
                    pt.id AS casting_id,
                    cmg.name AS metal_name,
                    COALESCE(prod.qty, 0.0) AS prod_qty,
                    COALESCE(prod.qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS prod_weight,
                    COALESCE(inh.qty, 0.0) AS inhouse_rej_qty,
                    COALESCE(inh.qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS inhouse_rej_weight,
                    COALESCE(jw.qty, 0.0) AS jobwork_rej_qty,
                    COALESCE(jw.qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS jobwork_rej_weight,
                    COALESCE(cust.qty, 0.0) AS cust_return_qty,
                    COALESCE(cust.qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS cust_return_weight,
                    CASE 
                        WHEN COALESCE(prod.qty, 0.0) > 0.0 
                        THEN ((COALESCE(inh.qty, 0.0) + COALESCE(jw.qty, 0.0) + COALESCE(cust.qty, 0.0)) / prod.qty) * 100.0 
                        ELSE 0.0 
                    END AS total_percent
                FROM product_template pt
                LEFT JOIN casting_metal_grade cmg ON pt.spec_metal_name_id = cmg.id
                LEFT JOIN prod_stats prod ON prod.pt_id = pt.id
                LEFT JOIN inhouse_stats inh ON inh.pt_id = pt.id
                LEFT JOIN jobwork_stats jw ON jw.pt_id = pt.id
                LEFT JOIN customer_stats cust ON cust.pt_id = pt.id
                WHERE pt.casting_ok = true
            );
        """)
