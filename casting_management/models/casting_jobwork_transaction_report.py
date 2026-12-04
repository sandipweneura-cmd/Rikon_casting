# -*- coding: utf-8 -*-
from odoo import fields, models


class CastingJobworkTransactionReport(models.Model):
    _name = 'casting.jobwork.transaction.report'
    _description = 'Casting Transaction For Jobwork Report'
    _auto = False
    _order = 'date desc, id desc'

    date = fields.Date(string='Date', readonly=True)
    issue_challan = fields.Char(string='Issue Challan', readonly=True)
    supplier_name = fields.Char(string='Supplier Name', readonly=True)
    process_name = fields.Char(string='Process Name', readonly=True)
    receive_challan_no = fields.Char(string='Receive Challan No', readonly=True)
    opening_stock = fields.Float(string='Opening Stock', readonly=True, digits=(16, 2))
    jo_qty = fields.Float(string='JO Qty', readonly=True, digits=(16, 2))
    perpc_rate = fields.Float(string='PerPc Rate', readonly=True, digits=(16, 2))
    total_value = fields.Float(string='Total Value', readonly=True, digits=(16, 2))
    cgst_amount = fields.Float(string='CGST Amount', readonly=True, digits=(16, 2))
    sgst_amount = fields.Float(string='SGST Amount', readonly=True, digits=(16, 2))
    igst_amount = fields.Float(string='IGST Amount', readonly=True, digits=(16, 2))
    total_amount = fields.Float(string='Total Amount', readonly=True, digits=(16, 2))
    total_qty = fields.Float(string='Total Qty', readonly=True, digits=(16, 2))
    inward_qty = fields.Float(string='Inward Qty', readonly=True, digits=(16, 2))
    ok_qty = fields.Float(string='OK Qty', readonly=True, digits=(16, 2))
    as_it_is_return = fields.Float(string='As It is Return', readonly=True, digits=(16, 2))
    casting_defect = fields.Float(string='Casting Defect', readonly=True, digits=(16, 2))
    classing_defect = fields.Float(string='Casting Defect', readonly=True, digits=(16, 2))  # Keep as duplicate/fallback if referenced
    machining_defect = fields.Float(string='Machining Defect', readonly=True, digits=(16, 2))
    rework_qty = fields.Float(string='ReWork Qty', readonly=True, digits=(16, 2))
    balance = fields.Float(string='Balance', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_jobwork_transaction_report;
            CREATE OR REPLACE VIEW casting_jobwork_transaction_report AS (
                SELECT
                    sm.id AS id,
                    CAST(sm.date AS DATE) AS date,
                    sp_issue.name AS issue_challan,
                    rp.name AS supplier_name,
                    pol.name AS process_name,
                    sp.name AS receive_challan_no,
                    0.0 AS opening_stock,
                    COALESCE(pol.product_qty, 0.0) AS jo_qty,
                    COALESCE(pol.price_unit, 0.0) AS perpc_rate,
                    COALESCE(pol.product_qty, 0.0) * COALESCE(pol.price_unit, 0.0) AS total_value,
                    
                    -- GST Calculations
                    ROUND(COALESCE(
                        SUM(CASE WHEN tax.name->>'en_US' ILIKE '%CGST%' THEN (pol.price_unit * pol.product_qty * tax.amount / 100.0) ELSE 0.0 END),
                        0.0
                    ), 2) AS cgst_amount,
                    ROUND(COALESCE(
                        SUM(CASE WHEN tax.name->>'en_US' ILIKE '%SGST%' THEN (pol.price_unit * pol.product_qty * tax.amount / 100.0) ELSE 0.0 END),
                        0.0
                    ), 2) AS sgst_amount,
                    ROUND(COALESCE(
                        SUM(CASE WHEN tax.name->>'en_US' ILIKE '%IGST%' THEN (pol.price_unit * pol.product_qty * tax.amount / 100.0) ELSE 0.0 END),
                        0.0
                    ), 2) AS igst_amount,
                    
                    -- Total Amount
                    (COALESCE(pol.product_qty, 0.0) * COALESCE(pol.price_unit, 0.0)) +
                    ROUND(COALESCE(
                        SUM(CASE WHEN tax.name->>'en_US' ILIKE '%CGST%' THEN (pol.price_unit * pol.product_qty * tax.amount / 100.0) ELSE 0.0 END),
                        0.0
                    ), 2) +
                    ROUND(COALESCE(
                        SUM(CASE WHEN tax.name->>'en_US' ILIKE '%SGST%' THEN (pol.price_unit * pol.product_qty * tax.amount / 100.0) ELSE 0.0 END),
                        0.0
                    ), 2) +
                    ROUND(COALESCE(
                        SUM(CASE WHEN tax.name->>'en_US' ILIKE '%IGST%' THEN (pol.price_unit * pol.product_qty * tax.amount / 100.0) ELSE 0.0 END),
                        0.0
                    ), 2) AS total_amount,

                    COALESCE(pol.product_qty, 0.0) AS total_qty,
                    COALESCE(sm.quantity, 0.0) AS inward_qty,
                    
                    -- OK Qty = Inward Qty - Returned Qty
                    COALESCE(sm.quantity, 0.0) - COALESCE(returns.qty, 0.0) AS ok_qty,
                    
                    -- As It Is Return
                    COALESCE(returns.qty, 0.0) AS as_it_is_return,
                    
                    0.0 AS casting_defect,
                    0.0 AS classing_defect,
                    0.0 AS machining_defect,
                    0.0 AS rework_qty,
                    
                    -- Balance Qty
                    COALESCE(pol.product_qty, 0.0) - COALESCE(pol.qty_received, 0.0) AS balance
                    
                FROM stock_move sm
                JOIN purchase_order_line pol ON sm.purchase_line_id = pol.id
                JOIN purchase_order po ON pol.order_id = po.id
                JOIN res_partner rp ON po.partner_id = rp.id
                LEFT JOIN stock_picking sp ON sm.picking_id = sp.id
                LEFT JOIN stock_picking sp_issue ON sp_issue.origin = po.name 
                                                AND sp_issue.picking_type_id IN (
                                                    SELECT id FROM stock_picking_type WHERE code = 'outgoing' OR code = 'internal'
                                                )
                LEFT JOIN account_tax_purchase_order_line_rel pol_tax ON pol_tax.purchase_order_line_id = pol.id
                LEFT JOIN account_tax tax ON tax.id = pol_tax.account_tax_id
                LEFT JOIN (
                    -- Subquery to calculate returned quantities for this stock move
                    SELECT 
                        origin_returned_move_id,
                        SUM(quantity) AS qty
                    FROM stock_move
                    WHERE state = 'done' AND origin_returned_move_id IS NOT NULL
                    GROUP BY origin_returned_move_id
                ) returns ON returns.origin_returned_move_id = sm.id
                WHERE sm.state = 'done'
                GROUP BY sm.id, sm.date, sp_issue.name, rp.name, pol.name, sp.name, pol.product_qty, pol.price_unit, sm.quantity, returns.qty, pol.qty_received
            );
        """)
