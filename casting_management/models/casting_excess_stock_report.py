# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingExcessStockReport(models.Model):
    _name = 'casting.excess.stock.report'
    _description = 'Excess Stock Report'
    _auto = False
    _order = 'product_tmpl_id'

    sr_no = fields.Integer(string='Sr No', readonly=True)
    product_tmpl_id = fields.Many2one('product.template', string='Casting Name', readonly=True)
    pattern_id = fields.Many2one('product.template', string='Pattern Code', readonly=True)
    item_code = fields.Char(string='Casting Code', readonly=True)
    metal_grade_id = fields.Many2one('casting.metal.grade', string='Metal Grade', readonly=True)
    drawing_no = fields.Char(string='Drawing No', readonly=True)
    pending_qty = fields.Float(string='Pending Qty', readonly=True)
    safety_stock = fields.Float(string='Safety Stock', readonly=True)
    stock_qty = fields.Float(string='Stock', readonly=True)
    per_pc_weight = fields.Float(string='Per Pc Weight', readonly=True)
    excess_stock = fields.Float(string='Excess Stock', readonly=True)

    def init(self):
        # Check if short_close_qty column exists in sale_order_line table
        self.env.cr.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='sale_order_line' AND column_name='short_close_qty';
        """)
        short_close_qty_col = 'sol.short_close_qty' if self.env.cr.fetchone() else '0.0'

        self.env.cr.execute(f"""
            DROP VIEW IF EXISTS casting_excess_stock_report;
            CREATE OR REPLACE VIEW casting_excess_stock_report AS (
                WITH pending_stats AS (
                    SELECT 
                        sol.product_id,
                        SUM(GREATEST(0.0, sol.product_uom_qty - sol.qty_delivered - COALESCE({short_close_qty_col}, 0.0))) AS qty
                    FROM sale_order_line sol
                    JOIN sale_order so ON sol.order_id = so.id
                    WHERE so.state IN ('sale', 'done')
                    GROUP BY sol.product_id
                ),
                balance_stats AS (
                    SELECT 
                        pp.product_tmpl_id AS pt_id,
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
                    pat.id AS pattern_id,
                    pt.default_code AS item_code,
                    pt.spec_metal_name_id AS metal_grade_id,
                    pt.spec_casting_drawing AS drawing_no,
                    COALESCE(pend.qty, 0.0) AS pending_qty,
                    COALESCE(pt.spec_safety_stock, 0.0) AS safety_stock,
                    COALESCE(bal.qty, 0.0) AS stock_qty,
                    COALESCE(pt.spec_after_fettling_weight, 0.0) AS per_pc_weight,
                    COALESCE(bal.qty, 0.0) - COALESCE(pend.qty, 0.0) AS excess_stock
                FROM product_template pt
                JOIN product_product pp ON pp.product_tmpl_id = pt.id
                LEFT JOIN product_template pat ON pt.pattern_id = pat.id
                LEFT JOIN pending_stats pend ON pend.product_id = pp.id
                LEFT JOIN balance_stats bal ON bal.pt_id = pt.id
                WHERE pt.casting_ok = true
                  AND (COALESCE(bal.qty, 0.0) - COALESCE(pend.qty, 0.0)) > 0
            );
        """)

