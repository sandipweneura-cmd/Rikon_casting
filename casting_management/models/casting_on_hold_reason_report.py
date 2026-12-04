# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingOnHoldReasonReport(models.Model):
    _name = 'casting.on.hold.reason.report'
    _description = 'On Hold Reason Wise Rejection Report'
    _auto = False
    _order = 'reason'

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
    rej_qty = fields.Float(string='Rejection Quantity', readonly=True, digits=(16, 2))
    rej_weight = fields.Float(string='Rejection Weight (Kg)', readonly=True, digits=(16, 3))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_on_hold_reason_report;
            CREATE OR REPLACE VIEW casting_on_hold_reason_report AS (
                SELECT
                    ROW_NUMBER() OVER (ORDER BY rl.reason)::BIGINT AS id,
                    rl.reason AS reason,
                    SUM(COALESCE(rl.rej_qty, 0.0)) AS rej_qty,
                    SUM(COALESCE(rl.rej_qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0)) AS rej_weight
                FROM casting_production_casting_rejection_line rl
                JOIN casting_production_entry pe ON rl.production_id = pe.id
                JOIN product_template pt ON pe.casting_id = pt.id
                WHERE rl.reason IS NOT NULL
                GROUP BY rl.reason
            );
        """)
