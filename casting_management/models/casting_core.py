# -*- coding: utf-8 -*-
from odoo import fields, models, api

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    core_ok = fields.Boolean(string='Core Product')
    core_box_material = fields.Char(string='Core Box Material')
    no_of_core_box = fields.Float(string='No of Core Box')
    no_of_cavity_per_box = fields.Float(string='No of Cavity per Core Box')
    core_production_hour = fields.Float(string='Core Production Hours', default=1.0)
    core_box_life = fields.Integer(string='Core Box Life(Nos)')
    loose_pcs_per_box = fields.Float(string='No of loose pcs per Core Box')
    loose_piece_material = fields.Char(string='Loose Piece Material')
    loose_piece_type = fields.Char(string='Type of loose Piece')
    core_production_qty = fields.Float(string='Core Production Qty')
    core_production_type = fields.Selection([
        ('auto', 'Auto'),
        ('manual', 'Manual')
    ], string='Core Production', default='auto')
    machine_name = fields.Many2one('casting.equipment', string='Machine Name', domain="[('category', '=', 'MACHINES')]")
    casting_id = fields.Many2one('product.template', string='Casting Name', domain="[('casting_ok', '=', True)]")
    casting_code_id = fields.Many2one('casting.master.code', string='Casting Code')

    @api.onchange('casting_id')
    def _onchange_casting_id(self):
        if self.casting_id:
            self.casting_code_id = self.casting_id.id
            self.pattern_id = self.casting_id.pattern_id

    @api.onchange('casting_code_id')
    def _onchange_casting_code_id(self):
        if self.casting_code_id:
            self.casting_id = self.casting_code_id.id
            self.pattern_id = self.casting_id.pattern_id

    # Relational details for core details
    core_line_ids = fields.One2many('casting.core.line', 'core_id', string='Core Details')
    core_history_card_ids = fields.One2many('casting.pattern.history.card', 'core_id', string='Tool History Cards')
    core_history_card_count = fields.Integer(string='History Cards', compute='_compute_core_history_card_count')

    def _compute_core_history_card_count(self):
        for record in self:
            record.core_history_card_count = len(record.core_history_card_ids)

    def action_view_core_history_cards(self):
        self.ensure_one()
        return {
            'name': 'Tool History Cards',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.pattern.history.card',
            'view_mode': 'list,form',
            'domain': [('core_id', '=', self.id)],
            'context': {
                'default_tool_type': 'core',
                'default_core_id': self.id,
                'default_year': str(fields.Date.today().year),
            },
        }


class CastingCoreLine(models.Model):
    _name = 'casting.core.line'
    _description = 'Casting Core Detail Line'

    core_id = fields.Many2one('product.template', string='Core Master', ondelete='cascade', domain="[('core_ok', '=', True)]")
    name = fields.Char(string='Core Name', required=True)
    no_of_core_box = fields.Float(string='No of Core Box')
    per_casting = fields.Float(string='Core per Casting', default=1.0)
    weight = fields.Float(string='Weight of Core(Kg)')
    no_of_cavity_per_box = fields.Float(string='No of Cavity per Core Box')
    core_value = fields.Float(string='Core Value', default=0.0)
    used_for_production = fields.Boolean(string='Used For Production', default=True)

    # Dummy/deprecated fields to prevent Odoo view validation errors during upgrade
    qty = fields.Float(string='Qty (Deprecated)')
    cavity = fields.Integer(string='Cavity (Deprecated)')

    def _auto_init(self):
        cr = self.env.cr
        # Check if old columns exist
        cr.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.columns 
                WHERE table_name = 'casting_core_line' AND column_name = 'qty'
            )
        """)
        has_qty = cr.fetchone()[0]
        cr.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.columns 
                WHERE table_name = 'casting_core_line' AND column_name = 'cavity'
            )
        """)
        has_cavity = cr.fetchone()[0]

        super(CastingCoreLine, self)._auto_init()

        if has_qty:
            cr.execute("""
                UPDATE casting_core_line 
                SET no_of_core_box = qty 
                WHERE no_of_core_box IS NULL OR no_of_core_box = 0
            """)
        if has_cavity:
            cr.execute("""
                UPDATE casting_core_line 
                SET no_of_cavity_per_box = cavity 
                WHERE no_of_cavity_per_box IS NULL OR no_of_cavity_per_box = 0
            """)


class CastingCoreLegacy(models.Model):
    _name = 'casting.core'
    _description = 'Legacy Core Master'
    name = fields.Char(string='Name')
    pattern_id = fields.Integer(string='Pattern')
    sand_type_id = fields.Integer(string='Sand Type')
    no_of_core_box = fields.Float(string='No of Core Box')
    no_of_cavity_per_box = fields.Float(string='No of Cavity')
    core_production_type = fields.Selection([('auto', 'Auto'), ('manual', 'Manual')], string='Core Production Type')
    machine_name = fields.Integer(string='Machine')
    core_box_material = fields.Char(string='Core Box Material')
    core_production_qty = fields.Float(string='Core Production Qty')
    core_production_hour = fields.Float(string='Core Production Hour')
    loose_pcs_per_box = fields.Float(string='Loose Pcs Per Box')
    core_box_life = fields.Integer(string='Core Box Life')
    loose_piece_material = fields.Char(string='Loose Piece Material')
    loose_piece_type = fields.Char(string='Loose Piece Type')
    store_id = fields.Integer(string='Store')
    store_location = fields.Char(string='Location')
    remarks = fields.Text(string='Remarks')
