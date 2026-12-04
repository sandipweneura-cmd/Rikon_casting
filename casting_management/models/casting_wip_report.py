# -*- coding: utf-8 -*-
from odoo import fields, models, api

class CastingWipReport(models.Model):
    _name = 'casting.wip.report'
    _description = 'WIP Report'
    _auto = False
    _order = 'casting_id'

    casting_id = fields.Many2one('product.template', string='Casting Name', readonly=True)
    casting_code = fields.Char(string='Casting Code', readonly=True)
    metal_grade_id = fields.Many2one('casting.metal.grade', string='Metal Name', readonly=True)
    net_weight = fields.Float(string='Casting Net Weight', readonly=True)

    # Inhouse WIP Qty
    wip_knockout = fields.Float(string='KO', readonly=True)
    wip_fettling = fields.Float(string='FET', readonly=True)
    wip_shotblast = fields.Float(string='SB', readonly=True)
    wip_grinder = fields.Float(string='GR', readonly=True)
    wip_visual_inspection = fields.Float(string='VIS. INSP.', readonly=True)
    wip_galvanize = fields.Float(string='GALV.', readonly=True)
    wip_machining = fields.Float(string='M/C', readonly=True)
    wip_ced_coating = fields.Float(string='CED', readonly=True)
    wip_painting = fields.Float(string='PAINT', readonly=True)
    wip_finish_goods = fields.Float(string='FG', readonly=True)
    
    total_inhouse = fields.Float(string='Total Inhouse', readonly=True)
    total_machine_shop = fields.Float(string='Total Machine Shop', readonly=True)
    on_hold = fields.Float(string='On Hold', readonly=True)
    total_overall = fields.Float(string='Total', readonly=True)
    standard_total_weight = fields.Float(string='Standard Total Weight', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_wip_report;
            CREATE OR REPLACE VIEW casting_wip_report AS (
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
                heat_combinations AS (
                    SELECT l.casting_id, h.metal_grade_id, e.heat_no_id
                    FROM casting_pouring_entry_line l
                    JOIN casting_pouring_entry e ON l.pouring_id = e.id
                    JOIN casting_melting_entry h ON e.heat_no_id = h.id
                    WHERE e.state = 'registered' AND h.metal_grade_id IS NOT NULL
                    GROUP BY l.casting_id, h.metal_grade_id, e.heat_no_id
                ),
                pouring_qty AS (
                    SELECT l.casting_id, h.metal_grade_id, e.heat_no_id, SUM(l.qty) AS qty
                    FROM casting_pouring_entry_line l
                    JOIN casting_pouring_entry e ON l.pouring_id = e.id
                    JOIN casting_melting_entry h ON e.heat_no_id = h.id
                    WHERE e.state = 'registered'
                    GROUP BY l.casting_id, h.metal_grade_id, e.heat_no_id
                ),
                production_qty AS (
                    SELECT e.casting_id, e.metal_grade_id, hl.heat_no_id,
                        SUM(CASE WHEN e.stage = 'knockout' AND e.state = 'draft' THEN hl.qty ELSE 0 END) AS knockout_draft,
                        SUM(CASE WHEN e.stage = 'knockout' AND e.state = 'registered' THEN hl.qty ELSE 0 END) AS knockout_reg,
                        SUM(CASE WHEN e.stage = 'fettling' AND e.state = 'draft' THEN hl.qty ELSE 0 END) AS fettling_draft,
                        SUM(CASE WHEN e.stage = 'fettling' AND e.state = 'registered' THEN hl.qty ELSE 0 END) AS fettling_reg,
                        SUM(CASE WHEN e.stage = 'shotblast' AND e.state = 'draft' THEN hl.qty ELSE 0 END) AS shotblast_draft,
                        SUM(CASE WHEN e.stage = 'shotblast' AND e.state = 'registered' THEN hl.qty ELSE 0 END) AS shotblast_reg,
                        SUM(CASE WHEN e.stage = 'grinder' AND e.state = 'draft' THEN hl.qty ELSE 0 END) AS grinder_draft,
                        SUM(CASE WHEN e.stage = 'grinder' AND e.state = 'registered' THEN hl.qty ELSE 0 END) AS grinder_reg,
                        SUM(CASE WHEN e.stage = 'visual_inspection' AND e.state = 'draft' THEN hl.qty ELSE 0 END) AS visual_inspection_draft,
                        SUM(CASE WHEN e.stage = 'visual_inspection' AND e.state = 'registered' THEN hl.qty ELSE 0 END) AS visual_inspection_reg,
                        SUM(CASE WHEN e.stage = 'painting' AND e.state = 'draft' THEN hl.qty ELSE 0 END) AS painting_draft,
                        SUM(CASE WHEN e.stage = 'painting' AND e.state = 'registered' THEN hl.qty ELSE 0 END) AS painting_reg,
                        SUM(CASE WHEN e.stage = 'galvanize' AND e.state = 'draft' THEN hl.qty ELSE 0 END) AS galvanize_draft,
                        SUM(CASE WHEN e.stage = 'galvanize' AND e.state = 'registered' THEN hl.qty ELSE 0 END) AS galvanize_reg,
                        SUM(CASE WHEN e.stage = 'machining' AND e.state = 'draft' THEN hl.qty ELSE 0 END) AS machining_draft,
                        SUM(CASE WHEN e.stage = 'machining' AND e.state = 'registered' THEN hl.qty ELSE 0 END) AS machining_reg,
                        SUM(CASE WHEN e.stage = 'ced_coating' AND e.state = 'draft' THEN hl.qty ELSE 0 END) AS ced_coating_draft,
                        SUM(CASE WHEN e.stage = 'ced_coating' AND e.state = 'registered' THEN hl.qty ELSE 0 END) AS ced_coating_reg,
                        SUM(CASE WHEN e.stage = 'oil_deeping' AND e.state = 'draft' THEN hl.qty ELSE 0 END) AS oil_deeping_draft,
                        SUM(CASE WHEN e.stage = 'oil_deeping' AND e.state = 'registered' THEN hl.qty ELSE 0 END) AS oil_deeping_reg,
                        SUM(CASE WHEN e.stage = 'finish_goods' AND e.state = 'draft' THEN hl.qty ELSE 0 END) AS finish_goods_draft,
                        SUM(CASE WHEN e.stage = 'finish_goods' AND e.state = 'registered' THEN hl.qty ELSE 0 END) AS finish_goods_reg
                    FROM casting_production_entry e
                    JOIN casting_production_entry_heat_line hl ON hl.production_id = e.id
                    GROUP BY e.casting_id, e.metal_grade_id, hl.heat_no_id
                ),
                rejection_qty AS (
                    SELECT r.casting_id, l.metal_grade_id, l.heat_no_id,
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
                    GROUP BY r.casting_id, l.metal_grade_id, l.heat_no_id
                ),
                production_direct_rej AS (
                    SELECT e.casting_id, e.metal_grade_id, hl.heat_no_id,
                        SUM(CASE WHEN e.stage = 'knockout' THEN (e.rej_qty * (hl.qty / NULLIF((SELECT SUM(tot.qty) FROM casting_production_entry_heat_line tot WHERE tot.production_id = e.id), 0))) ELSE 0 END) AS knockout_rej,
                        SUM(CASE WHEN e.stage = 'fettling' THEN (e.rej_qty * (hl.qty / NULLIF((SELECT SUM(tot.qty) FROM casting_production_entry_heat_line tot WHERE tot.production_id = e.id), 0))) ELSE 0 END) AS fettling_rej,
                        SUM(CASE WHEN e.stage = 'shotblast' THEN (e.rej_qty * (hl.qty / NULLIF((SELECT SUM(tot.qty) FROM casting_production_entry_heat_line tot WHERE tot.production_id = e.id), 0))) ELSE 0 END) AS shotblast_rej,
                        SUM(CASE WHEN e.stage = 'grinder' THEN (e.rej_qty * (hl.qty / NULLIF((SELECT SUM(tot.qty) FROM casting_production_entry_heat_line tot WHERE tot.production_id = e.id), 0))) ELSE 0 END) AS grinder_rej,
                        SUM(CASE WHEN e.stage = 'visual_inspection' THEN (e.rej_qty * (hl.qty / NULLIF((SELECT SUM(tot.qty) FROM casting_production_entry_heat_line tot WHERE tot.production_id = e.id), 0))) ELSE 0 END) AS visual_inspection_rej,
                        SUM(CASE WHEN e.stage = 'painting' THEN (e.rej_qty * (hl.qty / NULLIF((SELECT SUM(tot.qty) FROM casting_production_entry_heat_line tot WHERE tot.production_id = e.id), 0))) ELSE 0 END) AS painting_rej,
                        SUM(CASE WHEN e.stage = 'galvanize' THEN (e.rej_qty * (hl.qty / NULLIF((SELECT SUM(tot.qty) FROM casting_production_entry_heat_line tot WHERE tot.production_id = e.id), 0))) ELSE 0 END) AS galvanize_rej,
                        SUM(CASE WHEN e.stage = 'machining' THEN (e.rej_qty * (hl.qty / NULLIF((SELECT SUM(tot.qty) FROM casting_production_entry_heat_line tot WHERE tot.production_id = e.id), 0))) ELSE 0 END) AS machining_rej,
                        SUM(CASE WHEN e.stage = 'ced_coating' THEN (e.rej_qty * (hl.qty / NULLIF((SELECT SUM(tot.qty) FROM casting_production_entry_heat_line tot WHERE tot.production_id = e.id), 0))) ELSE 0 END) AS ced_coating_rej,
                        SUM(CASE WHEN e.stage = 'oil_deeping' THEN (e.rej_qty * (hl.qty / NULLIF((SELECT SUM(tot.qty) FROM casting_production_entry_heat_line tot WHERE tot.production_id = e.id), 0))) ELSE 0 END) AS oil_deeping_rej
                    FROM casting_production_entry e
                    JOIN casting_production_entry_heat_line hl ON hl.production_id = e.id
                    WHERE e.state = 'registered'
                    GROUP BY e.casting_id, e.metal_grade_id, hl.heat_no_id
                ),
                total_rejection_qty AS (
                    SELECT
                        COALESCE(r.casting_id, d.casting_id) AS casting_id,
                        COALESCE(r.metal_grade_id, d.metal_grade_id) AS metal_grade_id,
                        COALESCE(r.heat_no_id, d.heat_no_id) AS heat_no_id,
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
                    FULL OUTER JOIN production_direct_rej d ON r.casting_id = d.casting_id AND r.metal_grade_id = d.metal_grade_id AND r.heat_no_id = d.heat_no_id
                ),
                stage_quantities AS (
                    SELECT
                        hc.casting_id,
                        hc.metal_grade_id,
                        hc.heat_no_id,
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
                    FROM heat_combinations hc
                    CROSS JOIN (
                        VALUES 
                        ('knockout'), ('fettling'), ('shotblast'), ('grinder'), 
                        ('visual_inspection'), ('painting'), ('galvanize'), 
                        ('machining'), ('ced_coating'), ('oil_deeping'), ('finish_goods')
                    ) s(stage_mapped)
                    LEFT JOIN production_qty pr ON pr.casting_id = hc.casting_id AND pr.metal_grade_id = hc.metal_grade_id AND pr.heat_no_id = hc.heat_no_id
                    LEFT JOIN total_rejection_qty rj ON rj.casting_id = hc.casting_id AND rj.metal_grade_id = hc.metal_grade_id AND rj.heat_no_id = hc.heat_no_id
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
                    ('shotblast', 'visual_inspection'),
                    ('visual_inspection', 'finish_goods'),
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
                        hc.casting_id,
                        hc.metal_grade_id,
                        hc.heat_no_id,
                        s.stage_mapped,
                        COALESCE(r.next_stage_mapped, d.default_next_stage) AS next_stage
                    FROM heat_combinations hc
                    CROSS JOIN (
                        VALUES 
                        ('knockout'), ('fettling'), ('shotblast'), ('grinder'), 
                        ('visual_inspection'), ('painting'), ('galvanize'), 
                        ('machining'), ('ced_coating'), ('oil_deeping'), ('finish_goods')
                    ) s(stage_mapped)
                    LEFT JOIN route_details r ON r.casting_id = hc.casting_id 
                        AND r.stage_mapped = s.stage_mapped
                    LEFT JOIN default_next_stages d ON d.stage_mapped = s.stage_mapped
                ),
                stage_wip AS (
                    SELECT
                        q.casting_id,
                        q.metal_grade_id,
                        q.heat_no_id,
                        q.stage_mapped,
                        CASE 
                            WHEN q.stage_mapped = 'finish_goods' THEN q.qty_draft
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
                        AND ans.heat_no_id = q.heat_no_id
                        AND ans.next_stage = q.stage_mapped
                    LEFT JOIN stage_quantities pq ON pq.casting_id = q.casting_id 
                        AND pq.metal_grade_id = q.metal_grade_id 
                        AND pq.heat_no_id = q.heat_no_id
                        AND pq.stage_mapped = ans.stage_mapped
                    LEFT JOIN pouring_qty pouring ON pouring.casting_id = q.casting_id 
                        AND pouring.metal_grade_id = q.metal_grade_id
                        AND pouring.heat_no_id = q.heat_no_id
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
                    ac.casting_id,
                    pt.default_code AS casting_code,
                    ac.metal_grade_id,
                    COALESCE(pt.spec_after_fettling_weight, 0.0) AS net_weight,
                    
                    pw.wip_knockout,
                    pw.wip_fettling,
                    pw.wip_shotblast,
                    pw.wip_grinder,
                    pw.wip_visual_inspection,
                    pw.wip_galvanize,
                    pw.wip_machining,
                    pw.wip_ced_coating,
                    pw.wip_painting,
                    pw.wip_finish_goods,
                    
                    (pw.wip_knockout + pw.wip_fettling + pw.wip_shotblast + pw.wip_grinder + pw.wip_visual_inspection + pw.wip_galvanize + pw.wip_machining + pw.wip_ced_coating + pw.wip_painting + pw.wip_finish_goods) AS total_inhouse,
                    0.0 AS total_machine_shop,
                    0.0 AS on_hold,
                    
                    (pw.wip_knockout + pw.wip_fettling + pw.wip_shotblast + pw.wip_grinder + pw.wip_visual_inspection + pw.wip_galvanize + pw.wip_machining + pw.wip_ced_coating + pw.wip_painting + pw.wip_finish_goods) AS total_overall,
                    
                    ((pw.wip_knockout + pw.wip_fettling + pw.wip_shotblast + pw.wip_grinder + pw.wip_visual_inspection + pw.wip_galvanize + pw.wip_machining + pw.wip_ced_coating + pw.wip_painting + pw.wip_finish_goods) * COALESCE(pt.spec_after_fettling_weight, 0.0)) AS standard_total_weight
                FROM active_combinations ac
                JOIN product_template pt ON ac.casting_id = pt.id
                JOIN pivoted_wip pw ON pw.casting_id = ac.casting_id AND pw.metal_grade_id = ac.metal_grade_id
            );
        """)

