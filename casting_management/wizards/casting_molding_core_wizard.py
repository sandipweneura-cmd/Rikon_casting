# -*- coding: utf-8 -*-
from odoo import fields, models, api

class CastingMoldingCoreWizard(models.TransientModel):
    _name = 'casting.molding.core.wizard'
    _description = 'Molding Core Details Wizard'

    production_id = fields.Many2one(
        'casting.molding.production',
        string='Molding Production',
        readonly=True,
    )
    line_ids = fields.One2many(
        'casting.molding.core.wizard.line',
        'wizard_id',
        string='Core Details',
    )


class CastingMoldingCoreWizardLine(models.TransientModel):
    _name = 'casting.molding.core.wizard.line'
    _description = 'Molding Core Details Wizard Line'

    wizard_id = fields.Many2one(
        'casting.molding.core.wizard',
        ondelete='cascade',
    )
    core_id = fields.Many2one(
        'product.template',
        string='Core Box Name',
        readonly=True,
    )
    qty_per_casting = fields.Char(
        string='Qty per Casting',
        readonly=True,
    )
    avail_stock = fields.Float(
        string='Avail Stock',
        readonly=True,
    )
    consumed_qty = fields.Float(
        string='Core Consumed Qty',
        readonly=True,
    )
