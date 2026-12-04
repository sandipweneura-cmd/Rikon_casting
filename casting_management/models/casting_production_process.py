# -*- coding: utf-8 -*-
from odoo import api, fields, models


class CastingProductionProcess(models.Model):
    _name = 'casting.production.process'
    _description = 'Production Process Master'
    _order = 'name'

    name = fields.Char(string='Process', required=True)
    short_code = fields.Char(string='Short Code', required=True)
    remarks = fields.Text(string='Remarks')
    create_separate_menu = fields.Boolean(string='Create Separate Menu', default=False)
    is_inspection_process = fields.Boolean(string='Inspection Process', default=False)

    is_machine_shop_process = fields.Boolean(string='MachineShop Process', default=False)
    machine_shop_type = fields.Selection([
        ('machining', 'Machining'),
        ('other', 'Other')
    ], string='Machine Shop Type', default='other')

    hr = fields.Integer(string='Hr', default=0)
    min = fields.Integer(string='Min', default=0)
    sec = fields.Integer(string='Sec', default=0)
    per_ton = fields.Integer(string='Per Ton', default=1)
    menu_display_name = fields.Char(string='Menu Display Name')
    insp_stage_level = fields.Integer(string='Insp Stage level', default=0)

    @api.onchange('name')
    def _onchange_name(self):
        if self.name and not self.menu_display_name:
            self.menu_display_name = self.name

