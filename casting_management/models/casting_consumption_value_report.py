# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingConsumptionValueReport(models.Model):
    _name = 'casting.consumption.value.report'
    _description = 'Consumption Report Value Wise'
    _auto = False
    _order = 'group_id, sub_group_id, product_tmpl_id'

    sr_no = fields.Integer(string='Sr No', readonly=True)
    group_id = fields.Many2one('casting.supplier.group', string='Group Name', readonly=True)
    sub_group_id = fields.Many2one('casting.supplier.subgroup', string='Sub Group Name', readonly=True)
    product_tmpl_id = fields.Many2one('product.template', string='Item Name', readonly=True)
    quantity = fields.Float(string='Quantity', digits=(16, 4), readonly=True)
    uom_id = fields.Many2one('uom.uom', string='UOM', readonly=True)
    rate = fields.Float(string='Rate', digits=(16, 4), readonly=True)
    total_rate = fields.Float(string='Total Rate', digits=(16, 4), readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_consumption_value_report;
            CREATE OR REPLACE VIEW casting_consumption_value_report AS (
                WITH all_consumptions AS (
                    -- Source 1: Stock Moves
                    SELECT
                        pp.product_tmpl_id AS product_tmpl_id,
                        sm.quantity AS quantity
                    FROM stock_move sm
                    JOIN product_product pp ON sm.product_id = pp.id
                    JOIN stock_location sl_src ON sm.location_id = sl_src.id
                    JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                    WHERE sm.state = 'done'
                      AND sl_src.usage = 'internal'
                      AND sl_dest.usage = 'production'
                    
                    UNION ALL
                    
                    -- Source 2: Core Production Sand Consumption
                    SELECT
                        pt_line.material_id AS product_tmpl_id,
                        (cp.approx_sand_consumed * (pt_line.usage_per_100_kg / 100.0)) AS quantity
                    FROM casting_core_production cp
                    JOIN casting_sand_type_line pt_line ON cp.sand_type_id = pt_line.sand_type_id
                    WHERE cp.is_applied = True
                    
                    UNION ALL
                    
                    -- Source 3: Molding Production Sand Consumption
                    SELECT
                        pt_line.material_id AS product_tmpl_id,
                        (mp.approx_sand_consumed * (pt_line.usage_per_100_kg / 100.0)) AS quantity
                    FROM casting_molding_production mp
                    JOIN casting_sand_type_line pt_line ON mp.sand_type_id = pt_line.sand_type_id
                    WHERE mp.state = 'registered'
                    
                    UNION ALL
                    
                    -- Source 4: Melting Production Raw Material Consumption
                    SELECT
                        cmcl.raw_material_id AS product_tmpl_id,
                        cmcl.consumption_qty AS quantity
                    FROM casting_melting_consumption_line cmcl
                    JOIN casting_melting_entry cme ON cmcl.melting_id = cme.id
                    WHERE cme.is_applied = True
                ),
                grouped_consumptions AS (
                    SELECT
                        product_tmpl_id,
                        SUM(quantity) AS quantity
                    FROM all_consumptions
                    GROUP BY product_tmpl_id
                )
                SELECT
                    pt.id AS id,
                    ROW_NUMBER() OVER (ORDER BY cg.name, csg.name, pt.id) AS sr_no,
                    cg.id AS group_id,
                    csg.id AS sub_group_id,
                    pt.id AS product_tmpl_id,
                    pt.casting_uom_id AS uom_id,
                    gc.quantity AS quantity,
                    COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0) AS rate,
                    gc.quantity * COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0) AS total_rate
                FROM grouped_consumptions gc
                JOIN product_template pt ON gc.product_tmpl_id = pt.id
                LEFT JOIN product_product pp ON pp.id = (
                    SELECT MIN(id) 
                    FROM product_product 
                    WHERE product_tmpl_id = pt.id
                )
                LEFT JOIN casting_supplier_group cg ON pt.item_group_id = cg.id
                LEFT JOIN casting_supplier_subgroup csg ON pt.item_subgroup_id = csg.id
                GROUP BY pt.id, pp.id, cg.id, csg.id, pt.casting_uom_id, pp.standard_price, gc.quantity, cg.name, csg.name
            );
        """)
