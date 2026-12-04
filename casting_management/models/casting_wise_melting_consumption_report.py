# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingWiseMeltingConsumptionReport(models.Model):
    _name = 'casting.wise.melting.consumption.report'
    _description = 'Casting Wise Melting Consumption Report'
    _auto = False
    _order = 'casting_id, raw_material_id'

    casting_id = fields.Many2one('product.template', string='Casting Name', readonly=True)
    raw_material_id = fields.Many2one('product.template', string='Item Name', readonly=True)
    item_code = fields.Char(string='Item Code', readonly=True)
    consumed_qty = fields.Float(string='Consumed Qty', readonly=True, digits=(16, 3))
    total_cost = fields.Float(string='Total Cost', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_wise_melting_consumption_report;
            CREATE OR REPLACE VIEW casting_wise_melting_consumption_report AS (
                WITH heat_pour_totals AS (
                    SELECT
                        cpe.heat_no_id AS melting_id,
                        SUM(COALESCE(cpel.total_gross_weight, 0.0)) AS total_gross_weight
                    FROM casting_pouring_entry_line cpel
                    JOIN casting_pouring_entry cpe ON cpel.pouring_id = cpe.id
                    WHERE cpe.state = 'registered'
                    GROUP BY cpe.heat_no_id
                )
                SELECT
                    row_number() OVER (ORDER BY cpel.casting_id, cmcl.raw_material_id)::INT AS id,
                    cpel.casting_id AS casting_id,
                    cmcl.raw_material_id AS raw_material_id,
                    pt.default_code AS item_code,
                    -- Allocated Consumed Qty
                    SUM(
                        COALESCE(cmcl.consumption_qty, 0.0) * 
                        (CASE WHEN hpt.total_gross_weight > 0.0 
                              THEN COALESCE(cpel.total_gross_weight, 0.0) / hpt.total_gross_weight 
                              ELSE 0.0 END)
                    ) AS consumed_qty,
                    -- Cost
                    SUM(
                        COALESCE(cmcl.consumption_qty, 0.0) * 
                        (CASE WHEN hpt.total_gross_weight > 0.0 
                              THEN COALESCE(cpel.total_gross_weight, 0.0) / hpt.total_gross_weight 
                              ELSE 0.0 END)
                        * COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0)
                    ) AS total_cost
                FROM casting_pouring_entry_line cpel
                JOIN casting_pouring_entry cpe ON cpel.pouring_id = cpe.id
                JOIN casting_melting_consumption_line cmcl ON cmcl.melting_id = cpe.heat_no_id
                JOIN heat_pour_totals hpt ON hpt.melting_id = cpe.heat_no_id
                JOIN product_template pt ON cmcl.raw_material_id = pt.id
                JOIN product_product pp ON pp.product_tmpl_id = pt.id
                WHERE cpe.state = 'registered'
                GROUP BY cpel.casting_id, cmcl.raw_material_id, pt.default_code, pp.standard_price
            );
        """)
