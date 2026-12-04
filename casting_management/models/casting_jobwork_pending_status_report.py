# -*- coding: utf-8 -*-
from odoo import fields, models


class CastingJobworkPendingStatusReport(models.Model):
    _name = 'casting.jobwork.pending.status.report'
    _description = 'Pending Job Work Status'
    _auto = False
    _order = 'jo_date desc, id desc'

    item_name = fields.Char(string='Item Name', readonly=True)
    item_code = fields.Char(string='Item Code', readonly=True)
    metal_name = fields.Char(string='Metal Name', readonly=True)
    jo_no = fields.Char(string='JO NO', readonly=True)
    jo_date = fields.Date(string='JO Date', readonly=True)
    outward_qty = fields.Float(string='Outward Qty', readonly=True, digits=(16, 2))
    inward_qty = fields.Float(string='Inward Qty', readonly=True, digits=(16, 2))
    pending_qty = fields.Float(string='Pending Qty', readonly=True, digits=(16, 2))
    per_pc_weight = fields.Float(string='Per Pc Weight', readonly=True, digits=(16, 3))
    pending_weight = fields.Float(string='Pending Weight', readonly=True, digits=(16, 3))
    lying_since_days = fields.Integer(string='Lying Since Days', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_jobwork_pending_status_report;
            CREATE OR REPLACE VIEW casting_jobwork_pending_status_report AS (
                SELECT
                    pol.id AS id,
                    pt.name->>'en_US' AS item_name,
                    pt.default_code AS item_code,
                    cmg.name AS metal_name,
                    po.name AS jo_no,
                    CAST(po.date_order AS DATE) AS jo_date,
                    COALESCE(pol.product_qty, 0.0) AS outward_qty,
                    COALESCE(pol.qty_received, 0.0) AS inward_qty,
                    GREATEST(COALESCE(pol.product_qty, 0.0) - COALESCE(pol.qty_received, 0.0), 0.0) AS pending_qty,
                    COALESCE(pt.spec_after_fettling_weight, 0.0) AS per_pc_weight,
                    GREATEST(COALESCE(pol.product_qty, 0.0) - COALESCE(pol.qty_received, 0.0), 0.0)
                        * COALESCE(pt.spec_after_fettling_weight, 0.0) AS pending_weight,
                    EXTRACT(DAY FROM (NOW() - po.date_order))::INTEGER AS lying_since_days
                FROM purchase_order_line pol
                JOIN purchase_order po ON pol.order_id = po.id
                JOIN product_product pp ON pol.product_id = pp.id
                JOIN product_template pt ON pp.product_tmpl_id = pt.id
                LEFT JOIN casting_metal_grade cmg ON pt.spec_metal_name_id = cmg.id
                WHERE po.state IN ('purchase', 'done')
                  AND COALESCE(pol.product_qty, 0.0) > COALESCE(pol.qty_received, 0.0)
            );
        """)
