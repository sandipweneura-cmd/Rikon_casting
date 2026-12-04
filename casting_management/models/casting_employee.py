# -*- coding: utf-8 -*-
from odoo import api, fields, models

class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    employee_code = fields.Char(string='Employee Code')
    card_code = fields.Char(string='Card Code')
    pan_number = fields.Char(string='PAN Number')
    license_no = fields.Char(string='Licensee No')
    shift_id = fields.Many2one('casting.shift', string='Shift')
    payrun_department_id = fields.Many2one('hr.department', string='Payrun Dpt.')

    # Override employee_type: rename to Employee Group with custom values
    employee_type = fields.Selection(
        selection=[
            ('top_management', 'TOP MANAGEMENT'),
            ('contractor', 'CONTRACTOR'),
            ('worker', 'WORKER'),
            ('helper', 'HELPER'),
            ('supervisor', 'SUPERVISOR'),
        ],
        string='Employee Group',
        default='worker',
        required=True,
        groups='hr.group_hr_user',
        tracking=True,
    )

    type_of_employee = fields.Selection(
        selection=[
            ('skilled', 'SKILLED'),
            ('unskilled', 'UNSKILLED'),
            ('semi_skilled', 'SEMI-SKILLED'),
            ('professional', 'PROFESSIONAL'),
        ],
        string='Type of Employee',
        groups='hr.group_hr_user',
        tracking=True,
    )

    first_name = fields.Char(string='First Name')
    middle_name = fields.Char(string='Middle Name')
    last_name = fields.Char(string='Last Name')

    name = fields.Char(compute='_compute_name_custom', store=True, readonly=False)
    legal_name = fields.Char(compute='_compute_name_custom', store=True, readonly=False)

    @api.depends('first_name', 'middle_name', 'last_name')
    def _compute_name_custom(self):
        for rec in self:
            names = [n for n in (rec.first_name, rec.middle_name, rec.last_name) if n]
            full_name = " ".join(names)
            if full_name:
                rec.name = full_name
                rec.legal_name = full_name
            elif not rec.name:
                rec.name = ""
            if not rec.legal_name:
                rec.legal_name = rec.name

    @api.onchange('first_name', 'middle_name', 'last_name')
    def _onchange_name_parts(self):
        names = [n for n in (self.first_name, self.middle_name, self.last_name) if n]
        full_name = " ".join(names)
        if full_name:
            self.name = full_name
            self.legal_name = full_name
