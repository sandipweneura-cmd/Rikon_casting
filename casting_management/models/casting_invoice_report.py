# -*- coding: utf-8 -*-
from odoo import fields, models, api

class CastingInvoiceReport(models.Model):
    _name = 'casting.invoice.report'
    _description = 'Invoice Report'
    _auto = False
    _order = 'dispatch_date desc, id desc'

    sr_no = fields.Integer(string='Sr. No.', readonly=True)
    invoice_no = fields.Char(string='Invoice No', readonly=True)
    dispatch_date = fields.Date(string='Dispatch Date', readonly=True)
    customer_name = fields.Char(string='Customer Name', readonly=True)
    total_quantity = fields.Float(string='Total Quantity', readonly=True, digits=(16, 2))
    total_weight = fields.Float(string='Total Weight', readonly=True, digits=(16, 3))
    total_amount_incl_tax = fields.Float(string='Total Amount Incl. Tax (INR)', readonly=True, digits=(16, 2))

    def action_open_invoice(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'current',
        }

    def action_open_audit_trail(self):
        self.ensure_one()
        return {
            'name': 'Audit Trail - %s' % self.invoice_no,
            'type': 'ir.actions.act_window',
            'res_model': 'mail.message',
            'view_mode': 'list,form',
            'domain': [('model', '=', 'account.move'), ('res_id', '=', self.id)],
            'context': {'create': False, 'edit': False, 'delete': False},
        }

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_invoice_report;
            CREATE OR REPLACE VIEW casting_invoice_report AS (
                SELECT
                    am.id AS id,
                    ROW_NUMBER() OVER (ORDER BY COALESCE(
                        (
                            SELECT CAST(sp.date_done AS DATE)
                            FROM stock_picking sp
                            JOIN stock_picking_type spt ON sp.picking_type_id = spt.id
                            WHERE sp.sale_id = so.id
                              AND sp.state = 'done'
                              AND spt.code = 'outgoing'
                            ORDER BY sp.date_done DESC
                            LIMIT 1
                        ),
                        am.invoice_date
                    ) DESC, am.id) AS sr_no,
                    am.name AS invoice_no,
                    COALESCE(
                        (
                            SELECT CAST(sp.date_done AS DATE)
                            FROM stock_picking sp
                            JOIN stock_picking_type spt ON sp.picking_type_id = spt.id
                            WHERE sp.sale_id = so.id
                              AND sp.state = 'done'
                              AND spt.code = 'outgoing'
                            ORDER BY sp.date_done DESC
                            LIMIT 1
                        ),
                        am.invoice_date
                    ) AS dispatch_date,
                    rp.name AS customer_name,
                    COALESCE(
                        (
                            SELECT SUM(aml.quantity)
                            FROM account_move_line aml
                            WHERE aml.move_id = am.id
                              AND aml.display_type = 'product'
                        ),
                        0.0
                    ) AS total_quantity,
                    COALESCE(
                        (
                            SELECT SUM(aml.quantity * COALESCE(pt.spec_invoice_weight, 0.0))
                            FROM account_move_line aml
                            JOIN product_product pp ON aml.product_id = pp.id
                            JOIN product_template pt ON pp.product_tmpl_id = pt.id
                            WHERE aml.move_id = am.id
                              AND aml.display_type = 'product'
                        ),
                        0.0
                    ) AS total_weight,
                    am.amount_total_signed AS total_amount_incl_tax
                FROM account_move am
                LEFT JOIN res_partner rp ON am.partner_id = rp.id
                LEFT JOIN (
                    SELECT DISTINCT aml.move_id, sol.order_id
                    FROM sale_order_line_invoice_rel rel
                    JOIN sale_order_line sol ON rel.order_line_id = sol.id
                    JOIN account_move_line aml ON rel.invoice_line_id = aml.id
                ) so_link ON am.id = so_link.move_id
                LEFT JOIN sale_order so ON so_link.order_id = so.id
                WHERE am.move_type = 'out_invoice'
            );
        """)
