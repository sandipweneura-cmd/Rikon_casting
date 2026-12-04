# -*- coding: utf-8 -*-
from odoo import fields, models


class CastingShellRejectionReport(models.Model):
    _name = 'casting.shell.rejection.report'
    _description = 'Shell Rejection Report'
    _auto = False
    _order = 'date desc, core_name'

    date = fields.Date(string='Date', readonly=True)
    core_name = fields.Char(string='Core Name', readonly=True)
    machine_name = fields.Char(string='Machine Name', readonly=True)
    rej_qty = fields.Float(string='Rej Qty', readonly=True, digits=(16, 2))
    total_rej_wt = fields.Float(string='Total Rej Wt', readonly=True, digits=(16, 3))
    reason = fields.Char(string='Reason', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_shell_rejection_report;
            CREATE OR REPLACE VIEW casting_shell_rejection_report AS (
                SELECT
                    crl.id AS id,
                    pe.date AS date,
                    cb.name->>'en_US' AS core_name,
                    eq.name AS machine_name,
                    COALESCE(crl.rej_qty, 0.0) AS rej_qty,
                    COALESCE(crl.rej_qty, 0.0) * COALESCE(cb.spec_after_fettling_weight, 0.0) AS total_rej_wt,
                    crl.reason AS reason
                FROM casting_production_core_rejection_line crl
                JOIN casting_production_entry pe ON pe.id = crl.production_id
                LEFT JOIN product_template cb ON cb.id = crl.corebox_id
                LEFT JOIN casting_equipment eq ON eq.id = pe.machine_id
                WHERE pe.stage = 'core_rejection_entry'
            );
        """)
