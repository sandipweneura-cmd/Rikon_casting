# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.exceptions import UserError

class CastingCoreProductionBatchWizard(models.TransientModel):
    _name = 'casting.core.production.batch.wizard'
    _description = 'Casting Core Production Batch Selection Wizard'

    production_id = fields.Many2one(
        'casting.core.production',
        string='Core Production',
        required=True,
        readonly=True,
    )
    corebox_id = fields.Many2one(
        'product.template',
        string='CoreBox Name',
        related='production_id.corebox_id',
        readonly=True,
    )
    product_id = fields.Many2one(
        'product.product',
        string='Product Variant',
        compute='_compute_product_id',
        store=True,
    )
    qty = fields.Float(
        string='Total OK Qty',
        compute='_compute_qty',
        digits=(16, 4),
        readonly=True,
    )
    lot_id = fields.Many2one(
        'stock.lot',
        string='Batch / Lot Number',
        domain="[('product_id', '=', product_id)]",
        required=True,
    )

    @api.depends('corebox_id')
    def _compute_product_id(self):
        for rec in self:
            rec.product_id = rec.corebox_id.product_variant_id.id if rec.corebox_id else False

    @api.depends('production_id')
    def _compute_qty(self):
        for rec in self:
            rec.qty = sum(rec.production_id.line_ids.mapped('ok_qty'))

    def action_apply(self):
        self.ensure_one()
        if not self.product_id:
            raise UserError(_("Product Variant not found for the selected CoreBox."))
        
        # Search for default warehouse stock location or any internal stock location
        warehouse = self.env['stock.warehouse'].search([('company_id', '=', self.env.company.id)], limit=1)
        location = warehouse.lot_stock_id
        if not location:
            location = self.env['stock.location'].search([
                ('usage', '=', 'internal'),
                ('company_id', '=', self.env.company.id)
            ], limit=1)
        if not location:
            raise UserError(_("No active stock location found for your company."))

        # Search for existing quant
        quant = self.env['stock.quant'].search([
            ('product_id', '=', self.product_id.id),
            ('location_id', '=', location.id),
            ('lot_id', '=', self.lot_id.id)
        ], limit=1)

        if quant:
            quant.write({
                'quantity': quant.quantity + self.qty
            })
        else:
            self.env['stock.quant'].create({
                'product_id': self.product_id.id,
                'location_id': location.id,
                'lot_id': self.lot_id.id,
                'quantity': self.qty,
            })

        # Update production entry to set is_applied and lot_id
        self.production_id.write({
            'lot_id': self.lot_id.id,
            'is_applied': True
        })

        # Deduct consumed raw materials stock
        self.production_id._adjust_material_stock()

        return {'type': 'ir.actions.act_window_close'}
