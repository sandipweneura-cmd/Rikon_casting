# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingWipValueReport(models.Model):
    _name = 'casting.wip.value.report'
    _description = 'WIP Report Value Wise'
    _auto = False
    _order = 'casting_name'

    sr_no = fields.Char(string='Sr. No.', readonly=True)
    product_tmpl_id = fields.Many2one('product.template', string='Casting Name', readonly=True)
    casting_name = fields.Char(string='Casting Name', readonly=True)
    metal_grade_id = fields.Many2one('casting.metal.grade', string='Metal Name', readonly=True)
    inhouse_total = fields.Float(string='Inhouse Total', readonly=True, digits=(16, 3))
    on_hold = fields.Float(string='On Hold', readonly=True, digits=(16, 3))
    value = fields.Float(string='Value', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_wip_value_report;
            CREATE OR REPLACE VIEW casting_wip_value_report AS (
                WITH active_combinations AS (
                    SELECT casting_id, metal_grade_id
                    FROM (
                        SELECT l.casting_id, h.metal_grade_id
                        FROM casting_pouring_entry_line l
                        JOIN casting_pouring_entry e ON l.pouring_id = e.id
                        JOIN casting_melting_entry h ON e.heat_no_id = h.id
                        WHERE e.state = 'registered' AND h.metal_grade_id IS NOT NULL
                        
                        UNION
                        
                        SELECT casting_id, metal_grade_id
                        FROM casting_production_entry
                        WHERE metal_grade_id IS NOT NULL
                    ) active
                    GROUP BY casting_id, metal_grade_id
                ),
                pouring_qty AS (
                    SELECT l.casting_id, h.metal_grade_id, SUM(l.qty) AS qty
                    FROM casting_pouring_entry_line l
                    JOIN casting_pouring_entry e ON l.pouring_id = e.id
                    JOIN casting_melting_entry h ON e.heat_no_id = h.id
                    WHERE e.state = 'registered'
                    GROUP BY l.casting_id, h.metal_grade_id
                ),
                production_qty AS (
                    SELECT casting_id, metal_grade_id,
                        SUM(CASE WHEN stage = 'knockout' AND state = 'draft' THEN qty ELSE 0 END) AS knockout_draft,
                        SUM(CASE WHEN stage = 'knockout' AND state = 'registered' THEN qty ELSE 0 END) AS knockout_reg,
                        SUM(CASE WHEN stage = 'fettling' AND state = 'draft' THEN qty ELSE 0 END) AS fettling_draft,
                        SUM(CASE WHEN stage = 'fettling' AND state = 'registered' THEN qty ELSE 0 END) AS fettling_reg,
                        SUM(CASE WHEN stage = 'shotblast' AND state = 'draft' THEN qty ELSE 0 END) AS shotblast_draft,
                        SUM(CASE WHEN stage = 'shotblast' AND state = 'registered' THEN qty ELSE 0 END) AS shotblast_reg,
                        SUM(CASE WHEN stage = 'grinder' AND state = 'draft' THEN qty ELSE 0 END) AS grinder_draft,
                        SUM(CASE WHEN stage = 'grinder' AND state = 'registered' THEN qty ELSE 0 END) AS grinder_reg,
                        SUM(CASE WHEN stage = 'visual_inspection' AND state = 'draft' THEN qty ELSE 0 END) AS visual_inspection_draft,
                        SUM(CASE WHEN stage = 'visual_inspection' AND state = 'registered' THEN qty ELSE 0 END) AS visual_inspection_reg,
                        SUM(CASE WHEN stage = 'painting' AND state = 'draft' THEN qty ELSE 0 END) AS painting_draft,
                        SUM(CASE WHEN stage = 'painting' AND state = 'registered' THEN qty ELSE 0 END) AS painting_reg,
                        SUM(CASE WHEN stage = 'galvanize' AND state = 'draft' THEN qty ELSE 0 END) AS galvanize_draft,
                        SUM(CASE WHEN stage = 'galvanize' AND state = 'registered' THEN qty ELSE 0 END) AS galvanize_reg,
                        SUM(CASE WHEN stage = 'machining' AND state = 'draft' THEN qty ELSE 0 END) AS machining_draft,
                        SUM(CASE WHEN stage = 'machining' AND state = 'registered' THEN qty ELSE 0 END) AS machining_reg,
                        SUM(CASE WHEN stage = 'ced_coating' AND state = 'draft' THEN qty ELSE 0 END) AS ced_coating_draft,
                        SUM(CASE WHEN stage = 'ced_coating' AND state = 'registered' THEN qty ELSE 0 END) AS ced_coating_reg,
                        SUM(CASE WHEN stage = 'oil_deeping' AND state = 'draft' THEN qty ELSE 0 END) AS oil_deeping_draft,
                        SUM(CASE WHEN stage = 'oil_deeping' AND state = 'registered' THEN qty ELSE 0 END) AS oil_deeping_reg,
                        SUM(CASE WHEN stage = 'finish_goods' AND state = 'draft' THEN qty ELSE 0 END) AS finish_goods_draft,
                        SUM(CASE WHEN stage = 'finish_goods' AND state = 'registered' THEN qty ELSE 0 END) AS finish_goods_reg
                    FROM casting_production_entry
                    GROUP BY casting_id, metal_grade_id
                ),
                rejection_qty AS (
                    SELECT r.casting_id, l.metal_grade_id,
                        SUM(CASE WHEN l.process = 'knockout' THEN l.rej_qty ELSE 0 END) AS knockout_rej,
                        SUM(CASE WHEN l.process = 'fettling' THEN l.rej_qty ELSE 0 END) AS fettling_rej,
                        SUM(CASE WHEN l.process = 'shotblast' THEN l.rej_qty ELSE 0 END) AS shotblast_rej,
                        SUM(CASE WHEN l.process = 'grinder' THEN l.rej_qty ELSE 0 END) AS grinder_rej,
                        SUM(CASE WHEN l.process = 'visual_inspection' THEN l.rej_qty ELSE 0 END) AS visual_inspection_rej,
                        SUM(CASE WHEN l.process = 'painting' THEN l.rej_qty ELSE 0 END) AS painting_rej,
                        SUM(CASE WHEN l.process = 'galvanize' THEN l.rej_qty ELSE 0 END) AS galvanize_rej,
                        SUM(CASE WHEN l.process = 'machining' THEN l.rej_qty ELSE 0 END) AS machining_rej,
                        SUM(CASE WHEN l.process = 'ced_coating' THEN l.rej_qty ELSE 0 END) AS ced_coating_rej,
                        SUM(CASE WHEN l.process = 'oil_deeping' THEN l.rej_qty ELSE 0 END) AS oil_deeping_rej
                    FROM casting_production_casting_rejection_line l
                    JOIN casting_production_entry r ON l.production_id = r.id
                    WHERE r.state = 'registered'
                    GROUP BY r.casting_id, l.metal_grade_id
                ),
                production_direct_rej AS (
                    SELECT casting_id, metal_grade_id,
                        SUM(CASE WHEN stage = 'knockout' THEN rej_qty ELSE 0 END) AS knockout_rej,
                        SUM(CASE WHEN stage = 'fettling' THEN rej_qty ELSE 0 END) AS fettling_rej,
                        SUM(CASE WHEN stage = 'shotblast' THEN rej_qty ELSE 0 END) AS shotblast_rej,
                        SUM(CASE WHEN stage = 'grinder' THEN rej_qty ELSE 0 END) AS grinder_rej,
                        SUM(CASE WHEN stage = 'visual_inspection' THEN rej_qty ELSE 0 END) AS visual_inspection_rej,
                        SUM(CASE WHEN stage = 'painting' THEN rej_qty ELSE 0 END) AS painting_rej,
                        SUM(CASE WHEN stage = 'galvanize' THEN rej_qty ELSE 0 END) AS galvanize_rej,
                        SUM(CASE WHEN stage = 'machining' THEN rej_qty ELSE 0 END) AS machining_rej,
                        SUM(CASE WHEN stage = 'ced_coating' THEN rej_qty ELSE 0 END) AS ced_coating_rej,
                        SUM(CASE WHEN stage = 'oil_deeping' THEN rej_qty ELSE 0 END) AS oil_deeping_rej
                    FROM casting_production_entry
                    WHERE state = 'registered'
                    GROUP BY casting_id, metal_grade_id
                ),
                total_rejection_qty AS (
                    SELECT
                        COALESCE(r.casting_id, d.casting_id) AS casting_id,
                        COALESCE(r.metal_grade_id, d.metal_grade_id) AS metal_grade_id,
                        COALESCE(r.knockout_rej, 0) + COALESCE(d.knockout_rej, 0) AS knockout_rej,
                        COALESCE(r.fettling_rej, 0) + COALESCE(d.fettling_rej, 0) AS fettling_rej,
                        COALESCE(r.shotblast_rej, 0) + COALESCE(d.shotblast_rej, 0) AS shotblast_rej,
                        COALESCE(r.grinder_rej, 0) + COALESCE(d.grinder_rej, 0) AS grinder_rej,
                        COALESCE(r.visual_inspection_rej, 0) + COALESCE(d.visual_inspection_rej, 0) AS visual_inspection_rej,
                        COALESCE(r.painting_rej, 0) + COALESCE(d.painting_rej, 0) AS painting_rej,
                        COALESCE(r.galvanize_rej, 0) + COALESCE(d.galvanize_rej, 0) AS galvanize_rej,
                        COALESCE(r.machining_rej, 0) + COALESCE(d.machining_rej, 0) AS machining_rej,
                        COALESCE(r.ced_coating_rej, 0) + COALESCE(d.ced_coating_rej, 0) AS ced_coating_rej,
                        COALESCE(r.oil_deeping_rej, 0) + COALESCE(d.oil_deeping_rej, 0) AS oil_deeping_rej
                    FROM rejection_qty r
                    FULL OUTER JOIN production_direct_rej d ON r.casting_id = d.casting_id AND r.metal_grade_id = d.metal_grade_id
                ),
                stage_quantities AS (
                    SELECT
                        ac.casting_id,
                        ac.metal_grade_id,
                        s.stage_mapped,
                        CASE s.stage_mapped
                            WHEN 'knockout' THEN COALESCE(pr.knockout_reg, 0)
                            WHEN 'fettling' THEN COALESCE(pr.fettling_reg, 0)
                            WHEN 'shotblast' THEN COALESCE(pr.shotblast_reg, 0)
                            WHEN 'grinder' THEN COALESCE(pr.grinder_reg, 0)
                            WHEN 'visual_inspection' THEN COALESCE(pr.visual_inspection_reg, 0)
                            WHEN 'painting' THEN COALESCE(pr.painting_reg, 0)
                            WHEN 'galvanize' THEN COALESCE(pr.galvanize_reg, 0)
                            WHEN 'machining' THEN COALESCE(pr.machining_reg, 0)
                            WHEN 'ced_coating' THEN COALESCE(pr.ced_coating_reg, 0)
                            WHEN 'oil_deeping' THEN COALESCE(pr.oil_deeping_reg, 0)
                            WHEN 'finish_goods' THEN COALESCE(pr.finish_goods_reg, 0)
                            ELSE 0
                        END AS qty_reg,
                        CASE s.stage_mapped
                            WHEN 'knockout' THEN COALESCE(pr.knockout_draft, 0)
                            WHEN 'fettling' THEN COALESCE(pr.fettling_draft, 0)
                            WHEN 'shotblast' THEN COALESCE(pr.shotblast_draft, 0)
                            WHEN 'grinder' THEN COALESCE(pr.grinder_draft, 0)
                            WHEN 'visual_inspection' THEN COALESCE(pr.visual_inspection_draft, 0)
                            WHEN 'painting' THEN COALESCE(pr.painting_draft, 0)
                            WHEN 'galvanize' THEN COALESCE(pr.galvanize_draft, 0)
                            WHEN 'machining' THEN COALESCE(pr.machining_draft, 0)
                            WHEN 'ced_coating' THEN COALESCE(pr.ced_coating_draft, 0)
                            WHEN 'oil_deeping' THEN COALESCE(pr.oil_deeping_draft, 0)
                            WHEN 'finish_goods' THEN COALESCE(pr.finish_goods_draft, 0)
                            ELSE 0
                        END AS qty_draft,
                        CASE s.stage_mapped
                            WHEN 'knockout' THEN COALESCE(rj.knockout_rej, 0)
                            WHEN 'fettling' THEN COALESCE(rj.fettling_rej, 0)
                            WHEN 'shotblast' THEN COALESCE(rj.shotblast_rej, 0)
                            WHEN 'grinder' THEN COALESCE(rj.grinder_rej, 0)
                            WHEN 'visual_inspection' THEN COALESCE(rj.visual_inspection_rej, 0)
                            WHEN 'painting' THEN COALESCE(rj.painting_rej, 0)
                            WHEN 'galvanize' THEN COALESCE(rj.galvanize_rej, 0)
                            WHEN 'machining' THEN COALESCE(rj.machining_rej, 0)
                            WHEN 'ced_coating' THEN COALESCE(rj.ced_coating_rej, 0)
                            WHEN 'oil_deeping' THEN COALESCE(rj.oil_deeping_rej, 0)
                            ELSE 0
                        END AS rej_qty
                    FROM active_combinations ac
                    CROSS JOIN (
                        VALUES 
                        ('knockout'), ('fettling'), ('shotblast'), ('grinder'), 
                        ('visual_inspection'), ('painting'), ('galvanize'), 
                        ('machining'), ('ced_coating'), ('oil_deeping'), ('finish_goods')
                    ) s(stage_mapped)
                    LEFT JOIN production_qty pr ON pr.casting_id = ac.casting_id AND pr.metal_grade_id = ac.metal_grade_id
                    LEFT JOIN total_rejection_qty rj ON rj.casting_id = ac.casting_id AND rj.metal_grade_id = ac.metal_grade_id
                ),
                route_details AS (
                    SELECT
                        rm.product_id AS casting_id,
                        rm.metal_grade_id AS metal_grade_id,
                        CASE LOWER(TRIM(p.name))
                            WHEN 'pouring' THEN 'pouring'
                            WHEN 'knockout' THEN 'knockout'
                            WHEN 'fettling' THEN 'fettling'
                            WHEN 'shotblast' THEN 'shotblast'
                            WHEN 'grinder' THEN 'grinder'
                            WHEN 'visual inspection' THEN 'visual_inspection'
                            WHEN 'finish goods' THEN 'finish_goods'
                            WHEN 'painting' THEN 'painting'
                            WHEN 'galvanize' THEN 'galvanize'
                            WHEN 'machining' THEN 'machining'
                            WHEN 'm/c' THEN 'machining'
                            WHEN 'ced coating' THEN 'ced_coating'
                            WHEN 'oil deeping' THEN 'oil_deeping'
                            ELSE LOWER(REPLACE(TRIM(p.name), ' ', '_'))
                        END AS stage_mapped,
                        rml.sequence AS sequence,
                        LEAD(
                            CASE LOWER(TRIM(p.name))
                                WHEN 'pouring' THEN 'pouring'
                                WHEN 'knockout' THEN 'knockout'
                                WHEN 'fettling' THEN 'fettling'
                                WHEN 'shotblast' THEN 'shotblast'
                                WHEN 'grinder' THEN 'grinder'
                                WHEN 'visual inspection' THEN 'visual_inspection'
                                WHEN 'finish goods' THEN 'finish_goods'
                                WHEN 'painting' THEN 'painting'
                                WHEN 'galvanize' THEN 'galvanize'
                                WHEN 'machining' THEN 'machining'
                                WHEN 'm/c' THEN 'machining'
                                WHEN 'ced coating' THEN 'ced_coating'
                                WHEN 'oil deeping' THEN 'oil_deeping'
                                ELSE LOWER(REPLACE(TRIM(p.name), ' ', '_'))
                            END
                        ) OVER (
                            PARTITION BY rm.product_id, rm.metal_grade_id 
                            ORDER BY rml.sequence, rml.id
                        ) AS next_stage_mapped
                    FROM casting_route_master rm
                    JOIN casting_route_master_line rml ON rml.route_master_id = rm.id
                    JOIN casting_production_process p ON rml.process_id = p.id
                ),
                default_next_stages (stage_mapped, default_next_stage) AS (
                    VALUES
                    ('knockout', 'fettling'),
                    ('fettling', 'shotblast'),
                    ('shotblast', 'grinder'),
                    ('grinder', 'visual_inspection'),
                    ('visual_inspection', 'painting'),
                    ('painting', 'galvanize'),
                    ('galvanize', 'machining'),
                    ('machining', 'ced_coating'),
                    ('ced_coating', 'oil_deeping'),
                    ('oil_deeping', 'finish_goods'),
                    ('finish_goods', NULL::text)
                ),
                first_stages AS (
                    SELECT casting_id, metal_grade_id, stage_mapped AS first_stage
                    FROM (
                        SELECT casting_id, metal_grade_id, stage_mapped,
                               ROW_NUMBER() OVER (PARTITION BY casting_id, metal_grade_id ORDER BY sequence) as rn
                        FROM route_details
                        WHERE stage_mapped IN (
                            'knockout', 'fettling', 'shotblast', 'grinder', 
                            'visual_inspection', 'painting', 'galvanize', 
                            'machining', 'ced_coating', 'oil_deeping', 'finish_goods'
                        )
                    ) t
                    WHERE rn = 1
                ),
                actual_next_stages AS (
                    SELECT
                        ac.casting_id,
                        ac.metal_grade_id,
                        s.stage_mapped,
                        COALESCE(r.next_stage_mapped, d.default_next_stage) AS next_stage
                    FROM active_combinations ac
                    CROSS JOIN (
                        VALUES 
                        ('knockout'), ('fettling'), ('shotblast'), ('grinder'), 
                        ('visual_inspection'), ('painting'), ('galvanize'), 
                        ('machining'), ('ced_coating'), ('oil_deeping'), ('finish_goods')
                    ) s(stage_mapped)
                    LEFT JOIN route_details r ON r.casting_id = ac.casting_id 
                        AND r.metal_grade_id = ac.metal_grade_id 
                        AND r.stage_mapped = s.stage_mapped
                    LEFT JOIN default_next_stages d ON d.stage_mapped = s.stage_mapped
                ),
                stage_wip AS (
                    SELECT
                        q.casting_id,
                        q.metal_grade_id,
                        q.stage_mapped,
                        CASE 
                            WHEN q.qty_draft > 0 THEN q.qty_draft
                            ELSE GREATEST(0, 
                                CASE 
                                    WHEN q.stage_mapped = COALESCE(fs.first_stage, 'knockout') THEN COALESCE(pouring.qty, 0)
                                    ELSE COALESCE(pq.qty_reg, 0) - COALESCE(pq.rej_qty, 0)
                                END 
                                - q.qty_reg - q.rej_qty
                            )
                        END AS wip_qty
                    FROM stage_quantities q
                    LEFT JOIN actual_next_stages ans ON ans.casting_id = q.casting_id 
                        AND ans.metal_grade_id = q.metal_grade_id 
                        AND ans.next_stage = q.stage_mapped
                    LEFT JOIN stage_quantities pq ON pq.casting_id = q.casting_id 
                        AND pq.metal_grade_id = q.metal_grade_id 
                        AND pq.stage_mapped = ans.stage_mapped
                    LEFT JOIN pouring_qty pouring ON pouring.casting_id = q.casting_id 
                        AND pouring.metal_grade_id = q.metal_grade_id
                    LEFT JOIN first_stages fs ON fs.casting_id = q.casting_id 
                        AND fs.metal_grade_id = q.metal_grade_id
                ),
                pivoted_wip AS (
                    SELECT
                        casting_id,
                        metal_grade_id,
                        SUM(CASE WHEN stage_mapped = 'knockout' THEN wip_qty ELSE 0 END) AS wip_knockout,
                        SUM(CASE WHEN stage_mapped = 'fettling' THEN wip_qty ELSE 0 END) AS wip_fettling,
                        SUM(CASE WHEN stage_mapped = 'shotblast' THEN wip_qty ELSE 0 END) AS wip_shotblast,
                        SUM(CASE WHEN stage_mapped = 'grinder' THEN wip_qty ELSE 0 END) AS wip_grinder,
                        SUM(CASE WHEN stage_mapped = 'visual_inspection' THEN wip_qty ELSE 0 END) AS wip_visual_inspection,
                        SUM(CASE WHEN stage_mapped = 'galvanize' THEN wip_qty ELSE 0 END) AS wip_galvanize,
                        SUM(CASE WHEN stage_mapped = 'machining' THEN wip_qty ELSE 0 END) AS wip_machining,
                        SUM(CASE WHEN stage_mapped = 'ced_coating' THEN wip_qty ELSE 0 END) AS wip_ced_coating,
                        SUM(CASE WHEN stage_mapped = 'painting' THEN wip_qty ELSE 0 END) AS wip_painting,
                        SUM(CASE WHEN stage_mapped = 'finish_goods' THEN wip_qty ELSE 0 END) AS wip_finish_goods
                    FROM stage_wip
                    GROUP BY casting_id, metal_grade_id
                )
                SELECT
                    ROW_NUMBER() OVER (ORDER BY ac.casting_id, ac.metal_grade_id) AS id,
                    ROW_NUMBER() OVER (ORDER BY ac.casting_id, ac.metal_grade_id)::TEXT AS sr_no,
                    ac.casting_id AS product_tmpl_id,
                    pt.name->>'en_US' AS casting_name,
                    ac.metal_grade_id AS metal_grade_id,
                    (pw.wip_knockout + pw.wip_fettling + pw.wip_shotblast + pw.wip_grinder + pw.wip_visual_inspection + pw.wip_galvanize + pw.wip_machining + pw.wip_ced_coating + pw.wip_painting + pw.wip_finish_goods) AS inhouse_total,
                    0.0 AS on_hold,
                    (pw.wip_knockout + pw.wip_fettling + pw.wip_shotblast + pw.wip_grinder + pw.wip_visual_inspection + pw.wip_galvanize + pw.wip_machining + pw.wip_ced_coating + pw.wip_painting + pw.wip_finish_goods)
                        * COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0) AS value
                FROM active_combinations ac
                JOIN product_template pt ON ac.casting_id = pt.id
                JOIN product_product pp ON pp.product_tmpl_id = pt.id
                JOIN pivoted_wip pw ON pw.casting_id = ac.casting_id AND pw.metal_grade_id = ac.metal_grade_id
                WHERE pt.active = true
                  AND (pw.wip_knockout + pw.wip_fettling + pw.wip_shotblast + pw.wip_grinder + pw.wip_visual_inspection + pw.wip_galvanize + pw.wip_machining + pw.wip_ced_coating + pw.wip_painting + pw.wip_finish_goods) > 0.0
            );
        """)
