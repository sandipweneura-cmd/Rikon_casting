# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingPendingProductionReport(models.Model):
    _name = 'casting.pending.production.report'
    _description = 'Pending Production Report'
    _auto = False
    _order = 'short_qty desc, product_tmpl_id'

    sequence_display = fields.Char(string='Sr No', readonly=True)
    product_tmpl_id = fields.Many2one('product.template', string='Casting Name', readonly=True)
    metal_grade_id = fields.Many2one('casting.metal.grade', string='Metal Grade', readonly=True)
    short_qty = fields.Float(string='Short Qty', readonly=True, digits=(16, 2))
    order_qty = fields.Float(string='Total Order Qty', readonly=True, digits=(16, 2))
    dispatch_qty = fields.Float(string='Dispatch Qty', readonly=True, digits=(16, 2))
    plan_qty = fields.Float(string='PlanQty', readonly=True, digits=(16, 2))
    wip_qty = fields.Float(string='WIP', readonly=True, digits=(16, 2))
    net_weight = fields.Float(string='Net Weight (PC)', readonly=True, digits=(16, 3))
    gross_weight = fields.Float(string='Gross Weight (PC)', readonly=True, digits=(16, 3))
    total_net_weight = fields.Float(string='Total Net Weight', readonly=True, digits=(16, 3))
    total_pouring_weight = fields.Float(string='Total Pouring Weight', readonly=True, digits=(16, 3))
    avail_mold = fields.Float(string='Avail Mold', readonly=True, digits=(16, 2))
    priority = fields.Selection([
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
    ], string='Priority', readonly=True)
    mold_line_id = fields.Many2one('casting.mold.line', string='Mold Line', readonly=True)
    safety_stock = fields.Float(string='Safety Stock', readonly=True, digits=(16, 3))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_pending_production_report;
            CREATE OR REPLACE VIEW casting_pending_production_report AS (
                WITH
                -- Total Order Qty from confirmed sale orders
                order_stats AS (
                    SELECT
                        pp.product_tmpl_id AS pt_id,
                        SUM(COALESCE(sol.product_uom_qty, 0.0)) AS order_qty
                    FROM sale_order_line sol
                    JOIN product_product pp ON sol.product_id = pp.id
                    WHERE sol.state = 'sale'
                    GROUP BY pp.product_tmpl_id
                ),
                -- Dispatch Qty: done outgoing moves
                dispatch_stats AS (
                    SELECT
                        pp.product_tmpl_id AS pt_id,
                        SUM(COALESCE(sm.quantity, 0.0)) AS dispatch_qty
                    FROM stock_move sm
                    JOIN product_product pp ON sm.product_id = pp.id
                    JOIN stock_location sl_src  ON sm.location_id      = sl_src.id
                    JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                    WHERE sm.state = 'done'
                      AND sl_src.usage  = 'internal'
                      AND sl_dest.usage = 'customer'
                    GROUP BY pp.product_tmpl_id
                ),
                -- Plan Qty from active MRP orders
                plan_stats AS (
                    SELECT
                        pp.product_tmpl_id AS pt_id,
                        SUM(COALESCE(mp.product_qty, 0.0)) AS plan_qty
                    FROM mrp_production mp
                    JOIN product_product pp ON mp.product_id = pp.id
                    WHERE mp.state IN ('confirmed', 'progress', 'to_close')
                    GROUP BY pp.product_tmpl_id
                ),
                -- Poured stats for available mold calculation
                poured_stats AS (
                    SELECT
                        cpel.casting_id                         AS pt_id,
                        SUM(COALESCE(cpel.mold_qty, 0.0))       AS poured_mold_qty
                    FROM casting_pouring_entry_line cpel
                    JOIN casting_pouring_entry cpe ON cpel.pouring_id = cpe.id
                    WHERE cpe.state = 'registered'
                    GROUP BY cpel.casting_id
                ),
                -- Molded stats for available mold calculation
                molded_stats AS (
                    SELECT
                        cmpl.pattern_id                         AS pat_id,
                        SUM(COALESCE(cmp.ok_qty, 0.0))          AS molded_ok_qty
                    FROM casting_molding_production_line cmpl
                    JOIN casting_molding_production cmp ON cmpl.production_id = cmp.id
                    WHERE cmp.state = 'registered'
                    GROUP BY cmpl.pattern_id
                ),
                -- WIP: qty at each stage minus downstream qty and rejections
                wip_stats AS (
                    SELECT
                        pt.id AS pt_id,
                        (
                            GREATEST(0,
                                COALESCE(pr.fettling, 0) - COALESCE(pr.shotblast, 0) - COALESCE(rj.fettling_rej, 0)
                            ) +
                            GREATEST(0,
                                COALESCE(pr.shotblast, 0) - COALESCE(pr.grinder, 0) - COALESCE(rj.shotblast_rej, 0)
                            ) +
                            GREATEST(0,
                                COALESCE(pr.grinder, 0) - COALESCE(pr.visual_inspection, 0) - COALESCE(rj.grinder_rej, 0)
                            ) +
                            GREATEST(0,
                                COALESCE(pr.visual_inspection, 0) - COALESCE(pr.painting, 0) - COALESCE(rj.visual_inspection_rej, 0)
                            ) +
                            GREATEST(0,
                                COALESCE(pr.painting, 0) - COALESCE(pr.galvanize, 0) - COALESCE(rj.painting_rej, 0)
                            ) +
                            GREATEST(0,
                                COALESCE(pr.galvanize, 0) - COALESCE(pr.machining, 0) - COALESCE(rj.galvanize_rej, 0)
                            ) +
                            GREATEST(0,
                                COALESCE(pr.machining, 0) - COALESCE(pr.ced_coating, 0) - COALESCE(rj.machining_rej, 0)
                            ) +
                            GREATEST(0,
                                COALESCE(pr.ced_coating, 0) - COALESCE(pr.oil_deeping, 0) - COALESCE(rj.ced_coating_rej, 0)
                            ) +
                            GREATEST(0, COALESCE(pr.finish_goods, 0))
                        ) AS wip_qty
                    FROM product_template pt
                    LEFT JOIN (
                        SELECT casting_id,
                            SUM(CASE WHEN stage = 'fettling'           THEN qty ELSE 0 END) AS fettling,
                            SUM(CASE WHEN stage = 'shotblast'          THEN qty ELSE 0 END) AS shotblast,
                            SUM(CASE WHEN stage = 'grinder'            THEN qty ELSE 0 END) AS grinder,
                            SUM(CASE WHEN stage = 'visual_inspection'  THEN qty ELSE 0 END) AS visual_inspection,
                            SUM(CASE WHEN stage = 'painting'           THEN qty ELSE 0 END) AS painting,
                            SUM(CASE WHEN stage = 'galvanize'          THEN qty ELSE 0 END) AS galvanize,
                            SUM(CASE WHEN stage = 'machining'          THEN qty ELSE 0 END) AS machining,
                            SUM(CASE WHEN stage = 'ced_coating'        THEN qty ELSE 0 END) AS ced_coating,
                            SUM(CASE WHEN stage = 'oil_deeping'        THEN qty ELSE 0 END) AS oil_deeping,
                            SUM(CASE WHEN stage = 'finish_goods'       THEN qty ELSE 0 END) AS finish_goods
                        FROM casting_production_entry
                        GROUP BY casting_id
                    ) pr ON pr.casting_id = pt.id
                    LEFT JOIN (
                        SELECT r.casting_id,
                            SUM(CASE WHEN l.process = 'fettling'          THEN l.rej_qty ELSE 0 END) AS fettling_rej,
                            SUM(CASE WHEN l.process = 'shotblast'         THEN l.rej_qty ELSE 0 END) AS shotblast_rej,
                            SUM(CASE WHEN l.process = 'grinder'           THEN l.rej_qty ELSE 0 END) AS grinder_rej,
                            SUM(CASE WHEN l.process = 'visual_inspection' THEN l.rej_qty ELSE 0 END) AS visual_inspection_rej,
                            SUM(CASE WHEN l.process = 'painting'          THEN l.rej_qty ELSE 0 END) AS painting_rej,
                            SUM(CASE WHEN l.process = 'galvanize'         THEN l.rej_qty ELSE 0 END) AS galvanize_rej,
                            SUM(CASE WHEN l.process = 'machining'         THEN l.rej_qty ELSE 0 END) AS machining_rej,
                            SUM(CASE WHEN l.process = 'ced_coating'       THEN l.rej_qty ELSE 0 END) AS ced_coating_rej,
                            SUM(CASE WHEN l.process = 'oil_deeping'       THEN l.rej_qty ELSE 0 END) AS oil_deeping_rej
                        FROM casting_production_casting_rejection_line l
                        JOIN casting_production_entry r ON l.production_id = r.id
                        GROUP BY r.casting_id
                    ) rj ON rj.casting_id = pt.id
                    WHERE pt.casting_ok = true
                )
                SELECT
                    pt.id                                                                           AS id,
                    ROW_NUMBER() OVER (ORDER BY
                        GREATEST(0.0,
                            COALESCE(ord.order_qty, 0.0) - COALESCE(disp.dispatch_qty, 0.0)
                        ) DESC,
                        pt.name->>'en_US'
                    )::TEXT                                                                         AS sequence_display,
                    pt.id                                                                           AS product_tmpl_id,
                    pt.spec_metal_name_id                                                           AS metal_grade_id,
                    COALESCE(ord.order_qty, 0.0)                                                    AS order_qty,
                    COALESCE(disp.dispatch_qty, 0.0)                                                AS dispatch_qty,
                    GREATEST(0.0,
                        COALESCE(ord.order_qty, 0.0) - COALESCE(disp.dispatch_qty, 0.0)
                    )                                                                               AS short_qty,
                    COALESCE(pln.plan_qty, 0.0)                                                     AS plan_qty,
                    COALESCE(wip.wip_qty, 0.0)                                                      AS wip_qty,
                    COALESCE(pt.spec_after_fettling_weight, 0.0)                                    AS net_weight,
                    COALESCE(pt.spec_gross_weight, 0.0)                                             AS gross_weight,
                    GREATEST(0.0,
                        COALESCE(ord.order_qty, 0.0) - COALESCE(disp.dispatch_qty, 0.0)
                    ) * COALESCE(pt.spec_after_fettling_weight, 0.0)                               AS total_net_weight,
                    GREATEST(0.0,
                        COALESCE(ord.order_qty, 0.0) - COALESCE(disp.dispatch_qty, 0.0)
                    ) * COALESCE(pt.spec_gross_weight, 0.0)                                        AS total_pouring_weight,
                    GREATEST(0.0,
                        COALESCE(ms.molded_ok_qty, 0.0) - COALESCE(ps.poured_mold_qty, 0.0)
                    )                                                                               AS avail_mold,
                    pt.priority                                                                     AS priority,
                    COALESCE(pt.mold_line_id, pat.mold_line_id)                                     AS mold_line_id,
                    COALESCE(pt.spec_safety_stock, 0.0)                                             AS safety_stock
                FROM product_template pt
                LEFT JOIN product_template pat   ON pt.pattern_id    = pat.id
                LEFT JOIN order_stats ord        ON ord.pt_id        = pt.id
                LEFT JOIN dispatch_stats disp    ON disp.pt_id       = pt.id
                LEFT JOIN plan_stats pln         ON pln.pt_id        = pt.id
                LEFT JOIN poured_stats ps        ON ps.pt_id         = pt.id
                LEFT JOIN molded_stats ms        ON ms.pat_id        = pat.id
                LEFT JOIN wip_stats wip          ON wip.pt_id        = pt.id
                WHERE pt.casting_ok = true
            );
        """)
