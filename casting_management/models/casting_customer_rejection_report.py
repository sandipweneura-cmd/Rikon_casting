# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingCustomerRejectionReport(models.Model):
    _name = 'casting.customer.rejection.report'
    _description = 'Customer Rejection Report'
    _auto = False
    _order = 'casting_id'

    casting_id = fields.Many2one('product.template', string='Casting Name', readonly=True)
    casting_code = fields.Char(string='Casting Code', readonly=True)
    bh_qty = fields.Float(string='BH', readonly=True, digits=(16, 2))
    shr_qty = fields.Float(string='SHR', readonly=True, digits=(16, 2))
    total_rej = fields.Float(string='Total Rej.', readonly=True, digits=(16, 2))
    total_wt = fields.Float(string='Total Wt.', readonly=True, digits=(16, 3))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_customer_rejection_report;
            CREATE OR REPLACE VIEW casting_customer_rejection_report AS (
                SELECT
                    ROW_NUMBER() OVER (ORDER BY pt.id)::BIGINT AS id,
                    pt.id AS casting_id,
                    pt.default_code AS casting_code,
                    SUM(CASE WHEN rl.reason = 'blow_hole' THEN rl.rej_qty ELSE 0.0 END) AS bh_qty,
                    SUM(CASE WHEN rl.reason = 'shrinkage' THEN rl.rej_qty ELSE 0.0 END) AS shr_qty,
                    SUM(COALESCE(rl.rej_qty, 0.0)) AS total_rej,
                    SUM(COALESCE(rl.rej_qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0)) AS total_wt
                FROM casting_production_casting_rejection_line rl
                JOIN casting_production_entry pe ON rl.production_id = pe.id
                JOIN product_template pt ON pe.casting_id = pt.id
                GROUP BY pt.id, pt.default_code
            );
        """)
