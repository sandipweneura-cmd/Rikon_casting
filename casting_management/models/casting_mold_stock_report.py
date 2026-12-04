# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingMoldStockReport(models.Model):
    _name = 'casting.mold.stock.report'
    _description = 'Mold Stock Breakup Report'
    _auto = False
    _order = 'pattern_code'

    sr_no = fields.Char(string='Sr No', readonly=True)
    pattern_tmpl_id = fields.Many2one('product.template', string='Pattern', readonly=True)
    pattern_code = fields.Char(string='Pattern Code', readonly=True)
    opening_stock = fields.Float(string='Opening Stock', readonly=True)
    mold_qty = fields.Float(string='Mold Qty', readonly=True)
    poured_qty = fields.Float(string='Poured Qty', readonly=True)
    rej_qty = fields.Float(string='Rej Qty', readonly=True)
    closing_stock = fields.Float(string='Closing Stock', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_mold_stock_report;
            CREATE OR REPLACE VIEW casting_mold_stock_report AS (
                WITH
                -- Molded quantities from molding production entries grouped by pattern
                molding_stats AS (
                    SELECT
                        cmpl.pattern_id                         AS pat_id,
                        SUM(COALESCE(cmp.ok_qty, 0.0))          AS mold_qty,
                        SUM(COALESCE(cmp.rej_qty, 0.0))         AS rej_qty
                    FROM casting_molding_production_line cmpl
                    JOIN casting_molding_production cmp ON cmpl.production_id = cmp.id
                    WHERE cmp.state = 'registered'
                    GROUP BY cmpl.pattern_id
                ),
                -- Poured molds from pouring entry lines grouped by pattern
                pouring_stats AS (
                    SELECT
                        cpel.pattern_id                         AS pat_id,
                        SUM(COALESCE(cpel.mold_qty, 0.0))       AS poured_qty
                    FROM casting_pouring_entry_line cpel
                    JOIN casting_pouring_entry cpe ON cpel.pouring_id = cpe.id
                    WHERE cpe.state = 'registered'
                    GROUP BY cpel.pattern_id
                ),
                -- Combine all patterns that have any transaction
                all_patterns AS (
                    SELECT pat_id FROM molding_stats
                    UNION
                    SELECT pat_id FROM pouring_stats
                )
                SELECT
                    pat.id                                                      AS id,
                    ROW_NUMBER() OVER (ORDER BY COALESCE(NULLIF(pat.default_code, ''), pat.name->>'en_US'))::TEXT          AS sr_no,
                    pat.id                                                      AS pattern_tmpl_id,
                    COALESCE(NULLIF(pat.default_code, ''), pat.name->>'en_US')  AS pattern_code,
                    0.0                                                         AS opening_stock,
                    COALESCE(ms.mold_qty, 0.0)                                  AS mold_qty,
                    COALESCE(ps.poured_qty, 0.0)                                AS poured_qty,
                    COALESCE(ms.rej_qty, 0.0)                                   AS rej_qty,
                    (0.0 + COALESCE(ms.mold_qty, 0.0) - COALESCE(ps.poured_qty, 0.0)) AS closing_stock
                FROM all_patterns ap
                JOIN product_template pat ON ap.pat_id = pat.id
                LEFT JOIN molding_stats ms ON ms.pat_id = ap.pat_id
                LEFT JOIN pouring_stats ps ON ps.pat_id = ap.pat_id
            );
        """)
