# -*- coding: utf-8 -*-
from odoo import fields, models, api

class AccountMove(models.Model):
    _inherit = 'account.move'

    @api.model
    def _auto_init(self):
        self.env.cr.execute("ALTER TABLE account_move ADD COLUMN IF NOT EXISTS special_req_charges DOUBLE PRECISION;")
        self.env.cr.execute("ALTER TABLE account_move ADD COLUMN IF NOT EXISTS other_charges DOUBLE PRECISION;")
        self.env.cr.execute("ALTER TABLE account_move ADD COLUMN IF NOT EXISTS transporter_id_custom VARCHAR;")
        self.env.cr.execute("ALTER TABLE account_move ADD COLUMN IF NOT EXISTS transporter_name_custom VARCHAR;")
        self.env.cr.execute("ALTER TABLE account_move ADD COLUMN IF NOT EXISTS vehicle_type_custom VARCHAR;")
        self.env.cr.execute("ALTER TABLE account_move ADD COLUMN IF NOT EXISTS distance_custom DOUBLE PRECISION;")
        self.env.cr.execute("ALTER TABLE account_move ADD COLUMN IF NOT EXISTS eway_bill_no_custom VARCHAR;")
        super(AccountMove, self)._auto_init()

    ex_rate = fields.Float(string='Exchange Rate', digits=(12, 4))
    sales_against_form_export = fields.Char(string='Sales Against Form Export')
    country_of_final_destination = fields.Many2one('res.country', string='Country of Final Destination')
    container_no = fields.Char(string='Container No')
    seal_no = fields.Char(string='Seal No')
    net_weight = fields.Float(string='Net Weight (kg)')
    gross_weight = fields.Float(string='Gross Weight (kg)')
    drawback_duty_per = fields.Float(string='Drawback Duty Per (%)')
    drawback_duty_amount = fields.Float(string='Drawback Duty Amount')
    self_seal_no = fields.Char(string='Self Seal No')
    container_size = fields.Char(string='Size')
    place_of_pre_carriage = fields.Char(string='Place of Pre Carriage')
    waybill_no = fields.Char(string='Waybill No')
    bank_details_custom = fields.Text(string='Bank Details')
    bank_routing_details_custom = fields.Text(string='Bank Routing Details')
    port_of_discharge = fields.Char(string='Port of Discharge')

    special_req_charges = fields.Float(string='Special Requirement Charges')
    other_charges = fields.Float(string='Other Charges')
    transporter_id_custom = fields.Char(string='Transporter ID')
    transporter_name_custom = fields.Char(string='Transporter Name')
    vehicle_type_custom = fields.Char(string='Vehicle Type')
    distance_custom = fields.Float(string='Distance (km)')
    eway_bill_no_custom = fields.Char(string='E-Way Bill No')

    def action_open_audit_trail(self):
        self.ensure_one()
        return {
            'name': 'Audit Trail - %s' % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'mail.message',
            'view_mode': 'list,form',
            'domain': [('model', '=', 'account.move'), ('res_id', '=', self.id)],
            'context': {'create': False, 'edit': False, 'delete': False},
        }
