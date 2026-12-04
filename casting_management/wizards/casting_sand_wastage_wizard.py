# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.exceptions import UserError


class CastingSandWastageWizard(models.TransientModel):
    _name = 'casting.sand.wastage.wizard'
    _description = 'Sand Wastage Wizard'

    production_id = fields.Many2one(
        'casting.core.production',
        string='Core Production',
        readonly=True,
    )
    sand_type_id = fields.Many2one(
        'product.template',
        string='Sand Type',
        readonly=True,
    )
    wastage_sand = fields.Float(
        string='Wastage Sand (kg.)',
        required=True,
        default=0.0,
    )
    reason = fields.Selection([
        ('spillage',        'Spillage'),
        ('mold_breakage',   'Mold Breakage'),
        ('core_defect',     'Core Defect'),
        ('excess_mixing',   'Excess Mixing'),
        ('machine_fault',   'Machine Fault'),
        ('other',           'Other'),
    ], string='Reason')

    def action_save(self):
        """Save the wastage record and close the wizard."""
        self.ensure_one()
        if self.wastage_sand <= 0:
            raise UserError(_('Wastage Sand must be greater than 0.'))
        if not self.reason:
            raise UserError(_('Please select a Reason before saving.'))
        # Log a note on the parent production record
        if self.production_id:
            reason_label = dict(self._fields['reason'].selection).get(self.reason, self.reason)
            msg = _(
                '<b>Sand Wastage Recorded</b><br/>'
                'Wastage: <b>%(waste)s kg.</b><br/>'
                'Reason: <b>%(reason)s</b>',
                waste=self.wastage_sand,
                reason=reason_label,
            )
            self.production_id.message_post(body=msg)
        return {'type': 'ir.actions.act_window_close'}

    def action_close(self):
        """Close the wizard without saving."""
        return {'type': 'ir.actions.act_window_close'}
