# -*- coding: utf-8 -*-
from odoo import fields, models


class CastingJobworkMaterialConsumptionReport(models.Model):
    _name = 'casting.jobwork.material.consumption.report'
    _description = 'Material Consumption At Jobwork'
    _auto = False
    _order = 'jo_no desc, supplier_name'

    supplier_name = fields.Char(string='Supplier Name', readonly=True)
    jo_no = fields.Char(string='JO NO', readonly=True)
    item_name = fields.Char(string='Item Name', readonly=True)
    transfer_qty = fields.Float(string='Transfer Qty', readonly=True, digits=(16, 2))
    required_qty = fields.Float(string='Required Qty', readonly=True, digits=(16, 2))
    return_qty = fields.Float(string='Return Qty', readonly=True, digits=(16, 2))
    used_qty = fields.Float(string='Used Qty', readonly=True, digits=(16, 2))
    pending_qty = fields.Float(string='Pending Qty', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_jobwork_material_consumption_report;
            CREATE OR REPLACE VIEW casting_jobwork_material_consumption_report AS (
                WITH trans_stats AS (
                    SELECT 
                        sp.partner_id,
                        sp.origin AS jo_no,
                        pp.product_tmpl_id AS pt_id,
                        SUM(CASE WHEN sl_src.usage = 'internal' AND sl_dest.usage = 'production' THEN sm.quantity ELSE 0.0 END) AS transfer_qty,
                        SUM(CASE WHEN sl_src.usage = 'internal' AND sl_dest.usage = 'production' THEN sm.product_uom_qty ELSE 0.0 END) AS required_qty,
                        SUM(CASE WHEN sl_src.usage = 'production' AND sl_dest.usage = 'internal' THEN sm.quantity ELSE 0.0 END) AS return_qty,
                        SUM(CASE WHEN sl_src.usage = 'production' AND sl_dest.usage = 'production' THEN sm.quantity ELSE 0.0 END) AS used_qty
                    FROM stock_move sm
                    JOIN product_product pp ON sm.product_id = pp.id
                    JOIN stock_location sl_src ON sm.location_id = sl_src.id
                    JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                    LEFT JOIN stock_picking sp ON sm.picking_id = sp.id
                    WHERE sm.state = 'done'
                      AND (
                          (sl_src.usage = 'internal' AND sl_dest.usage = 'production') OR
                          (sl_src.usage = 'production' AND sl_dest.usage = 'internal') OR
                          (sl_src.usage = 'production' AND sl_dest.usage = 'production')
                      )
                    GROUP BY sp.partner_id, sp.origin, pp.product_tmpl_id
                )
                SELECT
                    ROW_NUMBER() OVER () AS id,
                    rp.name AS supplier_name,
                    t.jo_no AS jo_no,
                    pt.name->>'en_US' AS item_name,
                    t.transfer_qty AS transfer_qty,
                    t.required_qty AS required_qty,
                    t.return_qty AS return_qty,
                    t.used_qty AS used_qty,
                    (t.transfer_qty - t.used_qty - t.return_qty) AS pending_qty
                FROM trans_stats t
                JOIN res_partner rp ON t.partner_id = rp.id
                JOIN product_template pt ON t.pt_id = pt.id
                WHERE t.jo_no IS NOT NULL AND t.jo_no != ''
            );
        """)
