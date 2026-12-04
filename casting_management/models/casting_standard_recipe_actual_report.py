# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingStandardRecipeActualReport(models.Model):
    _name = 'casting.standard.recipe.actual.report'
    _description = 'Standard Recipe Vs Actual Material Consumption Report'
    _auto = False
    _order = 'melting_id desc, raw_material_id'

    melting_id = fields.Many2one('casting.melting.entry', string='Heat/Melting Entry', readonly=True)
    raw_material_id = fields.Many2one('product.template', string='Item Name (Item Code)', readonly=True)
    standard_price = fields.Float(string='MAP (Per Kg)', readonly=True, digits=(16, 2))
    std_qty = fields.Float(string='Std Qty', readonly=True, digits=(16, 2))
    std_cost = fields.Float(string='Std Cost', readonly=True, digits=(16, 2))
    actual_qty = fields.Float(string='Actual Consumption', readonly=True, digits=(16, 2))
    actual_cost = fields.Float(string='Actual Cost', readonly=True, digits=(16, 2))
    difference = fields.Float(string='Difference', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_standard_recipe_actual_report;
            CREATE OR REPLACE VIEW casting_standard_recipe_actual_report AS (
                WITH
                heat_items AS (
                    SELECT DISTINCT melting_id, raw_material_id
                    FROM casting_melting_consumption_line
                    UNION
                    SELECT me.id AS melting_id, rl.raw_material_id
                    FROM casting_melting_entry me
                    JOIN casting_metal_charge_recipe_line rl ON rl.metal_grade_id = me.metal_grade_id
                ),
                actual_cons AS (
                    SELECT melting_id, raw_material_id, SUM(COALESCE(consumption_qty, 0.0)) AS actual_qty
                    FROM casting_melting_consumption_line
                    GROUP BY melting_id, raw_material_id
                )
                SELECT
                    ROW_NUMBER() OVER (ORDER BY me.date DESC, me.id DESC, pt.id)::BIGINT AS id,
                    me.id AS melting_id,
                    pt.id AS raw_material_id,
                    COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0) AS standard_price,
                    -- Std Qty
                    COALESCE(me.total_charging_qty, 0.0) * (COALESCE(rl.ratio, 0.0) / 100.0) AS std_qty,
                    -- Std Cost
                    (COALESCE(me.total_charging_qty, 0.0) * (COALESCE(rl.ratio, 0.0) / 100.0)) * COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0) AS std_cost,
                    -- Actual Consumption
                    COALESCE(cl.actual_qty, 0.0) AS actual_qty,
                    -- Actual Cost
                    COALESCE(cl.actual_qty, 0.0) * COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0) AS actual_cost,
                    -- Difference
                    (COALESCE(cl.actual_qty, 0.0) * COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0)) - ((COALESCE(me.total_charging_qty, 0.0) * (COALESCE(rl.ratio, 0.0) / 100.0)) * COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0)) AS difference
                FROM heat_items hi
                JOIN casting_melting_entry me ON hi.melting_id = me.id
                JOIN product_template pt ON hi.raw_material_id = pt.id
                JOIN product_product pp ON pp.product_tmpl_id = pt.id
                LEFT JOIN casting_metal_charge_recipe_line rl ON rl.metal_grade_id = me.metal_grade_id AND rl.raw_material_id = pt.id
                LEFT JOIN actual_cons cl ON cl.melting_id = me.id AND cl.raw_material_id = pt.id
            );
        """)
