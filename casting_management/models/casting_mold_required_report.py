# -*- coding: utf-8 -*-
from odoo import fields, models


class CastingMoldRequiredReport(models.Model):
    _name = 'casting.mold.required.report'
    _description = 'Mold Required For Production Report'
    _auto = False
    _order = 'pattern_code, casting_name'

    sr_no              = fields.Char(string='Sr No',                  readonly=True)
    pattern_tmpl_id    = fields.Many2one('product.template',          string='Pattern',            readonly=True)
    pattern_code       = fields.Char(string='Pattern Code',           readonly=True)
    product_tmpl_id    = fields.Many2one('product.template',          string='Casting Name',       readonly=True)
    casting_name       = fields.Char(string='Casting Name',           readonly=True)
    casting_plan_qty   = fields.Float(string='Casting Plan Qty',      readonly=True, digits=(16, 3))
    poured_qty         = fields.Float(string='Poured Qty',            readonly=True, digits=(16, 3))
    pending_plan_qty   = fields.Float(string='Pending Plan Qty',      readonly=True, digits=(16, 3))
    avail_mold         = fields.Float(string='Avail Mold',            readonly=True, digits=(16, 3))
    casting_to_be_pour = fields.Float(string='Casting To Be Pour',    readonly=True, digits=(16, 3))
    required_mold      = fields.Float(string='Required Mold',         readonly=True, digits=(16, 3))
    planned_mold_qty   = fields.Float(string='Planned Mold Qty',      readonly=True, digits=(16, 3))
    to_be_planned_mold = fields.Float(string='To Be Planned Mold',    readonly=True, digits=(16, 3))
    gross_weight       = fields.Float(string='Gross Weight',          readonly=True, digits=(16, 3))
    pending_weight     = fields.Float(string='Pending Weight',        readonly=True, digits=(16, 3))
    molded_gross_weight = fields.Float(string='Molded Gross Weight',  readonly=True, digits=(16, 3))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_mold_required_report;
            CREATE OR REPLACE VIEW casting_mold_required_report AS (
                WITH
                -- Casting plan qty from confirmed / in-progress MRP orders
                plan_stats AS (
                    SELECT
                        pp.product_tmpl_id                  AS pt_id,
                        SUM(COALESCE(mp.product_qty, 0.0))  AS plan_qty
                    FROM mrp_production mp
                    JOIN product_product pp ON mp.product_id = pp.id
                    WHERE mp.state IN ('confirmed', 'progress', 'to_close')
                    GROUP BY pp.product_tmpl_id
                ),
                -- Actual poured qty (pcs) and molds consumed per casting
                poured_stats AS (
                    SELECT
                        cpel.casting_id                         AS pt_id,
                        SUM(COALESCE(cpel.qty, 0.0))            AS poured_qty,
                        SUM(COALESCE(cpel.mold_qty, 0.0))       AS poured_mold_qty
                    FROM casting_pouring_entry_line cpel
                    JOIN casting_pouring_entry cpe ON cpel.pouring_id = cpe.id
                    WHERE cpe.state = 'registered'
                    GROUP BY cpel.casting_id
                ),
                -- Molds produced (OK) per pattern from molding production
                molded_stats AS (
                    SELECT
                        cmpl.pattern_id                         AS pat_id,
                        SUM(COALESCE(cmp.ok_qty, 0.0))          AS molded_ok_qty
                    FROM casting_molding_production_line cmpl
                    JOIN casting_molding_production cmp ON cmpl.production_id = cmp.id
                    WHERE cmp.state = 'registered'
                    GROUP BY cmpl.pattern_id
                )
                SELECT
                    pt.id                                                       AS id,
                    ROW_NUMBER() OVER (
                        ORDER BY COALESCE(pat.default_code, ''), pt.name->>'en_US'
                    )::TEXT                                                     AS sr_no,
                    pat.id                                                      AS pattern_tmpl_id,
                    pat.default_code                                            AS pattern_code,
                    pt.id                                                       AS product_tmpl_id,
                    pt.name->>'en_US'                                           AS casting_name,

                    -- Plan / Poured / Pending
                    COALESCE(pln.plan_qty, 0.0)                                 AS casting_plan_qty,
                    COALESCE(ps.poured_qty, 0.0)                               AS poured_qty,
                    GREATEST(0.0,
                        COALESCE(pln.plan_qty, 0.0) - COALESCE(ps.poured_qty, 0.0)
                    )                                                           AS pending_plan_qty,

                    -- Available mold = molded OK - already poured molds
                    GREATEST(0.0,
                        COALESCE(ms.molded_ok_qty, 0.0) - COALESCE(ps.poured_mold_qty, 0.0)
                    )                                                           AS avail_mold,

                    -- Casting pieces that can be poured with available molds
                    GREATEST(0.0,
                        COALESCE(ms.molded_ok_qty, 0.0) - COALESCE(ps.poured_mold_qty, 0.0)
                    ) * COALESCE(pat.cavity_per_mold, 1)                       AS casting_to_be_pour,

                    -- Molds required for pending plan
                    CEIL(
                        GREATEST(0.0, COALESCE(pln.plan_qty, 0.0) - COALESCE(ps.poured_qty, 0.0))
                        / GREATEST(1.0, COALESCE(pat.cavity_per_mold, 1)::FLOAT)
                    )                                                           AS required_mold,

                    -- Planned mold qty (no explicit planning table; defaulted to 0)
                    0.0                                                         AS planned_mold_qty,

                    -- Molds still to be planned = Required - Available
                    GREATEST(0.0,
                        CEIL(
                            GREATEST(0.0, COALESCE(pln.plan_qty, 0.0) - COALESCE(ps.poured_qty, 0.0))
                            / GREATEST(1.0, COALESCE(pat.cavity_per_mold, 1)::FLOAT)
                        )
                        - GREATEST(0.0,
                            COALESCE(ms.molded_ok_qty, 0.0) - COALESCE(ps.poured_mold_qty, 0.0)
                        )
                    )                                                           AS to_be_planned_mold,

                    -- Weight calculations
                    COALESCE(pln.plan_qty, 0.0)
                        * COALESCE(pt.spec_gross_weight, 0.0)                  AS gross_weight,

                    GREATEST(0.0, COALESCE(pln.plan_qty, 0.0) - COALESCE(ps.poured_qty, 0.0))
                        * COALESCE(pt.spec_gross_weight, 0.0)                  AS pending_weight,

                    GREATEST(0.0,
                        COALESCE(ms.molded_ok_qty, 0.0) - COALESCE(ps.poured_mold_qty, 0.0)
                    ) * COALESCE(pat.cavity_per_mold, 1)
                        * COALESCE(pt.spec_gross_weight, 0.0)                  AS molded_gross_weight

                FROM product_template pt
                LEFT JOIN product_template  pat ON pt.pattern_id = pat.id
                LEFT JOIN plan_stats         pln ON pln.pt_id    = pt.id
                LEFT JOIN poured_stats       ps  ON ps.pt_id     = pt.id
                LEFT JOIN molded_stats       ms  ON ms.pat_id    = pat.id
                WHERE pt.casting_ok = true
                  AND (
                        COALESCE(pln.plan_qty, 0.0) > 0
                     OR COALESCE(ms.molded_ok_qty, 0.0) > 0
                  )
            );
        """)
