# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingHeatWiseInventoryReport(models.Model):
    _name = 'casting.heat.wise.inventory.report'
    _description = 'Heat Wise Inventory Report'
    _auto = False
    _order = 'heat_no_id'

    sr_no = fields.Integer(string='Sr No', readonly=True)
    product_tmpl_id = fields.Many2one('product.template', string='Casting Name', readonly=True)
    item_code = fields.Char(string='Casting Code', readonly=True)
    heat_no_id = fields.Many2one('casting.melting.entry', string='Heat No', readonly=True)
    production_qty = fields.Float(string='Production Qty', readonly=True)
    rej_qty = fields.Float(string='Rej Qty', readonly=True)
    dispatch_qty = fields.Float(string='Dispatch Qty', readonly=True)
    pending_qty = fields.Float(string='Pending Qty', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_heat_wise_inventory_report;
            CREATE OR REPLACE VIEW casting_heat_wise_inventory_report AS (
                WITH prod_stats AS (
                    SELECT 
                        cpel.casting_id AS pt_id,
                        cpe.heat_no_id,
                        SUM(COALESCE(cpel.qty, 0.0)) AS qty
                    FROM casting_pouring_entry_line cpel
                    JOIN casting_pouring_entry cpe ON cpel.pouring_id = cpe.id
                    WHERE cpe.state = 'registered'
                    GROUP BY cpel.casting_id, cpe.heat_no_id
                ),
                rej_stats AS (
                    SELECT 
                        cpe.casting_id AS pt_id,
                        cpcrl.heat_no_id,
                        SUM(COALESCE(cpcrl.rej_qty, 0.0)) AS qty
                    FROM casting_production_casting_rejection_line cpcrl
                    JOIN casting_production_entry cpe ON cpcrl.production_id = cpe.id
                    GROUP BY cpe.casting_id, cpcrl.heat_no_id
                ),
                disp_stats AS (
                    SELECT 
                        pp.product_tmpl_id AS pt_id,
                        cme.id AS heat_no_id,
                        SUM(COALESCE(sml.quantity, 0.0)) AS qty
                    FROM stock_move_line sml
                    JOIN product_product pp ON sml.product_id = pp.id
                    JOIN stock_lot sl ON sml.lot_id = sl.id
                    JOIN casting_melting_entry cme ON (sl.name = cme.name OR sl.name = cme.heat_no)
                    JOIN stock_location src ON sml.location_id = src.id
                    JOIN stock_location dest ON sml.location_dest_id = dest.id
                    WHERE sml.state = 'done'
                      AND src.usage = 'internal'
                      AND dest.usage = 'customer'
                    GROUP BY pp.product_tmpl_id, cme.id
                ),
                all_keys AS (
                    SELECT pt_id, heat_no_id FROM prod_stats
                    UNION
                    SELECT pt_id, heat_no_id FROM rej_stats
                    UNION
                    SELECT pt_id, heat_no_id FROM disp_stats
                )
                SELECT
                    ROW_NUMBER() OVER (ORDER BY pt.name->>'en_US', cme.name) AS id,
                    ROW_NUMBER() OVER (ORDER BY pt.name->>'en_US', cme.name) AS sr_no,
                    all_keys.pt_id AS product_tmpl_id,
                    pt.default_code AS item_code,
                    all_keys.heat_no_id AS heat_no_id,
                    COALESCE(prod.qty, 0.0) AS production_qty,
                    COALESCE(rej.qty, 0.0) AS rej_qty,
                    COALESCE(disp.qty, 0.0) AS dispatch_qty,
                    COALESCE(prod.qty, 0.0) - COALESCE(rej.qty, 0.0) - COALESCE(disp.qty, 0.0) AS pending_qty
                FROM all_keys
                JOIN product_template pt ON all_keys.pt_id = pt.id
                JOIN casting_melting_entry cme ON all_keys.heat_no_id = cme.id
                LEFT JOIN prod_stats prod ON prod.pt_id = all_keys.pt_id AND prod.heat_no_id = all_keys.heat_no_id
                LEFT JOIN rej_stats rej ON rej.pt_id = all_keys.pt_id AND rej.heat_no_id = all_keys.heat_no_id
                LEFT JOIN disp_stats disp ON disp.pt_id = all_keys.pt_id AND disp.heat_no_id = all_keys.heat_no_id
            );
        """)
