# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingRejectionSummaryReport(models.Model):
    _name = 'casting.rejection.summary.report'
    _description = 'Rejection Summary Report'
    _auto = False
    _order = 'id desc'

    heat_no_id = fields.Many2one('casting.melting.entry', string='Heat No', readonly=True)
    casting_id = fields.Many2one('product.template', string='Casting Name', readonly=True)
    production_qty = fields.Float(string='Production Qty', readonly=True, digits=(16, 2))
    total_rej_qty = fields.Float(string='Rej Qty', readonly=True, digits=(16, 2))
    
    # Pivoted Rejection Reasons
    short_pouring = fields.Float(string='Short Pouring', readonly=True, digits=(16, 2))
    extra_metal = fields.Float(string='Extra Metal', readonly=True, digits=(16, 2))
    cold = fields.Float(string='Cold', readonly=True, digits=(16, 2))
    blow_holes = fields.Float(string='Blow Holes', readonly=True, digits=(16, 2))
    scar = fields.Float(string='Scar', readonly=True, digits=(16, 2))
    mould_shift = fields.Float(string='Mould Shift', readonly=True, digits=(16, 2))
    shrinkage = fields.Float(string='Shrinkage', readonly=True, digits=(16, 2))
    mould_leakage = fields.Float(string='Mould Leakage', readonly=True, digits=(16, 2))
    fettling_damage = fields.Float(string='Fettling Damage', readonly=True, digits=(16, 2))
    extra_metal_on_core_area = fields.Float(string='Extra Metal On Core Area', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_rejection_summary_report;
            CREATE OR REPLACE VIEW casting_rejection_summary_report AS (
                SELECT
                    ROW_NUMBER() OVER (ORDER BY pe.date DESC, pe.id DESC)::BIGINT AS id,
                    rl.heat_no_id AS heat_no_id,
                    pe.casting_id AS casting_id,
                    COALESCE(pe.qty, 0.0) AS production_qty,
                    SUM(COALESCE(rl.rej_qty, 0.0)) AS total_rej_qty,
                    SUM(CASE WHEN rl.reason IN ('short_pouring', 'pour_short') THEN COALESCE(rl.rej_qty, 0.0) ELSE 0.0 END) AS short_pouring,
                    SUM(CASE WHEN rl.reason = 'extra_metal' THEN COALESCE(rl.rej_qty, 0.0) ELSE 0.0 END) AS extra_metal,
                    SUM(CASE WHEN rl.reason IN ('cold', 'cold_shut') THEN COALESCE(rl.rej_qty, 0.0) ELSE 0.0 END) AS cold,
                    SUM(CASE WHEN rl.reason IN ('blow_holes', 'blow_hole') THEN COALESCE(rl.rej_qty, 0.0) ELSE 0.0 END) AS blow_holes,
                    SUM(CASE WHEN rl.reason = 'scar' THEN COALESCE(rl.rej_qty, 0.0) ELSE 0.0 END) AS scar,
                    SUM(CASE WHEN rl.reason = 'mould_shift' THEN COALESCE(rl.rej_qty, 0.0) ELSE 0.0 END) AS mould_shift,
                    SUM(CASE WHEN rl.reason = 'shrinkage' THEN COALESCE(rl.rej_qty, 0.0) ELSE 0.0 END) AS shrinkage,
                    SUM(CASE WHEN rl.reason = 'mould_leakage' THEN COALESCE(rl.rej_qty, 0.0) ELSE 0.0 END) AS mould_leakage,
                    SUM(CASE WHEN rl.reason = 'fettling_damage' THEN COALESCE(rl.rej_qty, 0.0) ELSE 0.0 END) AS fettling_damage,
                    SUM(CASE WHEN rl.reason = 'extra_metal_on_core_area' THEN COALESCE(rl.rej_qty, 0.0) ELSE 0.0 END) AS extra_metal_on_core_area
                FROM casting_production_casting_rejection_line rl
                JOIN casting_production_entry pe ON rl.production_id = pe.id
                GROUP BY rl.heat_no_id, pe.casting_id, pe.qty, pe.date, pe.id
            );
        """)
