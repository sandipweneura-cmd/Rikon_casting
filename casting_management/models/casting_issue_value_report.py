# -*- coding: utf-8 -*-
from odoo import fields, models


class CastingIssueValueReport(models.Model):
    _name = 'casting.issue.value.report'
    _description = 'Issue Report Value Wise'
    _auto = False
    _order = 'group_id, sub_group_id, product_tmpl_id'

    sr_no           = fields.Char(string='Sr No',           readonly=True)
    group_id        = fields.Many2one('casting.supplier.group',    string='Group Name',     readonly=True)
    sub_group_id    = fields.Many2one('casting.supplier.subgroup', string='Sub Group Name', readonly=True)
    product_tmpl_id = fields.Many2one('product.template',         string='Item Name',      readonly=True)
    item_name       = fields.Char(string='Item Name',       readonly=True)
    quantity        = fields.Float(string='Quantity',       readonly=True, digits=(16, 3))
    uom_id          = fields.Many2one('uom.uom',            string='UOM',           readonly=True)
    rate            = fields.Float(string='Rate',           readonly=True, digits=(16, 2))
    value           = fields.Float(string='Value',          readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_issue_value_report;
            CREATE OR REPLACE VIEW casting_issue_value_report AS (
                WITH issue_moves AS (
                    SELECT
                        pp.id                   AS pp_id,
                        pp.product_tmpl_id      AS pt_id,
                        SUM(sm.quantity)        AS qty,
                        pp.standard_price       AS std_price
                    FROM stock_move sm
                    JOIN product_product  pp      ON sm.product_id       = pp.id
                    JOIN stock_location   sl_src  ON sm.location_id      = sl_src.id
                    JOIN stock_location   sl_dest ON sm.location_dest_id = sl_dest.id
                    WHERE sm.state = 'done'
                      AND sl_src.usage  = 'internal'
                      AND sl_dest.usage IN ('production', 'consume', 'inventory')
                    GROUP BY pp.id, pp.product_tmpl_id, pp.standard_price
                )
                SELECT
                    im.pp_id                                                AS id,
                    ROW_NUMBER() OVER (
                        ORDER BY cg.name, csg.name, pt.name->>'en_US'
                    )::TEXT                                                 AS sr_no,
                    cg.id                                                   AS group_id,
                    csg.id                                                  AS sub_group_id,
                    pt.id                                                   AS product_tmpl_id,
                    pt.name->>'en_US'                                       AS item_name,
                    im.qty                                                  AS quantity,
                    pt.uom_id                                               AS uom_id,
                    COALESCE(
                        (SELECT value::numeric
                         FROM jsonb_each_text(im.std_price)
                         LIMIT 1), 0.0
                    )                                                       AS rate,
                    im.qty * COALESCE(
                        (SELECT value::numeric
                         FROM jsonb_each_text(im.std_price)
                         LIMIT 1), 0.0
                    )                                                       AS value
                FROM issue_moves im
                JOIN product_template pt ON pt.id = im.pt_id
                LEFT JOIN casting_supplier_group    cg  ON pt.item_group_id    = cg.id
                LEFT JOIN casting_supplier_subgroup csg ON pt.item_subgroup_id = csg.id
                WHERE pt.active = true
            );
        """)
