# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingCoreRequiredReport(models.Model):
    _name = 'casting.core.required.report'
    _description = 'Core Required For Production Report'
    _auto = False
    _order = 'pattern_code, corebox_name'

    sr_no = fields.Char(string='Sr No', readonly=True)
    pattern_code = fields.Char(string='Pattern Code', readonly=True)
    corebox_name = fields.Char(string='CoreBox Name', readonly=True)
    casting_code = fields.Char(string='Casting Code', readonly=True)
    casting_tmpl_id = fields.Many2one('product.template', string='Casting Name', readonly=True)
    machine_id = fields.Many2one('casting.equipment', string='Machine Name', readonly=True)
    sand_type_id = fields.Many2one('product.template', string='Core Sand', readonly=True)
    casting_plan_qty = fields.Float(string='Casting Plan Qty', readonly=True, digits=(16, 3))
    required_core = fields.Float(string='Required Core', readonly=True, digits=(16, 3))
    available_core = fields.Float(string='Available Core', readonly=True, digits=(16, 3))
    core_to_produce = fields.Float(string='Core To Produce', readonly=True, digits=(16, 3))
    required_shots = fields.Float(string='Required Shots', readonly=True, digits=(16, 1))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_core_required_report;
            CREATE OR REPLACE VIEW casting_core_required_report AS (
                WITH plan_stats AS (
                    SELECT
                        pp.product_tmpl_id AS pt_id,
                        SUM(COALESCE(mp.product_qty, 0.0)) AS plan_qty
                    FROM mrp_production mp
                    JOIN product_product pp ON mp.product_id = pp.id
                    WHERE mp.state IN ('confirmed', 'progress', 'to_close')
                    GROUP BY pp.product_tmpl_id
                ),
                core_lines_sum AS (
                    SELECT
                        core_id,
                        SUM(COALESCE(per_casting, 1.0)) AS per_casting_total
                    FROM casting_core_line
                    WHERE used_for_production = true
                    GROUP BY core_id
                ),
                balance_stats AS (
                    SELECT 
                        pp.product_tmpl_id AS corebox_id,
                        SUM(COALESCE(sq.quantity, 0.0)) AS qty
                    FROM stock_quant sq
                    JOIN product_product pp ON sq.product_id = pp.id
                    JOIN stock_location sl ON sq.location_id = sl.id
                    WHERE sl.usage = 'internal'
                    GROUP BY pp.product_tmpl_id
                )
                SELECT
                    pt.id AS id,
                    row_number() OVER (ORDER BY COALESCE(pat.default_code, ''), pt.name->>'en_US')::TEXT AS sr_no,
                    pat.default_code AS pattern_code,
                    pt.name->>'en_US' AS corebox_name,
                    cast_pt.default_code AS casting_code,
                    cast_pt.id AS casting_tmpl_id,
                    pt.machine_name AS machine_id,
                    pt.sand_type_id AS sand_type_id,
                    
                    COALESCE(pln.plan_qty, 0.0) AS casting_plan_qty,
                    COALESCE(pln.plan_qty, 0.0) * COALESCE(cls.per_casting_total, 1.0) AS required_core,
                    COALESCE(bal.qty, 0.0) AS available_core,
                    
                    GREATEST(0.0,
                        (COALESCE(pln.plan_qty, 0.0) * COALESCE(cls.per_casting_total, 1.0)) - COALESCE(bal.qty, 0.0)
                    ) AS core_to_produce,
                    
                    CEIL(
                        GREATEST(0.0,
                            (COALESCE(pln.plan_qty, 0.0) * COALESCE(cls.per_casting_total, 1.0)) - COALESCE(bal.qty, 0.0)
                        ) / GREATEST(1.0, pt.no_of_cavity_per_box)
                    ) AS required_shots
                    
                FROM product_template pt
                LEFT JOIN product_template cast_pt ON pt.casting_id = cast_pt.id
                LEFT JOIN product_template pat ON cast_pt.pattern_id = pat.id
                LEFT JOIN plan_stats pln ON pln.pt_id = cast_pt.id
                LEFT JOIN core_lines_sum cls ON cls.core_id = pt.id
                LEFT JOIN balance_stats bal ON bal.corebox_id = pt.id
                WHERE pt.core_ok = true
                  AND (
                     COALESCE(pln.plan_qty, 0.0) > 0.0
                     OR COALESCE(bal.qty, 0.0) > 0.0
                  )
            );
        """)
