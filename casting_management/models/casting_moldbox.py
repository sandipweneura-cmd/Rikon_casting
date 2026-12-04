from odoo import fields, models, api

class CastingMoldbox(models.Model):
    _name = 'casting.moldbox'
    _description = 'Casting Mold Box'
    _order = 'name'

    name = fields.Char(string='Mold Box', required=True)
    length = fields.Float(string='Length')
    width = fields.Float(string='Width')
    height = fields.Float(string='Height')
    qty = fields.Float(string='Qty')
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure')
    volume = fields.Float(string='Volume', compute='_compute_volume', store=True, readonly=False)

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Mold Box Master"

    def action_view_registers(self):
        return {
            'name': 'Mold Box Register',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.moldbox',
            'view_mode': 'list,form',
            'target': 'current',
        }

    @api.depends('length', 'width', 'height')
    def _compute_volume(self):
        for record in self:
            record.volume = record.length * record.width * record.height

class CastingMoldboxSet(models.Model):
    _name = 'casting.moldbox.set'
    _description = 'Moldbox Set'
    _order = 'name'

    name = fields.Char(string='MoldBox Set', required=True)
    volume = fields.Float(string='Volume', compute='_compute_total_volume', store=True, readonly=False)

    line_ids = fields.One2many('casting.moldbox.set.line', 'set_id', string='Details')

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "MoldBox Set (Flask Master)"

    def action_view_registers(self):
        return {
            'name': 'MoldBox Set Register',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.moldbox.set',
            'view_mode': 'list,form',
            'target': 'current',
        }

    @api.depends('line_ids.volume')
    def _compute_total_volume(self):
        for record in self:
            record.volume = sum(record.line_ids.mapped('volume'))

class CastingMoldboxSetLine(models.Model):
    _name = 'casting.moldbox.set.line'
    _description = 'Moldbox Set Detail Line'

    set_id = fields.Many2one('casting.moldbox.set', string='Moldbox Set', ondelete='cascade')
    box_type = fields.Selection([
        ('top', 'Top(Cope)'),
        ('cheek', 'Cheek'),
        ('bottom', 'Bottom(Drag)'),
    ], string='Top/Cheek/Bottom', default='top')
    moldbox_id = fields.Many2one('casting.moldbox', string='MoldBox')
    length = fields.Float(string='Length')
    width = fields.Float(string='Width')
    height = fields.Float(string='Height')
    qty = fields.Float(string='Qty')
    volume = fields.Float(string='Volume', compute='_compute_volume', store=True, readonly=False)

    @api.onchange('moldbox_id')
    def _onchange_moldbox_id(self):
        if self.moldbox_id:
            self.length = self.moldbox_id.length
            self.width = self.moldbox_id.width
            self.height = self.moldbox_id.height
            if not self.qty:
                self.qty = 1.0

    @api.depends('qty', 'length', 'width', 'height')
    def _compute_volume(self):
        for line in self:
            line.volume = (line.length or 0.0) * (line.width or 0.0) * (line.height or 0.0) * 1
