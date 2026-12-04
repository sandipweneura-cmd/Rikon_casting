# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingJobworkRejectionReport(models.Model):
    _name = 'casting.jobwork.rejection.report'
    _description = 'Job Work Rejection Report'
    _auto = False
    _order = 'jo_no desc, casting_id'

    casting_code = fields.Char(string='Casting Code', readonly=True)
    casting_id = fields.Many2one('product.template', string='Casting Name', readonly=True)
    metal_name = fields.Char(string='Metal Name', readonly=True)
    jo_no = fields.Char(string='JO NO', readonly=True)
    jo_qty = fields.Float(string='JO Qty', readonly=True, digits=(16, 2))
    jo_weight = fields.Float(string='JO Weight', readonly=True, digits=(16, 3))
    rej_qty = fields.Float(string='Rej Qty', readonly=True, digits=(16, 2))
    rej_weight = fields.Float(string='Rej Weight', readonly=True, digits=(16, 3))
    rej_percent = fields.Float(string='Rej (%)', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_jobwork_rejection_report;
            CREATE OR REPLACE VIEW casting_jobwork_rejection_report AS (
                SELECT
                    pol.id AS id,
                    pt.default_code AS casting_code,
                    pt.id AS casting_id,
                    cmg.name AS metal_name,
                    po.name AS jo_no,
                    COALESCE(pol.product_qty, 0.0) AS jo_qty,
                    COALESCE(pol.product_qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS jo_weight,
                    SUM(COALESCE(returns.qty, 0.0)) AS rej_qty,
                    SUM(COALESCE(returns.qty, 0.0)) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS rej_weight,
                    CASE 
                        WHEN COALESCE(pol.product_qty, 0.0) > 0.0 
                        THEN (SUM(COALESCE(returns.qty, 0.0)) / pol.product_qty) * 100.0 
                        ELSE 0.0 
                    END AS rej_percent
                FROM purchase_order_line pol
                JOIN purchase_order po ON pol.order_id = po.id
                JOIN product_product pp ON pol.product_id = pp.id
                JOIN product_template pt ON pp.product_tmpl_id = pt.id
                LEFT JOIN casting_metal_grade cmg ON pt.spec_metal_name_id = cmg.id
                LEFT JOIN stock_move sm ON sm.purchase_line_id = pol.id
                LEFT JOIN (
                    -- Subquery to calculate returned quantities for this stock move
                    SELECT 
                        origin_returned_move_id,
                        SUM(quantity) AS qty
                    FROM stock_move
                    WHERE state = 'done' AND origin_returned_move_id IS NOT NULL
                    GROUP BY origin_returned_move_id
                ) returns ON returns.origin_returned_move_id = sm.id
                GROUP BY pol.id, pt.id, pt.default_code, cmg.name, po.id, po.name, pol.product_qty
            );
        """)
