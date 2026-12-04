# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingProductionReportView(models.Model):
    _name = 'casting.production.report.view'
    _description = 'Production Report View'
    _auto = False
    _order = 'date desc, id desc'

    sequence_display = fields.Char(string='SrNo', readonly=True)
    date = fields.Date(string='Date', readonly=True)
    heat_no = fields.Char(string='Heat No', readonly=True)
    pattern_code = fields.Char(string='Pattern Code', readonly=True)
    casting_code = fields.Char(string='Casting Code', readonly=True)
    product_tmpl_id = fields.Many2one('product.template', string='Casting Name', readonly=True)
    metal_grade_id = fields.Many2one('casting.metal.grade', string='Metal', readonly=True)
    metal_group_id = fields.Many2one('casting.metal.group', string='Metal Type', readonly=True)
    mold_line_id = fields.Many2one('casting.mold.line', string='Mold Line', readonly=True)
    qty = fields.Float(string='Production Qty', readonly=True, digits=(16, 2))
    ok_qty = fields.Float(string='OK Qty', readonly=True, digits=(16, 2))
    gross_weight = fields.Float(string='Gross Wt (KG)', readonly=True, digits=(16, 3))
    net_weight = fields.Float(string='Net Wt (KG)', readonly=True, digits=(16, 3))
    total_gross_weight = fields.Float(string='Total Gross Wt (KG)', readonly=True, digits=(16, 3))
    total_net_weight = fields.Float(string='Total Net Wt (KG)', readonly=True, digits=(16, 3))
    ok_gross_weight = fields.Float(string='OK Gross Wt (KG)', readonly=True, digits=(16, 3))
    ok_net_weight = fields.Float(string='OK Net Wt (KG)', readonly=True, digits=(16, 3))
    rej_qty = fields.Float(string='Rejection', readonly=True, digits=(16, 2))
    rej_weight = fields.Float(string='Rej (KG)', readonly=True, digits=(16, 3))
    rej_percent = fields.Float(string='Rej (%)', readonly=True, digits=(16, 2))
    dispatch_qty = fields.Float(string='Dispatch Qty', readonly=True, digits=(16, 2))
    pending_qty = fields.Float(string='Pending Qty', readonly=True, digits=(16, 2))
    employee_id = fields.Many2one('hr.employee', string='Operator', readonly=True)
    logsheet_no = fields.Char(string='Logsheet No', readonly=True)
    melting_temp = fields.Float(string='Melting Temp', readonly=True)
    first_box_pouring_temp = fields.Float(string='First Box Pouring Temp', readonly=True)
    last_box_pouring_temp = fields.Float(string='Last Box Pouring Temp', readonly=True)
    start_time = fields.Char(string='Start Time', readonly=True)
    end_time = fields.Char(string='End Time', readonly=True)
    time_duration = fields.Char(string='Timeduration', readonly=True)
    furnace_id = fields.Many2one('casting.furnace', string='Furnace', readonly=True)
    shift_id = fields.Many2one('casting.shift', string='Shift', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_production_report_view;
            CREATE OR REPLACE VIEW casting_production_report_view AS (
                WITH
                -- First Heat Line of each production entry
                first_heat_line AS (
                    SELECT DISTINCT ON (production_id)
                        production_id,
                        heat_no_id
                    FROM casting_production_entry_heat_line
                    ORDER BY production_id, id
                ),
                -- Sales Order Total Qty per casting
                order_stats AS (
                    SELECT
                        pp.product_tmpl_id AS pt_id,
                        SUM(COALESCE(sol.product_uom_qty, 0.0)) AS order_qty
                    FROM sale_order_line sol
                    JOIN product_product pp ON sol.product_id = pp.id
                    WHERE sol.state = 'sale'
                    GROUP BY pp.product_tmpl_id
                ),
                -- Delivered/Dispatched stats per casting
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
                )
                SELECT
                    pe.id AS id,
                    ROW_NUMBER() OVER (ORDER BY pe.date DESC, pe.id DESC)::TEXT AS sequence_display,
                    pe.date AS date,
                    hm.heat_no AS heat_no,
                    pat.default_code AS pattern_code,
                    pt.default_code AS casting_code,
                    pt.id AS product_tmpl_id,
                    pe.metal_grade_id AS metal_grade_id,
                    pt.spec_metal_group AS metal_group_id,
                    COALESCE(pt.mold_line_id, pat.mold_line_id) AS mold_line_id,
                    pe.qty AS qty,
                    GREATEST(0.0, pe.qty - COALESCE(pe.rej_qty, 0.0)) AS ok_qty,
                    COALESCE(pt.spec_gross_weight, 0.0) AS gross_weight,
                    COALESCE(pt.spec_after_fettling_weight, 0.0) AS net_weight,
                    pe.qty * COALESCE(pt.spec_gross_weight, 0.0) AS total_gross_weight,
                    pe.qty * COALESCE(pt.spec_after_fettling_weight, 0.0) AS total_net_weight,
                    GREATEST(0.0, pe.qty - COALESCE(pe.rej_qty, 0.0)) * COALESCE(pt.spec_gross_weight, 0.0) AS ok_gross_weight,
                    GREATEST(0.0, pe.qty - COALESCE(pe.rej_qty, 0.0)) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS ok_net_weight,
                    COALESCE(pe.rej_qty, 0.0) AS rej_qty,
                    COALESCE(pe.rej_qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS rej_weight,
                    (CASE WHEN pe.qty > 0.0 THEN (COALESCE(pe.rej_qty, 0.0) / pe.qty) * 100.0 ELSE 0.0 END) AS rej_percent,
                    COALESCE(disp.dispatch_qty, 0.0) AS dispatch_qty,
                    GREATEST(0.0, COALESCE(ord.order_qty, 0.0) - COALESCE(disp.dispatch_qty, 0.0)) AS pending_qty,
                    pe.employee_id AS employee_id,
                    hm.logsheet_no AS logsheet_no,
                    hm.melting_temp AS melting_temp,
                    hm.first_box_pouring_temp AS first_box_pouring_temp,
                    hm.last_box_pouring_temp AS last_box_pouring_temp,
                    hm.start_time AS start_time,
                    hm.end_time AS end_time,
                    hm.time_duration AS time_duration,
                    hm.furnace_id AS furnace_id,
                    pe.shift_id AS shift_id
                FROM casting_production_entry pe
                JOIN product_template pt ON pe.casting_id = pt.id
                LEFT JOIN product_template pat ON pt.pattern_id = pat.id
                LEFT JOIN first_heat_line fhl ON fhl.production_id = pe.id
                LEFT JOIN casting_melting_entry hm ON fhl.heat_no_id = hm.id
                LEFT JOIN order_stats ord ON ord.pt_id = pt.id
                LEFT JOIN dispatch_stats disp ON disp.pt_id = pt.id
            );
        """)
