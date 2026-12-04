# -*- coding: utf-8 -*-
from odoo import fields, models, api

class CastingComponent(models.Model):
    _name = 'casting.component'
    _description = 'Component Master'
    _order = 'code'

    code = fields.Char(string='Component Code', required=True, copy=False, default=lambda self: self._get_next_code())
    name = fields.Char(string='Component', required=True)

    all_component_ids = fields.Many2many(
        'casting.component', 
        compute='_compute_all_component_ids', 
        string='All Components'
    )

    def _compute_all_component_ids(self):
        all_comps = self.search([])
        for record in self:
            record.all_component_ids = all_comps

    @api.model
    def _get_next_code(self):
        max_code = 0
        components = self.search([])
        for comp in components:
            try:
                val = int(comp.code)
                if val > max_code:
                    max_code = val
            except (ValueError, TypeError):
                pass
        return str(max_code + 1).zfill(3)

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Component Master"

    def action_view_registers(self):
        return {
            'name': 'Component Register',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.component',
            'view_mode': 'list,form',
            'target': 'current',
        }
