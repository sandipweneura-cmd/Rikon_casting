# -*- coding: utf-8 -*-
from odoo import fields, models


class CastingInventoryValueReport(models.Model):
    _name = 'casting.inventory.value.report'
    _description = 'Inventory Report By Value'
    _auto = False
    _order = 'item_type, item_name'

    sr_no           = fields.Char(string='Sr No',         readonly=True)
    product_tmpl_id = fields.Many2one('product.template',   string='Item Name',   readonly=True)
    item_name       = fields.Char(string='Item Name',        readonly=True)
    item_code       = fields.Char(string='Item Code',        readonly=True)
    uom_id          = fields.Many2one('uom.uom',            string='UOM',         readonly=True)
    rate            = fields.Float(string='Rate',            readonly=True, digits=(16, 2))
    stock           = fields.Float(string='Stock',           readonly=True, digits=(16, 3))
    total_value     = fields.Float(string='Total Value',     readonly=True, digits=(16, 2))
    item_type       = fields.Char(string='Item Type', readonly=True)
    metal_grade_id  = fields.Many2one('casting.metal.grade', string='Grade',      readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_inventory_value_report;
            CREATE OR REPLACE VIEW casting_inventory_value_report AS (
                WITH stock_stats AS (
                    SELECT
                        pp.product_tmpl_id  AS pt_id,
                        SUM(COALESCE(sq.quantity, 0.0)) AS qty
                    FROM stock_quant sq
                    JOIN product_product pp  ON sq.product_id  = pp.id
                    JOIN stock_location  loc ON sq.location_id = loc.id
                    WHERE loc.usage = 'internal'
                      AND sq.quantity > 0
                    GROUP BY pp.product_tmpl_id
                )
                SELECT
                    pt.id   AS id,
                    ROW_NUMBER() OVER (
                        ORDER BY
                            CASE WHEN pt.casting_ok THEN 0 ELSE 1 END,
                            pt.name->>'en_US'
                    )::TEXT                                                  AS sr_no,
                    pt.id                                                   AS product_tmpl_id,
                    pt.name->>'en_US'                                       AS item_name,
                    pt.default_code                                         AS item_code,
                    pt.uom_id                                               AS uom_id,
                    COALESCE(
                        NULLIF(
                            COALESCE(
                                (SELECT value::numeric
                                 FROM jsonb_each_text(pp.standard_price)
                                 LIMIT 1), 0.0
                            ), 0.0
                        ),
                        pt.list_price,
                        0.0
                    )                                                       AS rate,
                    COALESCE(ss.qty, 0.0)                                   AS stock,
                    COALESCE(
                        NULLIF(
                            COALESCE(
                                (SELECT value::numeric
                                 FROM jsonb_each_text(pp.standard_price)
                                 LIMIT 1), 0.0
                            ), 0.0
                        ),
                        pt.list_price,
                        0.0
                    ) * COALESCE(ss.qty, 0.0)                              AS total_value,
                    CASE WHEN pt.casting_ok
                         THEN 'Casting'
                         ELSE 'Raw Material'
                    END                                                     AS item_type,
                    CASE WHEN pt.casting_ok
                         THEN pt.spec_metal_name_id
                         ELSE NULL
                    END                                                     AS metal_grade_id
                FROM product_template pt
                JOIN product_product pp ON pp.product_tmpl_id = pt.id
                LEFT JOIN stock_stats ss ON ss.pt_id = pt.id
                WHERE pt.active = true
                  AND COALESCE(ss.qty, 0.0) > 0
            );
        """)

