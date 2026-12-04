# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingProductionSummaryReport(models.Model):
    _name = 'casting.production.summary.report'
    _description = 'Production Summary Report'
    _auto = False
    _order = 'id'

    metric = fields.Char(string='Production Summary', readonly=True)
    fg_200 = fields.Float(string='FG 200', readonly=True, digits=(16, 2))
    fg_250 = fields.Float(string='FG 250', readonly=True, digits=(16, 2))
    fg_260 = fields.Float(string='FG 260', readonly=True, digits=(16, 2))
    sg_400_15 = fields.Float(string='SG 400/15', readonly=True, digits=(16, 2))
    sg_450_10 = fields.Float(string='SG 450/10', readonly=True, digits=(16, 2))
    sg_500_7 = fields.Float(string='SG 500/7', readonly=True, digits=(16, 2))
    total = fields.Float(string='Total', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_production_summary_report;
            CREATE OR REPLACE VIEW casting_production_summary_report AS (
                WITH
                melting_stats AS (
                    SELECT
                        me.metal_grade_id,
                        COUNT(DISTINCT me.id) AS heats,
                        SUM(COALESCE(me.total_charging_qty, 0.0)) AS liquid_metal,
                        SUM(COALESCE(
                            CASE WHEN me.melt_convert_to_rr THEN me.total_charging_qty ELSE pe.total_pour END,
                            0.0
                        )) AS total_pouring,
                        SUM(COALESCE(
                            CASE WHEN me.melt_convert_to_rr THEN me.total_charging_qty ELSE pe.rr END,
                            0.0
                        )) AS returns,
                        SUM(COALESCE(
                            CASE WHEN me.melt_convert_to_rr THEN 0.0 ELSE pe.loss END,
                            0.0
                        )) AS loss
                    FROM casting_melting_entry me
                    LEFT JOIN casting_pouring_entry pe ON pe.heat_no_id = me.id
                    GROUP BY me.metal_grade_id
                ),
                prod_stats AS (
                    SELECT
                        pe.metal_grade_id,
                        SUM(COALESCE(pe.qty, 0.0)) AS total_prod,
                        SUM(GREATEST(0.0, pe.qty - COALESCE(pe.rej_qty, 0.0)) * COALESCE(pt.spec_after_fettling_weight, 0.0)) AS good_wt,
                        SUM(COALESCE(pe.rej_qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0)) AS rej_wt
                    FROM casting_production_entry pe
                    JOIN product_template pt ON pe.casting_id = pt.id
                    GROUP BY pe.metal_grade_id
                ),
                power_stats AS (
                    SELECT
                        pe.metal_grade_id,
                        SUM(COALESCE(l.diff_unit_kwh, 0.0)) AS power
                    FROM (
                        SELECT production_id, diff_unit_kwh FROM casting_power_consumption_furnace_line
                        UNION ALL
                        SELECT production_id, diff_unit_kwh FROM casting_power_consumption_auxillary_line
                        UNION ALL
                        SELECT production_id, diff_unit_kwh FROM casting_power_consumption_vf1_line
                    ) l
                    JOIN casting_production_entry pe ON l.production_id = pe.id
                    GROUP BY pe.metal_grade_id
                ),
                grades_mapped AS (
                    SELECT
                        g.id AS grade_id,
                        (CASE
                            WHEN g.name ILIKE '%FG 200%' THEN 'fg_200'
                            WHEN g.name ILIKE '%FG 250%' THEN 'fg_250'
                            WHEN g.name ILIKE '%FG 260%' THEN 'fg_260'
                            WHEN g.name ILIKE '%SG 400/15%' OR g.name ILIKE '%SG 400%' THEN 'sg_400_15'
                            WHEN g.name ILIKE '%SG 450/10%' OR g.name ILIKE '%SG 450%' THEN 'sg_450_10'
                            WHEN g.name ILIKE '%SG 500/7%' OR g.name ILIKE '%SG 500%' THEN 'sg_500_7'
                            ELSE 'other'
                        END) AS col_key
                    FROM casting_metal_grade g
                ),
                aggregated AS (
                    SELECT
                        m.col_key,
                        SUM(COALESCE(ms.heats, 0)) AS heats,
                        SUM(COALESCE(ms.liquid_metal, 0.0)) AS liquid_metal,
                        SUM(COALESCE(ms.total_pouring, 0.0)) AS total_pouring,
                        SUM(COALESCE(ps.total_prod, 0.0)) AS total_prod,
                        SUM(COALESCE(ms.returns, 0.0)) AS returns,
                        SUM(COALESCE(ms.loss, 0.0)) AS loss,
                        SUM(COALESCE(ps.good_wt, 0.0)) AS good_wt,
                        SUM(COALESCE(ps.rej_wt, 0.0)) AS rej_wt,
                        SUM(COALESCE(pws.power, 0.0)) AS power
                    FROM grades_mapped m
                    LEFT JOIN melting_stats ms ON ms.metal_grade_id = m.grade_id
                    LEFT JOIN prod_stats ps ON ps.metal_grade_id = m.grade_id
                    LEFT JOIN power_stats pws ON pws.metal_grade_id = m.grade_id
                    GROUP BY m.col_key
                ),
                pivoted AS (
                    SELECT
                        -- fg_200
                        SUM(CASE WHEN col_key = 'fg_200' THEN heats ELSE 0 END) AS fg_200_heats,
                        SUM(CASE WHEN col_key = 'fg_200' THEN liquid_metal ELSE 0.0 END) AS fg_200_liquid_metal,
                        SUM(CASE WHEN col_key = 'fg_200' THEN total_pouring ELSE 0.0 END) AS fg_200_total_pouring,
                        SUM(CASE WHEN col_key = 'fg_200' THEN total_prod ELSE 0.0 END) AS fg_200_total_prod,
                        SUM(CASE WHEN col_key = 'fg_200' THEN returns ELSE 0.0 END) AS fg_200_returns,
                        SUM(CASE WHEN col_key = 'fg_200' THEN loss ELSE 0.0 END) AS fg_200_loss,
                        SUM(CASE WHEN col_key = 'fg_200' THEN good_wt ELSE 0.0 END) AS fg_200_good_wt,
                        SUM(CASE WHEN col_key = 'fg_200' THEN rej_wt ELSE 0.0 END) AS fg_200_rej_wt,
                        SUM(CASE WHEN col_key = 'fg_200' THEN power ELSE 0.0 END) AS fg_200_power,
                        
                        -- fg_250
                        SUM(CASE WHEN col_key = 'fg_250' THEN heats ELSE 0 END) AS fg_250_heats,
                        SUM(CASE WHEN col_key = 'fg_250' THEN liquid_metal ELSE 0.0 END) AS fg_250_liquid_metal,
                        SUM(CASE WHEN col_key = 'fg_250' THEN total_pouring ELSE 0.0 END) AS fg_250_total_pouring,
                        SUM(CASE WHEN col_key = 'fg_250' THEN total_prod ELSE 0.0 END) AS fg_250_total_prod,
                        SUM(CASE WHEN col_key = 'fg_250' THEN returns ELSE 0.0 END) AS fg_250_returns,
                        SUM(CASE WHEN col_key = 'fg_250' THEN loss ELSE 0.0 END) AS fg_250_loss,
                        SUM(CASE WHEN col_key = 'fg_250' THEN good_wt ELSE 0.0 END) AS fg_250_good_wt,
                        SUM(CASE WHEN col_key = 'fg_250' THEN rej_wt ELSE 0.0 END) AS fg_250_rej_wt,
                        SUM(CASE WHEN col_key = 'fg_250' THEN power ELSE 0.0 END) AS fg_250_power,

                        -- fg_260
                        SUM(CASE WHEN col_key = 'fg_260' THEN heats ELSE 0 END) AS fg_260_heats,
                        SUM(CASE WHEN col_key = 'fg_260' THEN liquid_metal ELSE 0.0 END) AS fg_260_liquid_metal,
                        SUM(CASE WHEN col_key = 'fg_260' THEN total_pouring ELSE 0.0 END) AS fg_260_total_pouring,
                        SUM(CASE WHEN col_key = 'fg_260' THEN total_prod ELSE 0.0 END) AS fg_260_total_prod,
                        SUM(CASE WHEN col_key = 'fg_260' THEN returns ELSE 0.0 END) AS fg_260_returns,
                        SUM(CASE WHEN col_key = 'fg_260' THEN loss ELSE 0.0 END) AS fg_260_loss,
                        SUM(CASE WHEN col_key = 'fg_260' THEN good_wt ELSE 0.0 END) AS fg_260_good_wt,
                        SUM(CASE WHEN col_key = 'fg_260' THEN rej_wt ELSE 0.0 END) AS fg_260_rej_wt,
                        SUM(CASE WHEN col_key = 'fg_260' THEN power ELSE 0.0 END) AS fg_260_power,

                        -- sg_400_15
                        SUM(CASE WHEN col_key = 'sg_400_15' THEN heats ELSE 0 END) AS sg_400_15_heats,
                        SUM(CASE WHEN col_key = 'sg_400_15' THEN liquid_metal ELSE 0.0 END) AS sg_400_15_liquid_metal,
                        SUM(CASE WHEN col_key = 'sg_400_15' THEN total_pouring ELSE 0.0 END) AS sg_400_15_total_pouring,
                        SUM(CASE WHEN col_key = 'sg_400_15' THEN total_prod ELSE 0.0 END) AS sg_400_15_total_prod,
                        SUM(CASE WHEN col_key = 'sg_400_15' THEN returns ELSE 0.0 END) AS sg_400_15_returns,
                        SUM(CASE WHEN col_key = 'sg_400_15' THEN loss ELSE 0.0 END) AS sg_400_15_loss,
                        SUM(CASE WHEN col_key = 'sg_400_15' THEN good_wt ELSE 0.0 END) AS sg_400_15_good_wt,
                        SUM(CASE WHEN col_key = 'sg_400_15' THEN rej_wt ELSE 0.0 END) AS sg_400_15_rej_wt,
                        SUM(CASE WHEN col_key = 'sg_400_15' THEN power ELSE 0.0 END) AS sg_400_15_power,

                        -- sg_450_10
                        SUM(CASE WHEN col_key = 'sg_450_10' THEN heats ELSE 0 END) AS sg_450_10_heats,
                        SUM(CASE WHEN col_key = 'sg_450_10' THEN liquid_metal ELSE 0.0 END) AS sg_450_10_liquid_metal,
                        SUM(CASE WHEN col_key = 'sg_450_10' THEN total_pouring ELSE 0.0 END) AS sg_450_10_total_pouring,
                        SUM(CASE WHEN col_key = 'sg_450_10' THEN total_prod ELSE 0.0 END) AS sg_450_10_total_prod,
                        SUM(CASE WHEN col_key = 'sg_450_10' THEN returns ELSE 0.0 END) AS sg_450_10_returns,
                        SUM(CASE WHEN col_key = 'sg_450_10' THEN loss ELSE 0.0 END) AS sg_450_10_loss,
                        SUM(CASE WHEN col_key = 'sg_450_10' THEN good_wt ELSE 0.0 END) AS sg_450_10_good_wt,
                        SUM(CASE WHEN col_key = 'sg_450_10' THEN rej_wt ELSE 0.0 END) AS sg_450_10_rej_wt,
                        SUM(CASE WHEN col_key = 'sg_450_10' THEN power ELSE 0.0 END) AS sg_450_10_power,

                        -- sg_500_7
                        SUM(CASE WHEN col_key = 'sg_500_7' THEN heats ELSE 0 END) AS sg_500_7_heats,
                        SUM(CASE WHEN col_key = 'sg_500_7' THEN liquid_metal ELSE 0.0 END) AS sg_500_7_liquid_metal,
                        SUM(CASE WHEN col_key = 'sg_500_7' THEN total_pouring ELSE 0.0 END) AS sg_500_7_total_pouring,
                        SUM(CASE WHEN col_key = 'sg_500_7' THEN total_prod ELSE 0.0 END) AS sg_500_7_total_prod,
                        SUM(CASE WHEN col_key = 'sg_500_7' THEN returns ELSE 0.0 END) AS sg_500_7_returns,
                        SUM(CASE WHEN col_key = 'sg_500_7' THEN loss ELSE 0.0 END) AS sg_500_7_loss,
                        SUM(CASE WHEN col_key = 'sg_500_7' THEN good_wt ELSE 0.0 END) AS sg_500_7_good_wt,
                        SUM(CASE WHEN col_key = 'sg_500_7' THEN rej_wt ELSE 0.0 END) AS sg_500_7_rej_wt,
                        SUM(CASE WHEN col_key = 'sg_500_7' THEN power ELSE 0.0 END) AS sg_500_7_power,

                        -- Total
                        SUM(heats) AS total_heats,
                        SUM(liquid_metal) AS total_liquid_metal,
                        SUM(total_pouring) AS total_total_pouring,
                        SUM(total_prod) AS total_total_prod,
                        SUM(returns) AS total_returns,
                        SUM(loss) AS total_loss,
                        SUM(good_wt) AS total_good_wt,
                        SUM(rej_wt) AS total_rej_wt,
                        SUM(power) AS total_power
                    FROM aggregated
                )
                SELECT
                    1 AS id,
                    'Nos of Heat Poured'::TEXT AS metric,
                    fg_200_heats AS fg_200, fg_250_heats AS fg_250, fg_260_heats AS fg_260,
                    sg_400_15_heats AS sg_400_15, sg_450_10_heats AS sg_450_10, sg_500_7_heats AS sg_500_7,
                    total_heats AS total
                FROM pivoted

                UNION ALL

                SELECT
                    2 AS id,
                    'Liquid Metal (Kg)'::TEXT AS metric,
                    fg_200_liquid_metal AS fg_200, fg_250_liquid_metal AS fg_250, fg_260_liquid_metal AS fg_260,
                    sg_400_15_liquid_metal AS sg_400_15, sg_450_10_liquid_metal AS sg_450_10, sg_500_7_liquid_metal AS sg_500_7,
                    total_liquid_metal AS total
                FROM pivoted

                UNION ALL

                SELECT
                    3 AS id,
                    'Total Pouring (Kg)'::TEXT AS metric,
                    fg_200_total_pouring AS fg_200, fg_250_total_pouring AS fg_250, fg_260_total_pouring AS fg_260,
                    sg_400_15_total_pouring AS sg_400_15, sg_450_10_total_pouring AS sg_450_10, sg_500_7_total_pouring AS sg_500_7,
                    total_total_pouring AS total
                FROM pivoted

                UNION ALL

                SELECT
                    4 AS id,
                    'Total Production'::TEXT AS metric,
                    fg_200_total_prod AS fg_200, fg_250_total_prod AS fg_250, fg_260_total_prod AS fg_260,
                    sg_400_15_total_prod AS sg_400_15, sg_450_10_total_prod AS sg_450_10, sg_500_7_total_prod AS sg_500_7,
                    total_total_prod AS total
                FROM pivoted

                UNION ALL

                SELECT
                    5 AS id,
                    'Foundry Returns'::TEXT AS metric,
                    fg_200_returns AS fg_200, fg_250_returns AS fg_250, fg_260_returns AS fg_260,
                    sg_400_15_returns AS sg_400_15, sg_450_10_returns AS sg_450_10, sg_500_7_returns AS sg_500_7,
                    total_returns AS total
                FROM pivoted

                UNION ALL

                SELECT
                    6 AS id,
                    'Melting Loss (Kg)'::TEXT AS metric,
                    fg_200_loss AS fg_200, fg_250_loss AS fg_250, fg_260_loss AS fg_260,
                    sg_400_15_loss AS sg_400_15, sg_450_10_loss AS sg_450_10, sg_500_7_loss AS sg_500_7,
                    total_loss AS total
                FROM pivoted

                UNION ALL

                SELECT
                    7 AS id,
                    'Melting Loss %'::TEXT AS metric,
                    (CASE WHEN fg_200_liquid_metal > 0.0 THEN (fg_200_loss / fg_200_liquid_metal) * 100.0 ELSE 0.0 END) AS fg_200,
                    (CASE WHEN fg_250_liquid_metal > 0.0 THEN (fg_250_loss / fg_250_liquid_metal) * 100.0 ELSE 0.0 END) AS fg_250,
                    (CASE WHEN fg_260_liquid_metal > 0.0 THEN (fg_260_loss / fg_260_liquid_metal) * 100.0 ELSE 0.0 END) AS fg_260,
                    (CASE WHEN sg_400_15_liquid_metal > 0.0 THEN (sg_400_15_loss / sg_400_15_liquid_metal) * 100.0 ELSE 0.0 END) AS sg_400_15,
                    (CASE WHEN sg_450_10_liquid_metal > 0.0 THEN (sg_450_10_loss / sg_450_10_liquid_metal) * 100.0 ELSE 0.0 END) AS sg_450_10,
                    (CASE WHEN sg_500_7_liquid_metal > 0.0 THEN (sg_500_7_loss / sg_500_7_liquid_metal) * 100.0 ELSE 0.0 END) AS sg_500_7,
                    (CASE WHEN total_liquid_metal > 0.0 THEN (total_loss / total_liquid_metal) * 100.0 ELSE 0.0 END) AS total
                FROM pivoted

                UNION ALL

                SELECT
                    8 AS id,
                    'Good Casting (Kg)'::TEXT AS metric,
                    fg_200_good_wt AS fg_200, fg_250_good_wt AS fg_250, fg_260_good_wt AS fg_260,
                    sg_400_15_good_wt AS sg_400_15, sg_450_10_good_wt AS sg_450_10, sg_500_7_good_wt AS sg_500_7,
                    total_good_wt AS total
                FROM pivoted

                UNION ALL

                SELECT
                    9 AS id,
                    'Rejected Casting (Kg)'::TEXT AS metric,
                    fg_200_rej_wt AS fg_200, fg_250_rej_wt AS fg_250, fg_260_rej_wt AS fg_260,
                    sg_400_15_rej_wt AS sg_400_15, sg_450_10_rej_wt AS sg_450_10, sg_500_7_rej_wt AS sg_500_7,
                    total_rej_wt AS total
                FROM pivoted

                UNION ALL

                SELECT
                    10 AS id,
                    'Yield (%)'::TEXT AS metric,
                    (CASE WHEN fg_200_liquid_metal > 0.0 THEN (fg_200_good_wt / fg_200_liquid_metal) * 100.0 ELSE 0.0 END) AS fg_200,
                    (CASE WHEN fg_250_liquid_metal > 0.0 THEN (fg_250_good_wt / fg_250_liquid_metal) * 100.0 ELSE 0.0 END) AS fg_250,
                    (CASE WHEN fg_260_liquid_metal > 0.0 THEN (fg_260_good_wt / fg_260_liquid_metal) * 100.0 ELSE 0.0 END) AS fg_260,
                    (CASE WHEN sg_400_15_liquid_metal > 0.0 THEN (sg_400_15_good_wt / sg_400_15_liquid_metal) * 100.0 ELSE 0.0 END) AS sg_400_15,
                    (CASE WHEN sg_450_10_liquid_metal > 0.0 THEN (sg_450_10_good_wt / sg_450_10_liquid_metal) * 100.0 ELSE 0.0 END) AS sg_450_10,
                    (CASE WHEN sg_500_7_liquid_metal > 0.0 THEN (sg_500_7_good_wt / sg_500_7_liquid_metal) * 100.0 ELSE 0.0 END) AS sg_500_7,
                    (CASE WHEN total_liquid_metal > 0.0 THEN (total_good_wt / total_liquid_metal) * 100.0 ELSE 0.0 END) AS total
                FROM pivoted

                UNION ALL

                SELECT
                    11 AS id,
                    'Rejected Casting %'::TEXT AS metric,
                    (CASE WHEN (fg_200_good_wt + fg_200_rej_wt) > 0.0 THEN (fg_200_rej_wt / (fg_200_good_wt + fg_200_rej_wt)) * 100.0 ELSE 0.0 END) AS fg_200,
                    (CASE WHEN (fg_250_good_wt + fg_250_rej_wt) > 0.0 THEN (fg_250_rej_wt / (fg_250_good_wt + fg_250_rej_wt)) * 100.0 ELSE 0.0 END) AS fg_250,
                    (CASE WHEN (fg_260_good_wt + fg_260_rej_wt) > 0.0 THEN (fg_260_rej_wt / (fg_260_good_wt + fg_260_rej_wt)) * 100.0 ELSE 0.0 END) AS fg_260,
                    (CASE WHEN (sg_400_15_good_wt + sg_400_15_rej_wt) > 0.0 THEN (sg_400_15_rej_wt / (sg_400_15_good_wt + sg_400_15_rej_wt)) * 100.0 ELSE 0.0 END) AS sg_400_15,
                    (CASE WHEN (sg_450_10_good_wt + sg_450_10_rej_wt) > 0.0 THEN (sg_450_10_rej_wt / (sg_450_10_good_wt + sg_450_10_rej_wt)) * 100.0 ELSE 0.0 END) AS sg_450_10,
                    (CASE WHEN (sg_500_7_good_wt + sg_500_7_rej_wt) > 0.0 THEN (sg_500_7_rej_wt / (sg_500_7_good_wt + sg_500_7_rej_wt)) * 100.0 ELSE 0.0 END) AS sg_500_7,
                    (CASE WHEN (total_good_wt + total_rej_wt) > 0.0 THEN (total_rej_wt / (total_good_wt + total_rej_wt)) * 100.0 ELSE 0.0 END) AS total
                FROM pivoted

                UNION ALL

                SELECT
                    12 AS id,
                    'Power Consumption'::TEXT AS metric,
                    fg_200_power AS fg_200, fg_250_power AS fg_250, fg_260_power AS fg_260,
                    sg_400_15_power AS sg_400_15, sg_450_10_power AS sg_450_10, sg_500_7_power AS sg_500_7,
                    total_power AS total
                FROM pivoted
            );
        """)
