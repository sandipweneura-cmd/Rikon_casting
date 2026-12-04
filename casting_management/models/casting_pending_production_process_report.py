# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingPendingProductionProcessReport(models.Model):
    _name = 'casting.pending.production.process.report'
    _description = 'Pending Production Processes Report'
    _auto = False
    _order = 'pending_qty desc, product_tmpl_id'

    sequence_display = fields.Char(string='Sr No', readonly=True)
    partner_id = fields.Many2one('res.partner', string='Customer Name', readonly=True)
    product_tmpl_id = fields.Many2one('product.template', string='Casting Name', readonly=True)
    casting_code = fields.Char(string='Casting Code', readonly=True)
    metal_grade_id = fields.Many2one('casting.metal.grade', string='Grade', readonly=True)
    pending_qty = fields.Float(string='Pending Qty', readonly=True, digits=(16, 2))
    net_weight = fields.Float(string='Per Pc Weight', readonly=True, digits=(16, 3))
    total_weight = fields.Float(string='Total Weight', readonly=True, digits=(16, 3))

    def init(self):
        # Check if short_close_qty column exists in sale_order_line table
        self.env.cr.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='sale_order_line' AND column_name='short_close_qty';
        """)
        short_close_qty_col = 'sol.short_close_qty' if self.env.cr.fetchone() else '0.0'

        self.env.cr.execute(f"""
            DROP VIEW IF EXISTS casting_pending_production_process_report;
            CREATE OR REPLACE VIEW casting_pending_production_process_report AS (
                SELECT
                    sol.id AS id,
                    ROW_NUMBER() OVER (ORDER BY 
                        GREATEST(0.0, sol.product_uom_qty - COALESCE(sol.qty_delivered, 0.0) - COALESCE({short_close_qty_col}, 0.0)) DESC,
                        sol.id
                    )::TEXT AS sequence_display,
                    so.partner_id AS partner_id,
                    pt.id AS product_tmpl_id,
                    pt.default_code AS casting_code,
                    pt.spec_metal_name_id AS metal_grade_id,
                    GREATEST(0.0, sol.product_uom_qty - COALESCE(sol.qty_delivered, 0.0) - COALESCE({short_close_qty_col}, 0.0)) AS pending_qty,
                    COALESCE(pt.spec_after_fettling_weight, 0.0) AS net_weight,
                    GREATEST(0.0, sol.product_uom_qty - COALESCE(sol.qty_delivered, 0.0) - COALESCE({short_close_qty_col}, 0.0)) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS total_weight
                FROM sale_order_line sol
                JOIN sale_order so ON sol.order_id = so.id
                JOIN product_product pp ON sol.product_id = pp.id
                JOIN product_template pt ON pp.product_tmpl_id = pt.id
                WHERE pt.casting_ok = true
                  AND so.state = 'sale'
                  AND GREATEST(0.0, sol.product_uom_qty - COALESCE(sol.qty_delivered, 0.0) - COALESCE({short_close_qty_col}, 0.0)) > 0.0
            );
        """)

