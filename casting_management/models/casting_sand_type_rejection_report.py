# -*- coding: utf-8 -*-
from odoo import fields, models


class CastingSandTypeRejectionReport(models.Model):
    _name = 'casting.sand.type.rejection.report'
    _description = 'Sand Type Wise Rejection Report'
    _auto = False
    _order = 'casting_id'

    casting_id = fields.Many2one('product.template', string='Casting Name', readonly=True)
    casting_code = fields.Char(string='Casting Code', readonly=True)
    pattern_code = fields.Char(string='Pattern Code', readonly=True)
    production_qty = fields.Float(string='Production Qty', readonly=True, digits=(16, 2))
    production_weight = fields.Float(string='Production Weight', readonly=True, digits=(16, 3))
    total_weight = fields.Float(string='Total Weight', readonly=True, digits=(16, 3))

    # Pouring
    pouring_qty = fields.Float(string='Pouring Qty', readonly=True, digits=(16, 2))
    pouring_weight = fields.Float(string='Pouring Weight', readonly=True, digits=(16, 3))
    pouring_percent = fields.Float(string='Pouring (%)', readonly=True, digits=(16, 2))
    # Knockout
    knockout_qty = fields.Float(string='Knockout Qty', readonly=True, digits=(16, 2))
    knockout_weight = fields.Float(string='Knockout Weight', readonly=True, digits=(16, 3))
    knockout_percent = fields.Float(string='Knockout (%)', readonly=True, digits=(16, 2))
    # Fettling
    fettling_qty = fields.Float(string='Fettling Qty', readonly=True, digits=(16, 2))
    fettling_weight = fields.Float(string='Fettling Weight', readonly=True, digits=(16, 3))
    fettling_percent = fields.Float(string='Fettling (%)', readonly=True, digits=(16, 2))
    # Shotblast
    shotblast_qty = fields.Float(string='Shotblast Qty', readonly=True, digits=(16, 2))
    shotblast_weight = fields.Float(string='Shotblast Weight', readonly=True, digits=(16, 3))
    shotblast_percent = fields.Float(string='Shotblast (%)', readonly=True, digits=(16, 2))
    # Grinder
    grinder_qty = fields.Float(string='Grinder Qty', readonly=True, digits=(16, 2))
    grinder_weight = fields.Float(string='Grinder Weight', readonly=True, digits=(16, 3))
    grinder_percent = fields.Float(string='Grinder (%)', readonly=True, digits=(16, 2))
    # Visual Inspection
    visual_qty = fields.Float(string='Visual Insp. Qty', readonly=True, digits=(16, 2))
    visual_weight = fields.Float(string='Visual Insp. Weight', readonly=True, digits=(16, 3))
    visual_percent = fields.Float(string='Visual Insp. (%)', readonly=True, digits=(16, 2))
    # Galvanize
    galvanize_qty = fields.Float(string='Galvanize Qty', readonly=True, digits=(16, 2))
    galvanize_weight = fields.Float(string='Galvanize Weight', readonly=True, digits=(16, 3))
    galvanize_percent = fields.Float(string='Galvanize (%)', readonly=True, digits=(16, 2))
    # Machining
    machining_qty = fields.Float(string='Machining Qty', readonly=True, digits=(16, 2))
    machining_weight = fields.Float(string='Machining Weight', readonly=True, digits=(16, 3))
    machining_percent = fields.Float(string='Machining (%)', readonly=True, digits=(16, 2))
    # Painting
    painting_qty = fields.Float(string='Painting Qty', readonly=True, digits=(16, 2))
    painting_weight = fields.Float(string='Painting Weight', readonly=True, digits=(16, 3))
    painting_percent = fields.Float(string='Painting (%)', readonly=True, digits=(16, 2))
    # Finish Goods
    finish_qty = fields.Float(string='Finish Goods Qty', readonly=True, digits=(16, 2))
    finish_weight = fields.Float(string='Finish Goods Weight', readonly=True, digits=(16, 3))
    finish_percent = fields.Float(string='Finish Goods (%)', readonly=True, digits=(16, 2))

    # Totals
    total_rej_qty = fields.Float(string='Total Rejection Qty', readonly=True, digits=(16, 2))
    total_rej_weight = fields.Float(string='Total Rejection Weight', readonly=True, digits=(16, 3))
    total_rej_percent = fields.Float(string='Total Rejection Per', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_sand_type_rejection_report;
            CREATE OR REPLACE VIEW casting_sand_type_rejection_report AS (
                WITH stage_rej AS (
                    SELECT
                        pe.casting_id AS pt_id,
                        pe.stage,
                        SUM(COALESCE(pe.rej_qty, 0.0)) AS rej_qty
                    FROM casting_production_entry pe
                    WHERE pe.rej_qty > 0
                    GROUP BY pe.casting_id, pe.stage
                ),
                prod_total AS (
                    SELECT pt_id, SUM(qty) AS qty, SUM(prod_weight) AS prod_weight, SUM(tot_weight) AS tot_weight
                    FROM (
                        SELECT
                            cpel.casting_id AS pt_id,
                            SUM(COALESCE(cpel.qty, 0.0)) AS qty,
                            SUM(COALESCE(cpel.total_net_weight, 0.0)) AS prod_weight,
                            SUM(COALESCE(cpel.total_gross_weight, 0.0)) AS tot_weight
                        FROM casting_pouring_entry_line cpel
                        JOIN casting_pouring_entry cpe ON cpel.pouring_id = cpe.id
                        WHERE cpe.state = 'registered'
                        GROUP BY cpel.casting_id

                        UNION ALL

                        SELECT
                            pe.casting_id AS pt_id,
                            SUM(COALESCE(pe.qty, 0.0)) AS qty,
                            0.0 AS prod_weight,
                            0.0 AS tot_weight
                        FROM casting_production_entry pe
                        WHERE pe.stage IN ('pouring', 'pouring_entry') AND pe.state = 'registered'
                        GROUP BY pe.casting_id
                    ) sub
                    GROUP BY pt_id
                )
                SELECT
                    pt.id AS id,
                    pt.id AS casting_id,
                    COALESCE(NULLIF(pt.default_code, ''), '') AS casting_code,
                    COALESCE(NULLIF(pat.default_code, ''), COALESCE(pat.name->>'en_US', pat.name::text), '') AS pattern_code,
                    COALESCE(prod.qty, 0.0) AS production_qty,
                    CASE WHEN COALESCE(prod.prod_weight, 0.0) > 0 THEN prod.prod_weight ELSE COALESCE(prod.qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) END AS production_weight,
                    CASE WHEN COALESCE(prod.tot_weight, 0.0) > 0 THEN prod.tot_weight ELSE COALESCE(prod.qty, 0.0) * COALESCE(pt.spec_gross_weight, 0.0) END AS total_weight,

                    COALESCE(s_pour.rej_qty, 0.0) AS pouring_qty,
                    COALESCE(s_pour.rej_qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS pouring_weight,
                    CASE WHEN COALESCE(prod.qty, 0.0) > 0 THEN (COALESCE(s_pour.rej_qty, 0.0) / prod.qty) * 100.0 ELSE 0.0 END AS pouring_percent,

                    COALESCE(s_ko.rej_qty, 0.0) AS knockout_qty,
                    COALESCE(s_ko.rej_qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS knockout_weight,
                    CASE WHEN COALESCE(prod.qty, 0.0) > 0 THEN (COALESCE(s_ko.rej_qty, 0.0) / prod.qty) * 100.0 ELSE 0.0 END AS knockout_percent,

                    COALESCE(s_fet.rej_qty, 0.0) AS fettling_qty,
                    COALESCE(s_fet.rej_qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS fettling_weight,
                    CASE WHEN COALESCE(prod.qty, 0.0) > 0 THEN (COALESCE(s_fet.rej_qty, 0.0) / prod.qty) * 100.0 ELSE 0.0 END AS fettling_percent,

                    COALESCE(s_sb.rej_qty, 0.0) AS shotblast_qty,
                    COALESCE(s_sb.rej_qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS shotblast_weight,
                    CASE WHEN COALESCE(prod.qty, 0.0) > 0 THEN (COALESCE(s_sb.rej_qty, 0.0) / prod.qty) * 100.0 ELSE 0.0 END AS shotblast_percent,

                    COALESCE(s_gr.rej_qty, 0.0) AS grinder_qty,
                    COALESCE(s_gr.rej_qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS grinder_weight,
                    CASE WHEN COALESCE(prod.qty, 0.0) > 0 THEN (COALESCE(s_gr.rej_qty, 0.0) / prod.qty) * 100.0 ELSE 0.0 END AS grinder_percent,

                    COALESCE(s_vi.rej_qty, 0.0) AS visual_qty,
                    COALESCE(s_vi.rej_qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS visual_weight,
                    CASE WHEN COALESCE(prod.qty, 0.0) > 0 THEN (COALESCE(s_vi.rej_qty, 0.0) / prod.qty) * 100.0 ELSE 0.0 END AS visual_percent,

                    COALESCE(s_gal.rej_qty, 0.0) AS galvanize_qty,
                    COALESCE(s_gal.rej_qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS galvanize_weight,
                    CASE WHEN COALESCE(prod.qty, 0.0) > 0 THEN (COALESCE(s_gal.rej_qty, 0.0) / prod.qty) * 100.0 ELSE 0.0 END AS galvanize_percent,

                    COALESCE(s_mac.rej_qty, 0.0) AS machining_qty,
                    COALESCE(s_mac.rej_qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS machining_weight,
                    CASE WHEN COALESCE(prod.qty, 0.0) > 0 THEN (COALESCE(s_mac.rej_qty, 0.0) / prod.qty) * 100.0 ELSE 0.0 END AS machining_percent,

                    COALESCE(s_pnt.rej_qty, 0.0) AS painting_qty,
                    COALESCE(s_pnt.rej_qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS painting_weight,
                    CASE WHEN COALESCE(prod.qty, 0.0) > 0 THEN (COALESCE(s_pnt.rej_qty, 0.0) / prod.qty) * 100.0 ELSE 0.0 END AS painting_percent,

                    COALESCE(s_fg.rej_qty, 0.0) AS finish_qty,
                    COALESCE(s_fg.rej_qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS finish_weight,
                    CASE WHEN COALESCE(prod.qty, 0.0) > 0 THEN (COALESCE(s_fg.rej_qty, 0.0) / prod.qty) * 100.0 ELSE 0.0 END AS finish_percent,

                    (COALESCE(s_pour.rej_qty, 0.0) + COALESCE(s_ko.rej_qty, 0.0) + COALESCE(s_fet.rej_qty, 0.0) + COALESCE(s_sb.rej_qty, 0.0) + COALESCE(s_gr.rej_qty, 0.0) + COALESCE(s_vi.rej_qty, 0.0) + COALESCE(s_gal.rej_qty, 0.0) + COALESCE(s_mac.rej_qty, 0.0) + COALESCE(s_pnt.rej_qty, 0.0) + COALESCE(s_fg.rej_qty, 0.0)) AS total_rej_qty,
                    (COALESCE(s_pour.rej_qty, 0.0) + COALESCE(s_ko.rej_qty, 0.0) + COALESCE(s_fet.rej_qty, 0.0) + COALESCE(s_sb.rej_qty, 0.0) + COALESCE(s_gr.rej_qty, 0.0) + COALESCE(s_vi.rej_qty, 0.0) + COALESCE(s_gal.rej_qty, 0.0) + COALESCE(s_mac.rej_qty, 0.0) + COALESCE(s_pnt.rej_qty, 0.0) + COALESCE(s_fg.rej_qty, 0.0)) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS total_rej_weight,
                    CASE WHEN COALESCE(prod.qty, 0.0) > 0 THEN ((COALESCE(s_pour.rej_qty, 0.0) + COALESCE(s_ko.rej_qty, 0.0) + COALESCE(s_fet.rej_qty, 0.0) + COALESCE(s_sb.rej_qty, 0.0) + COALESCE(s_gr.rej_qty, 0.0) + COALESCE(s_vi.rej_qty, 0.0) + COALESCE(s_gal.rej_qty, 0.0) + COALESCE(s_mac.rej_qty, 0.0) + COALESCE(s_pnt.rej_qty, 0.0) + COALESCE(s_fg.rej_qty, 0.0)) / prod.qty) * 100.0 ELSE 0.0 END AS total_rej_percent

                FROM product_template pt
                LEFT JOIN product_template pat ON COALESCE(pt.pattern_id, (SELECT cpel.pattern_id FROM casting_pouring_entry_line cpel WHERE cpel.casting_id = pt.id AND cpel.pattern_id IS NOT NULL LIMIT 1)) = pat.id
                LEFT JOIN prod_total prod ON prod.pt_id = pt.id
                LEFT JOIN stage_rej s_pour ON s_pour.pt_id = pt.id AND s_pour.stage = 'pouring_entry'
                LEFT JOIN stage_rej s_ko ON s_ko.pt_id = pt.id AND s_ko.stage = 'knockout'
                LEFT JOIN stage_rej s_fet ON s_fet.pt_id = pt.id AND s_fet.stage = 'fettling'
                LEFT JOIN stage_rej s_sb ON s_sb.pt_id = pt.id AND s_sb.stage = 'shotblast'
                LEFT JOIN stage_rej s_gr ON s_gr.pt_id = pt.id AND s_gr.stage = 'grinder'
                LEFT JOIN stage_rej s_vi ON s_vi.pt_id = pt.id AND s_vi.stage = 'visual_inspection'
                LEFT JOIN stage_rej s_gal ON s_gal.pt_id = pt.id AND s_gal.stage = 'galvanize'
                LEFT JOIN stage_rej s_mac ON s_mac.pt_id = pt.id AND s_mac.stage = 'machining'
                LEFT JOIN stage_rej s_pnt ON s_pnt.pt_id = pt.id AND s_pnt.stage = 'painting'
                LEFT JOIN stage_rej s_fg ON s_fg.pt_id = pt.id AND s_fg.stage = 'finish_goods'
                WHERE pt.casting_ok = true
            );
        """)
