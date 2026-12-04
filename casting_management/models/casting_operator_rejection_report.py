# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingOperatorRejectionReport(models.Model):
    _name = 'casting.operator.rejection.report'
    _description = 'Operator Wise Casting Rejection Report'
    _auto = False
    _order = 'rej_qty desc'

    molder_id = fields.Many2one('hr.employee', string='Molder Name', readonly=True)
    casting_id = fields.Many2one('product.template', string='Casting Name', readonly=True)
    casting_code = fields.Char(string='CastingCode', readonly=True)
    rej_qty = fields.Float(string='Rej Qty', readonly=True, digits=(16, 2))
    weight = fields.Float(string='Weight', readonly=True, digits=(16, 3))
    reason = fields.Text(string='Reason', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_operator_rejection_report;
            CREATE OR REPLACE VIEW casting_operator_rejection_report AS (
                SELECT
                    ROW_NUMBER() OVER (ORDER BY mp.date DESC, mp.id DESC)::BIGINT AS id,
                    emp.id AS molder_id,
                    pt.id AS casting_id,
                    pt.default_code AS casting_code,
                    COALESCE(mp.rej_qty, 0.0) AS rej_qty,
                    COALESCE(pt.spec_after_fettling_weight, 0.0) AS weight,
                    mp.rejection_reason AS reason
                FROM casting_molding_production mp
                JOIN hr_employee emp ON mp.molder_id = emp.id
                LEFT JOIN casting_molding_production_line mpl ON mpl.production_id = mp.id
                LEFT JOIN product_template pt ON mpl.casting_id = pt.id
                WHERE mp.rej_qty > 0.0
                  AND mp.state = 'registered'
            );
        """)
