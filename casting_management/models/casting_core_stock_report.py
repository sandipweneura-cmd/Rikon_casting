# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingCoreStockReport(models.Model):
    _name = 'casting.core.stock.report'
    _description = 'Core Stock Report'
    _auto = False
    _order = 'product_tmpl_id'

    sr_no = fields.Integer(string='SrNo', readonly=True)
    product_tmpl_id = fields.Many2one('product.template', string='Core Box Name', readonly=True)
    opening_qty = fields.Float(string='Opening Stock', readonly=True)
    opening_wt = fields.Float(string='Opening Wt', readonly=True)
    prod_qty = fields.Float(string='Prod./Inw Qty', readonly=True)
    prod_wt = fields.Float(string='Prod./Inw Wt', readonly=True)
    rej_qty = fields.Float(string='Rejection Qty', readonly=True)
    rej_wt = fields.Float(string='Rejection Wt', readonly=True)
    adj_qty = fields.Float(string='Stock Adjustment', readonly=True)
    adj_wt = fields.Float(string='Stock Adjustment Wt', readonly=True)
    consumed_qty = fields.Float(string='Consumed Qty', readonly=True)
    consumed_wt = fields.Float(string='Consumed Wt', readonly=True)
    balance_qty = fields.Float(string='Balance Stock Qty', readonly=True)
    balance_wt = fields.Float(string='Balance Wt', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_core_stock_report;
            CREATE OR REPLACE VIEW casting_core_stock_report AS (
                WITH core_info AS (
                    SELECT 
                        pt.id AS pt_id,
                        COALESCE((
                            SELECT SUM(weight) 
                            FROM casting_core_line 
                            WHERE core_id = pt.id AND used_for_production = true
                        ), 0.0) AS unit_weight
                    FROM product_template pt
                    WHERE pt.core_ok = true
                ),
                opening_stats AS (
                    SELECT DISTINCT ON (pp.product_tmpl_id)
                        pp.product_tmpl_id AS corebox_id,
                        COALESCE(sm.quantity, 0.0) AS qty
                    FROM stock_move sm
                    JOIN product_product pp ON sm.product_id = pp.id
                    JOIN stock_location sl_src ON sm.location_id = sl_src.id
                    JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                    WHERE sm.state = 'done'
                      AND sl_src.usage = 'inventory'
                      AND sl_dest.usage = 'internal'
                    ORDER BY pp.product_tmpl_id, sm.date ASC, sm.id ASC
                ),
                prod_stats AS (
                    SELECT 
                        cp.corebox_id,
                        SUM(COALESCE(cpl.qty, 0.0)) AS prod_qty,
                        SUM(COALESCE(cpl.qty, 0.0) * COALESCE(cpl.weight, 0.0)) AS prod_wt,
                        SUM(COALESCE(cpl.rej_qty, 0.0)) AS rej_qty,
                        SUM(COALESCE(cpl.rej_qty, 0.0) * COALESCE(cpl.weight, 0.0)) AS rej_wt
                    FROM casting_core_production_line cpl
                    JOIN casting_core_production cp ON cpl.production_id = cp.id
                    GROUP BY cp.corebox_id
                ),
                consumed_stats AS (
                    SELECT 
                        pt.id AS corebox_id,
                        SUM(COALESCE((mp.ok_qty * mpl.cavity) * (ccl.no_of_core_box / ccl.per_casting), 0.0)) AS consumed_qty,
                        SUM(COALESCE((mp.ok_qty * mpl.cavity) * (ccl.no_of_core_box / ccl.per_casting) * ccl.weight, 0.0)) AS consumed_wt
                    FROM product_template pt
                    JOIN casting_core_line ccl ON ccl.core_id = pt.id
                    JOIN casting_molding_production_line mpl ON mpl.pattern_id = pt.pattern_id
                    JOIN casting_molding_production mp ON mpl.production_id = mp.id
                    WHERE ccl.used_for_production = true
                      AND ccl.per_casting > 0.0
                      AND mp.state = 'registered'
                    GROUP BY pt.id
                ),
                balance_stats AS (
                    SELECT 
                        pp.product_tmpl_id AS corebox_id,
                        SUM(COALESCE(sq.quantity, 0.0)) AS qty
                    FROM stock_quant sq
                    JOIN product_product pp ON sq.product_id = pp.id
                    JOIN stock_location sl ON sq.location_id = sl.id
                    WHERE sl.usage = 'internal'
                    GROUP BY pp.product_tmpl_id
                )
                SELECT
                    pp.id AS id,
                    ROW_NUMBER() OVER (ORDER BY pt.name->>'en_US', pp.id) AS sr_no,
                    pp.product_tmpl_id AS product_tmpl_id,
                    
                    -- Opening Stock calculation
                    COALESCE(op.qty, 0.0) AS opening_qty,
                    COALESCE(op.qty, 0.0) * COALESCE(ci.unit_weight, 0.0) AS opening_wt,
                    
                    COALESCE(p.prod_qty, 0.0) AS prod_qty,
                    COALESCE(p.prod_qty, 0.0) * COALESCE(ci.unit_weight, 0.0) AS prod_wt,
                    
                    COALESCE(p.rej_qty, 0.0) AS rej_qty,
                    COALESCE(p.rej_qty, 0.0) * COALESCE(ci.unit_weight, 0.0) AS rej_wt,
                    
                    -- Stock Adjustment calculation
                    (
                        COALESCE(bal.qty, 0.0) - (COALESCE(op.qty, 0.0) + (COALESCE(p.prod_qty, 0.0) - COALESCE(p.rej_qty, 0.0)) - COALESCE(c.consumed_qty, 0.0))
                    ) AS adj_qty,
                    (
                        COALESCE(bal.qty, 0.0) - (COALESCE(op.qty, 0.0) + (COALESCE(p.prod_qty, 0.0) - COALESCE(p.rej_qty, 0.0)) - COALESCE(c.consumed_qty, 0.0))
                    ) * COALESCE(ci.unit_weight, 0.0) AS adj_wt,
                    
                    COALESCE(c.consumed_qty, 0.0) AS consumed_qty,
                    COALESCE(c.consumed_qty, 0.0) * COALESCE(ci.unit_weight, 0.0) AS consumed_wt,
                    
                    COALESCE(bal.qty, 0.0) AS balance_qty,
                    COALESCE(bal.qty, 0.0) * COALESCE(ci.unit_weight, 0.0) AS balance_wt
                    
                FROM product_template pt
                JOIN product_product pp ON pp.product_tmpl_id = pt.id
                LEFT JOIN core_info ci ON ci.pt_id = pt.id
                LEFT JOIN opening_stats op ON op.corebox_id = pt.id
                LEFT JOIN prod_stats p ON p.corebox_id = pt.id
                LEFT JOIN consumed_stats c ON c.corebox_id = pt.id
                LEFT JOIN balance_stats bal ON bal.corebox_id = pt.id
                WHERE pt.core_ok = true
            );
        """)
