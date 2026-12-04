# -*- coding: utf-8 -*-
from odoo import fields, models, api
from odoo.exceptions import UserError


class CastingFurnace(models.Model):
    _name = 'casting.furnace'
    _description = 'Furnace Master'
    _order = 'name'

    name = fields.Char(string='Furnace Name', required=True)
    short_code = fields.Char(string='Short Code', required=True)
    furnace_capacity = fields.Float(string='Furnace Capacity')
    furnace_size = fields.Char(string='Furnace Size')
    avg_heat_time_min = fields.Float(string='Avg. Heat time Min')
    avg_heat_time_max = fields.Float(string='Avg. Heat time Max')
    molten_metal_wt = fields.Float(string='Molten Metal Wt')
    life_of_lining = fields.Integer(string='Life of Lining')
    all_furnace_ids = fields.Many2many(
        'casting.furnace',
        compute='compute_all_furnace_ids',
        string='All Furnace'
    )

    def compute_all_furnace_ids(self):
        all_furnace = self.search([])
        for record in self:
            record.all_furnace_ids = all_furnace

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or 'Furnace Master'

    def action_view_registers(self):
        return {
            'name': 'Furnace Register',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.furnace',
            'view_mode': 'list,form',
            'target': 'current',
        }

    def action_select_for_edit(self):
        self.ensure_one()
        return {
            'name': 'Edit Furnace',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.furnace',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_delete_record(self):
        self.ensure_one()
        config_id = self.env.context.get('active_id')
        self.unlink()
        if config_id:
            config = self.env['casting.furnace.config'].browse(config_id)
            if config.exists():
                config.write({
                    'selected_furnace_id': False,
                    'tmp_name': False,
                    'tmp_short_code': False,
                    'tmp_furnace_capacity': 0.0,
                    'tmp_furnace_size': False,
                    'tmp_avg_heat_time_min': 0.0,
                    'tmp_avg_heat_time_max': 0.0,
                    'tmp_molten_metal_wt': 0.0,
                    'tmp_life_of_lining': 0,
                })
                return {
                    'name': 'Furnace Master',
                    'type': 'ir.actions.act_window',
                    'res_model': 'casting.furnace.config',
                    'view_mode': 'form',
                    'res_id': config.id,
                    'target': 'new',
                }


class CastingFurnaceConfig(models.TransientModel):
    _name = 'casting.furnace.config'
    _description = 'Furnace Configuration Wizard'

    # Temp input fields
    tmp_name = fields.Char(string='Furnace Name')
    tmp_short_code = fields.Char(string='Short Code')
    tmp_furnace_capacity = fields.Float(string='Furnace Capacity')
    tmp_furnace_size = fields.Char(string='Furnace Size')
    tmp_avg_heat_time_min = fields.Float(string='Avg. Heat time Min')
    tmp_avg_heat_time_max = fields.Float(string='Avg. Heat time Max')
    tmp_molten_metal_wt = fields.Float(string='Molten Metal Wt')
    tmp_life_of_lining = fields.Integer(string='Life of Lining')

    selected_furnace_id = fields.Many2one('casting.furnace', string='Selected Furnace')

    # Computed: all furnace records
    furnace_ids = fields.One2many('casting.furnace', compute='_compute_furnace_ids', string='Furnaces')

    def _compute_furnace_ids(self):
        for record in self:
            record.furnace_ids = self.env['casting.furnace'].search([], order='name')

    def _compute_display_name(self):
        for record in self:
            record.display_name = 'Furnace Master'

    def _get_return_action(self):
        return {
            'name': 'Furnace Master',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.furnace.config',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_save(self):
        self.ensure_one()
        if not self.tmp_name:
            raise UserError("Furnace Name is required.")
        if not self.tmp_short_code:
            raise UserError("Short Code is required.")
        vals = {
            'name': self.tmp_name,
            'short_code': self.tmp_short_code,
            'furnace_capacity': self.tmp_furnace_capacity,
            'furnace_size': self.tmp_furnace_size,
            'avg_heat_time_min': self.tmp_avg_heat_time_min,
            'avg_heat_time_max': self.tmp_avg_heat_time_max,
            'molten_metal_wt': self.tmp_molten_metal_wt,
            'life_of_lining': self.tmp_life_of_lining,
        }
        if self.selected_furnace_id:
            self.selected_furnace_id.write(vals)
        else:
            self.env['casting.furnace'].create(vals)
        # Clear form fields
        self.write({
            'tmp_name': False,
            'tmp_short_code': False,
            'tmp_furnace_capacity': 0.0,
            'tmp_furnace_size': False,
            'tmp_avg_heat_time_min': 0.0,
            'tmp_avg_heat_time_max': 0.0,
            'tmp_molten_metal_wt': 0.0,
            'tmp_life_of_lining': 0,
            'selected_furnace_id': False,
        })
        return self._get_return_action()

    def action_cancel(self):
        self.ensure_one()
        self.write({
            'tmp_name': False,
            'tmp_short_code': False,
            'tmp_furnace_capacity': 0.0,
            'tmp_furnace_size': False,
            'tmp_avg_heat_time_min': 0.0,
            'tmp_avg_heat_time_max': 0.0,
            'tmp_molten_metal_wt': 0.0,
            'tmp_life_of_lining': 0,
            'selected_furnace_id': False,
        })
        return self._get_return_action()
