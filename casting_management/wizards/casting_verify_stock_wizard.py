# -*- coding: utf-8 -*-
from odoo import fields, models, api

class CastingVerifyStockWizard(models.TransientModel):
    _name = 'casting.verify.stock.wizard'
    _description = 'Verify Stock Wizard'

    production_id = fields.Many2one(
        'casting.core.production',
        string='Core Production',
        readonly=True,
    )
    molding_production_id = fields.Many2one(
        'casting.molding.production',
        string='Molding Production',
        readonly=True,
    )
    sand_type_id = fields.Many2one(
        'product.template',
        string='Sand Type',
        readonly=True,
    )
    line_ids = fields.One2many(
        'casting.verify.stock.wizard.line',
        'wizard_id',
        string='Stock Lines',
    )


class CastingVerifyStockWizardLine(models.TransientModel):
    _name = 'casting.verify.stock.wizard.line'
    _description = 'Verify Stock Wizard Line'

    wizard_id = fields.Many2one(
        'casting.verify.stock.wizard',
        ondelete='cascade',
    )
    material_id = fields.Many2one(
        'product.template',
        string='Material',
        readonly=True,
    )
    item_name = fields.Char(
        string='Item Name',
        readonly=True,
    )
    item_code = fields.Char(
        string='Item Code',
        readonly=True,
    )
    ratio = fields.Float(
        string='Ratio',
        digits=(16, 4),
        readonly=True,
    )
    available_stock = fields.Float(
        string='Available Stock',
        digits=(16, 4),
        readonly=True,
    )
    consumed_qty = fields.Float(
        string='Consumed Qty',
        digits=(16, 4),
        default=0.0,
        readonly=True,
    )
    rate = fields.Float(
        string='Rate',
        digits=(16, 4),
        readonly=True,
    )
    total_rate = fields.Float(
        string='Total Rate',
        digits=(16, 4),
        readonly=True,
    )

