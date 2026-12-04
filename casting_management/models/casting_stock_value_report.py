# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingStockValueReport(models.Model):
    _name = 'casting.stock.value.report'
    _description = 'Stock Value Report (Store)'
    _auto = False
    _order = 'item_name'

    product_tmpl_id = fields.Many2one('product.template', string='Item Name', readonly=True)
    item_name = fields.Char(string='Item Name', readonly=True)
    item_code = fields.Char(string='Item Code', readonly=True)
    uom_id = fields.Many2one('uom.uom', string='UOM', readonly=True)
    group_id = fields.Many2one('casting.supplier.group', string='Group', readonly=True)
    sub_group_id = fields.Many2one('casting.supplier.subgroup', string='Sub Group', readonly=True)
    
    opening_qty = fields.Float(string='Opening Qty', readonly=True, digits=(16, 3))
    rate_opening = fields.Float(string='Unit Rate (Opening)', readonly=True, digits=(16, 2))
    opening_value = fields.Float(string='Opening Value', readonly=True, digits=(16, 2))
    
    inward_qty = fields.Float(string='Inward Qty', readonly=True, digits=(16, 3))
    rate_inward = fields.Float(string='Unit Rate (Inward)', readonly=True, digits=(16, 2))
    inward_value = fields.Float(string='Inward Value', readonly=True, digits=(16, 2))
    
    issue_qty = fields.Float(string='Issue Qty', readonly=True, digits=(16, 3))
    rate_issue = fields.Float(string='Unit Rate (Issue)', readonly=True, digits=(16, 2))
    issue_value = fields.Float(string='Issue Value', readonly=True, digits=(16, 2))
    
    closing_qty = fields.Float(string='Closing Qty', readonly=True, digits=(16, 3))
    rate_closing = fields.Float(string='Unit Rate (Closing)', readonly=True, digits=(16, 2))
    closing_value = fields.Float(string='Closing Value', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_stock_value_report;
            CREATE OR REPLACE VIEW casting_stock_value_report AS (
                WITH
                -- closing stock from store locations (internal, non-floor)
                closing_stats AS (
                    SELECT
                        pp.product_tmpl_id AS pt_id,
                        SUM(COALESCE(sq.quantity, 0.0)) AS qty
                    FROM stock_quant sq
                    JOIN product_product pp ON sq.product_id = pp.id
                    JOIN stock_location sl ON sq.location_id = sl.id
                    WHERE sl.usage = 'internal'
                      AND NOT (sl.complete_name ILIKE '%floor%')
                    GROUP BY pp.product_tmpl_id
                ),
                -- inward moves to store locations
                inward_stats AS (
                    SELECT
                        pp.product_tmpl_id AS pt_id,
                        SUM(COALESCE(sm.quantity, 0.0)) AS qty
                    FROM stock_move sm
                    JOIN product_product pp ON sm.product_id = pp.id
                    JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                    JOIN stock_location sl_src ON sm.location_id = sl_src.id
                    WHERE sm.state = 'done'
                      AND sl_dest.usage = 'internal'
                      AND NOT (sl_dest.complete_name ILIKE '%floor%')
                      -- exclude internal moves within store locations
                      AND NOT (sl_src.usage = 'internal' AND NOT (sl_src.complete_name ILIKE '%floor%'))
                    GROUP BY pp.product_tmpl_id
                ),
                -- issue moves from store locations
                issue_stats AS (
                    SELECT
                        pp.product_tmpl_id AS pt_id,
                        SUM(COALESCE(sm.quantity, 0.0)) AS qty
                    FROM stock_move sm
                    JOIN product_product pp ON sm.product_id = pp.id
                    JOIN stock_location sl_src ON sm.location_id = sl_src.id
                    JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                    WHERE sm.state = 'done'
                      AND sl_src.usage = 'internal'
                      AND NOT (sl_src.complete_name ILIKE '%floor%')
                      -- exclude internal moves within store locations
                      AND NOT (sl_dest.usage = 'internal' AND NOT (sl_dest.complete_name ILIKE '%floor%'))
                    GROUP BY pp.product_tmpl_id
                )
                SELECT
                    pt.id AS id,
                    pt.id AS product_tmpl_id,
                    pt.name->>'en_US' AS item_name,
                    pt.default_code AS item_code,
                    pt.uom_id AS uom_id,
                    pt.item_group_id AS group_id,
                    pt.item_subgroup_id AS sub_group_id,
                    -- Closing
                    COALESCE(cs.qty, 0.0) AS closing_qty,
                    COALESCE(NULLIF(COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0), 0.0), pt.list_price, 0.0) AS rate_closing,
                    COALESCE(cs.qty, 0.0) * COALESCE(NULLIF(COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0), 0.0), pt.list_price, 0.0) AS closing_value,
                    -- Inward
                    COALESCE(ins.qty, 0.0) AS inward_qty,
                    COALESCE(NULLIF(COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0), 0.0), pt.list_price, 0.0) AS rate_inward,
                    COALESCE(ins.qty, 0.0) * COALESCE(NULLIF(COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0), 0.0), pt.list_price, 0.0) AS inward_value,
                    -- Issue
                    COALESCE(isus.qty, 0.0) AS issue_qty,
                    COALESCE(NULLIF(COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0), 0.0), pt.list_price, 0.0) AS rate_issue,
                    COALESCE(isus.qty, 0.0) * COALESCE(NULLIF(COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0), 0.0), pt.list_price, 0.0) AS issue_value,
                    -- Opening
                    (COALESCE(cs.qty, 0.0) - COALESCE(ins.qty, 0.0) + COALESCE(isus.qty, 0.0)) AS opening_qty,
                    COALESCE(NULLIF(COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0), 0.0), pt.list_price, 0.0) AS rate_opening,
                    (COALESCE(cs.qty, 0.0) - COALESCE(ins.qty, 0.0) + COALESCE(isus.qty, 0.0)) * COALESCE(NULLIF(COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0), 0.0), pt.list_price, 0.0) AS opening_value
                FROM product_template pt
                JOIN product_product pp ON pp.product_tmpl_id = pt.id
                LEFT JOIN closing_stats cs ON cs.pt_id = pt.id
                LEFT JOIN inward_stats ins ON ins.pt_id = pt.id
                LEFT JOIN issue_stats isus ON isus.pt_id = pt.id
                WHERE pt.active = true
                  AND (
                    COALESCE(cs.qty, 0.0) != 0.0 OR
                    COALESCE(ins.qty, 0.0) != 0.0 OR
                    COALESCE(isus.qty, 0.0) != 0.0
                  )
            );
        """)
