# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingReasonRejectionReport(models.Model):
    _name = 'casting.reason.rejection.report'
    _description = 'Reason Wise Rejection Report'
    _auto = False
    _order = 'reason, rej_qty desc'

    reason = fields.Selection([
        ('blow_hole', 'Blow Hole'),
        ('sand_inclusion', 'Sand Inclusion'),
        ('pin_hole', 'Pin Hole'),
        ('crack', 'Crack'),
        ('shrinkage', 'Shrinkage'),
        ('slag_inclusion', 'Slag Inclusion'),
        ('cold_shut', 'Cold Shut'),
        ('misrun', 'Misrun'),
        ('pour_short', 'Pour Short'),
        ('defect', 'General Defect'),
        ('other', 'Other'),
    ], string='Reason', readonly=True)
    casting_id = fields.Many2one('product.template', string='Casting Name', readonly=True)
    casting_code = fields.Char(string='Casting Code', readonly=True)
    rej_qty = fields.Float(string='Reject Qty', readonly=True, digits=(16, 2))
    rej_weight = fields.Float(string='Rejected Qty Weight', readonly=True, digits=(16, 3))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_reason_rejection_report;
            CREATE OR REPLACE VIEW casting_reason_rejection_report AS (
                SELECT
                    ROW_NUMBER() OVER (ORDER BY rl.reason, pt.id)::BIGINT AS id,
                    rl.reason AS reason,
                    pt.id AS casting_id,
                    pt.default_code AS casting_code,
                    SUM(COALESCE(rl.rej_qty, 0.0)) AS rej_qty,
                    SUM(COALESCE(rl.rej_qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0)) AS rej_weight
                FROM casting_production_casting_rejection_line rl
                JOIN casting_production_entry pe ON rl.production_id = pe.id
                JOIN product_template pt ON pe.casting_id = pt.id
                WHERE rl.reason IS NOT NULL
                GROUP BY rl.reason, pt.id, pt.default_code
            );
        """)
