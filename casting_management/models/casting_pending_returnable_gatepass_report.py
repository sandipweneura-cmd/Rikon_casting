# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingPendingReturnableGatepassReport(models.Model):
    _name = 'casting.pending.returnable.gatepass.report'
    _description = 'Pending Returnable Gatepass Report'
    _auto = False
    _order = 'challan_date desc, challan_no'

    sr_no = fields.Char(string='Sr No', readonly=True)
    challan_no = fields.Char(string='ChallanNo', readonly=True)
    challan_date = fields.Datetime(string='Challan Date', readonly=True)
    partner_name = fields.Char(string='Supplier / Issue To', readonly=True)
    item_code = fields.Char(string='Item Code', readonly=True)
    item_name = fields.Char(string='Item Name', readonly=True)
    uom_id = fields.Many2one('uom.uom', string='UOM', readonly=True)
    qty = fields.Float(string='Qty', readonly=True, digits=(16, 3))
    inward_qty = fields.Float(string='Inward Qty', readonly=True, digits=(16, 3))
    pending_qty = fields.Float(string='Pending Qty', readonly=True, digits=(16, 3))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_pending_returnable_gatepass_report;
            CREATE OR REPLACE VIEW casting_pending_returnable_gatepass_report AS (
                SELECT
                    m_out.id AS id,
                    ROW_NUMBER() OVER (ORDER BY sp.date_done DESC, sp.name, pt.name->>'en_US')::TEXT AS sr_no,
                    sp.name AS challan_no,
                    sp.date_done AS challan_date,
                    rp.name AS partner_name,
                    pt.default_code AS item_code,
                    pt.name->>'en_US' AS item_name,
                    pt.uom_id AS uom_id,
                    m_out.quantity AS qty,
                    COALESCE(SUM(m_in.quantity), 0.0) AS inward_qty,
                    GREATEST(0.0, m_out.quantity - COALESCE(SUM(m_in.quantity), 0.0)) AS pending_qty
                FROM stock_move m_out
                JOIN stock_picking sp ON m_out.picking_id = sp.id
                JOIN stock_location src ON m_out.location_id = src.id
                JOIN stock_location dest ON m_out.location_dest_id = dest.id
                JOIN product_product pp ON m_out.product_id = pp.id
                JOIN product_template pt ON pp.product_tmpl_id = pt.id
                JOIN res_partner rp ON sp.partner_id = rp.id
                LEFT JOIN stock_move m_in ON m_in.origin_returned_move_id = m_out.id AND m_in.state = 'done'
                WHERE sp.state = 'done'
                  AND src.usage = 'internal'
                  AND (dest.usage = 'supplier' OR dest.usage = 'customer' OR dest.usage = 'internal')
                GROUP BY m_out.id, sp.name, sp.date_done, rp.name, pt.default_code, pt.name, pt.uom_id
                HAVING GREATEST(0.0, m_out.quantity - COALESCE(SUM(m_in.quantity), 0.0)) > 0
            );
        """)
