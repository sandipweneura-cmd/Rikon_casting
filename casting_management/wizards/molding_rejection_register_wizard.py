# -*- coding: utf-8 -*-
from odoo import fields, models, api

class MoldingRejectionRegisterWizard(models.TransientModel):
    _name = 'molding.rejection.register.wizard'
    _description = 'Molding Rejection Register Wizard'

    entry_id = fields.Many2one('casting.production.entry', string='Production Entry', required=True, ondelete='cascade')
    from_date = fields.Date(string='From Date', default=fields.Date.context_today)
    to_date = fields.Date(string='To Date', default=fields.Date.context_today)
    molder_id = fields.Many2one('hr.employee', string='Molder/Contractor')
    shift_id = fields.Many2one('casting.shift', string='Shift')
    line_ids = fields.One2many('molding.rejection.register.wizard.line', 'wizard_id', string='Molding Entries')

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        entry_id = self.env.context.get('default_entry_id')
        if entry_id:
            entry = self.env['casting.production.entry'].browse(entry_id)
            
            # Find matching molding productions based on casting/pattern on the parent entry
            domain = [('ok_qty', '>', 0.0)]
            if entry.casting_id:
                domain.append(('line_ids.casting_id', '=', entry.casting_id.id))
            if entry.pattern_id:
                domain.append(('line_ids.pattern_id', '=', entry.pattern_id.id))
            
            molding_entries = self.env['casting.molding.production'].search(domain)
            
            lines = []
            for mold in molding_entries:
                selected = mold.id in entry.molding_production_ids.ids
                lines.append((0, 0, {
                    'selected': selected,
                    'molding_production_id': mold.id,
                }))
            res['line_ids'] = lines
        return res

    def action_search(self):
        self.ensure_one()
        domain = [('ok_qty', '>', 0.0)]
        if self.entry_id.casting_id:
            domain.append(('line_ids.casting_id', '=', self.entry_id.casting_id.id))
        if self.entry_id.pattern_id:
            domain.append(('line_ids.pattern_id', '=', self.entry_id.pattern_id.id))
        if self.from_date:
            domain.append(('date', '>=', self.from_date))
        if self.to_date:
            domain.append(('date', '<=', self.to_date))
        if self.molder_id:
            domain.append(('molder_id', '=', self.molder_id.id))
        if self.shift_id:
            domain.append(('shift_id', '=', self.shift_id.id))

        molding_entries = self.env['casting.molding.production'].search(domain)

        lines = []
        for mold in molding_entries:
            selected = mold.id in self.entry_id.molding_production_ids.ids
            lines.append((0, 0, {
                'selected': selected,
                'molding_production_id': mold.id,
            }))
        self.write({'line_ids': [(5, 0, 0)] + lines})
        
        # Keep the wizard open
        return {
            'name': 'Register',
            'type': 'ir.actions.act_window',
            'res_model': 'molding.rejection.register.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
            'context': self.env.context,
        }

    def action_save(self):
        self.ensure_one()
        selected_molds = self.line_ids.filtered(lambda l: l.selected).mapped('molding_production_id')
        self.entry_id.write({
            'molding_production_ids': [(6, 0, selected_molds.ids)]
        })
        self.entry_id._compute_available_rej_qty()
        return {'type': 'ir.actions.act_window_close'}


class MoldingRejectionRegisterWizardLine(models.TransientModel):
    _name = 'molding.rejection.register.wizard.line'
    _description = 'Molding Rejection Register Wizard Line'

    wizard_id = fields.Many2one('molding.rejection.register.wizard', ondelete='cascade')
    selected = fields.Boolean(string='Select')
    molding_production_id = fields.Many2one('casting.molding.production', string='Molding Production', required=True)
    
    # Related fields for display in tree view
    date = fields.Date(related='molding_production_id.date', string='Date', readonly=True)
    molder_id = fields.Many2one(related='molding_production_id.molder_id', string='Molder', readonly=True)
    shift_id = fields.Many2one(related='molding_production_id.shift_id', string='Shift', readonly=True)
    start_time = fields.Selection(related='molding_production_id.start_time', string='Start Time', readonly=True)
    end_time = fields.Selection(related='molding_production_id.end_time', string='End Time', readonly=True)
    name = fields.Char(related='molding_production_id.name', string='Entry No', readonly=True)
