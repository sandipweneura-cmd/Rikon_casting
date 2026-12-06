# -*- coding: utf-8 -*-
from odoo import fields, models, api
from datetime import datetime, timedelta

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    pattern_ok = fields.Boolean(string='Pattern Product')
    last_pattern_code = fields.Char(string='Last Pattern Code', compute='_compute_last_pattern_code', default=lambda self: self._default_last_pattern_code(), readonly=True)
    pattern_item_name = fields.Char(string='Item Name')
    pattern_casting_code = fields.Char(string='Casting Code')
    revision_no = fields.Char(string='Revision No')
    drawing_no = fields.Char(string='Drawing No')
    no_of_pattern = fields.Integer(string='No of Pattern')
    pattern_material = fields.Char(string='Pattern Material')
    another_methoding = fields.Boolean(string='Another Methoding')
    pattern_type = fields.Selection([
        ('loose', 'Loose'),
        ('mounted', 'Mounted'),
    ], string='Pattern Type', default='loose')
    pattern_manufecture = fields.Char(string='Pattern Manufecture')
    cavity_per_mold = fields.Integer(string='No of Pattern / Cavity Per Mold')
    loose_pcs_per_pattern = fields.Integer(string='No of loose pcs per Pattern')
    loose_piece_material_pattern = fields.Char(string='Pattern Loose Piece Material')
    type_of_loose_piece_pattern = fields.Char(string='Pattern Type of loose Piece')
    status_pattern = fields.Selection([
        ('active', 'Active'),
        ('inactive', 'Inactive'),
    ], string='Pattern Status', default='active') 
    active_date = fields.Date(string='Pattern Active Date', default=fields.Date.context_today)
    ownership = fields.Selection([
        ('own', 'Own By Us'),
        ('customer', 'Own By Customer'),
    ], string='Ownership', default='customer')
    pattern_weight = fields.Float(string='Pattern Weight')
    used_cavity = fields.Char(string='Used Cavity')
    pattern_location_id = fields.Many2one(
        'stock.location',
        string='Location',
        domain="[('usage', '=', 'internal')]",
        help="Warehouse location from Inventory where this pattern is stored."
    )
    pattern_image = fields.Binary(string='Cope Image')
    pattern_image_show_in_card = fields.Boolean(string='Show in Tool History Card', default=False)
    pattern_image_2 = fields.Binary(string='Drag Image')
    pattern_image_2_show_in_card = fields.Boolean(string='Show in Tool History Card', default=False)
    pattern_image_3 = fields.Binary(string='Side / Other Image 1')
    pattern_image_3_show_in_card = fields.Boolean(string='Show in Tool History Card', default=False)
    pattern_image_4 = fields.Binary(string='Side / Other Image 2')
    pattern_image_4_show_in_card = fields.Boolean(string='Show in Tool History Card', default=False)

    @api.onchange('pattern_image')
    def _onchange_pattern_image(self):
        if self.pattern_image:
            self.image_1920 = self.pattern_image

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('pattern_image') and not vals.get('image_1920'):
                vals['image_1920'] = vals['pattern_image']
        return super(ProductTemplate, self).create(vals_list)

    def write(self, vals):
        if 'pattern_image' in vals and 'image_1920' not in vals:
            vals['image_1920'] = vals['pattern_image']
        old_drawings = {rec.id: rec.drawing_no for rec in self} if 'drawing_no' in vals else {}
        res = super(ProductTemplate, self).write(vals)
        if 'drawing_no' in vals and vals.get('drawing_no'):
            new_drawing = vals['drawing_no']
            for pattern in self.filtered('pattern_ok'):
                old_drawing = old_drawings.get(pattern.id)
                castings = self.search([
                    ('casting_ok', '=', True),
                    ('pattern_id', '=', pattern.id),
                    '|',
                    ('spec_casting_drawing', '=', False),
                    ('spec_casting_drawing', '=', old_drawing or ''),
                ])
                if castings:
                    castings.write({'spec_casting_drawing': new_drawing})
        return res

    molding_process_id = fields.Many2one('casting.molding.process', string='Molding Process')
    is_shell_molding = fields.Boolean(string='Is Shell Molding', compute='_compute_is_shell_molding')
    shell_box = fields.Integer(string='Shell Box')
    pattern = fields.Integer(string='Pattern')
    core_box = fields.Integer(string='Core Box')
    mold_line_id = fields.Many2one('casting.mold.line', string='Mold Line', domain="[('status', '=', 'unblock')]")

    @api.depends('molding_process_id', 'molding_process_id.name')
    def _compute_is_shell_molding(self):
        for record in self:
            proc_name = (record.molding_process_id.name or '').strip().lower()
            record.is_shell_molding = 'shell' in proc_name
    sand_type_id = fields.Many2one('product.template', string='Sand Type', domain="[('sand_ok', '=', True)]")
    mold_production = fields.Float(string='Mold Production')
    mold_production_hour = fields.Float(string='Molding Per Hours', default=1.0)
    coat_id = fields.Many2one('casting.coat', string='Coat Details')
    moldbox_set_id = fields.Many2one('casting.moldbox.set', string='Moldbox Set')
    sand_weight_per_mold = fields.Float(string='Sand Weight Per Mold')
    runner_weight_per_mold = fields.Float(string='Runner Wt. Per Mould Box, Kg')
    mold_value = fields.Float(string='Mold Value', compute='_compute_mold_value', store=True, readonly=False)
    letter_detail = fields.Char(string='Letter Detail')
    pattern_value = fields.Float(string='Pattern Cost')
    pattern_insured = fields.Boolean(string='Pattern Insured ?')
    cost_modification = fields.Float(string='Cost modification')
    casting_prod_till_creation = fields.Float(string='Casting prod. till pattern creation')
    casting_prod_total = fields.Float(string='Total Production')
    inward_date = fields.Date(string='Inward Date')
    pattern_life = fields.Integer(string='Pattern Life(Nos)')
    pouring_time = fields.Float(string='Pouring Time(Sec)')
    customer_ids = fields.Many2many('res.partner', 'casting_pattern_partner_rel_tmpl', 'template_id', 'partner_id', string='Customer Details')
    special_instruction = fields.Text(string='Special Instruction')
    reinforcement_detail = fields.Text(string='Re-Inforcement Detail')

    # Methoding Details
    match_plate_code = fields.Char(string='Match Plate Code')
    match_plate_size = fields.Char(string='Match Plate Size')
    methoding_line_ids = fields.One2many('casting.pattern.methoding.line', 'pattern_id', string='Methoding Lines')
    bunch_weight = fields.Float(string='Bunch Weight', compute='_compute_bunch_weight', store=True)

    # Relational details for pattern details
    chill_ids = fields.One2many('pattern.chill.line', 'pattern_id', string='Chill Details')
    sprue_ids = fields.One2many('pattern.sprue.line', 'pattern_id', string='Sprue Details')
    runner_ids = fields.One2many('pattern.runner.line', 'pattern_id', string='Runner Details')
    ingate_ids = fields.One2many('pattern.ingate.line', 'pattern_id', string='InGate Details')
    riser_ids = fields.One2many('pattern.riser.line', 'pattern_id', string='Riser Details')
    consumable_ids = fields.One2many('pattern.consumable.line', 'pattern_id', string='Other Consumables')
    history_card_ids = fields.One2many('casting.pattern.history.card', 'pattern_id', string='Tool History Cards')
    history_card_count = fields.Integer(string='History Cards', compute='_compute_history_card_count')

    def _compute_history_card_count(self):
        for record in self:
            record.history_card_count = len(record.history_card_ids)

    def action_view_history_cards(self):
        self.ensure_one()
        return {
            'name': 'Tool History Cards',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.pattern.history.card',
            'view_mode': 'list,form',
            'domain': [('pattern_id', '=', self.id)],
            'context': {
                'default_pattern_id': self.id,
                'default_year': str(datetime.now().year),
            },
        }

    @api.depends('methoding_line_ids.casting_id.spec_gross_weight', 'methoding_line_ids.no_of_cavity')
    def _compute_bunch_weight(self):
        for record in self:
            record.bunch_weight = sum(line.casting_id.spec_gross_weight * line.no_of_cavity for line in record.methoding_line_ids)

    def action_open_methoding_wizard(self):
        self.ensure_one()
        wizard = self.env['casting.pattern.methoding.wizard'].create({
            'pattern_id': self.id,
            'match_plate_code': self.match_plate_code,
            'match_plate_size': self.match_plate_size,
            'line_ids': [
                (0, 0, {
                    'casting_id': line.casting_id.id,
                    'no_of_cavity': line.no_of_cavity
                }) for line in self.methoding_line_ids
            ]
        })
        return {
            'name': 'Methoding',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.pattern.methoding.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new',
        }

    def _compute_last_pattern_code(self):
        last_pattern = self.env['product.template'].search([('pattern_ok', '=', True)], order='id desc', limit=1)
        last_code = last_pattern.name if last_pattern else ''
        for record in self:
            record.last_pattern_code = last_code

    @api.model
    def _default_last_pattern_code(self):
        last_pattern = self.search([('pattern_ok', '=', True)], order='id desc', limit=1)
        return last_pattern.name if last_pattern else ''

    # New Computed Fields for Reports
    pattern_casting_display = fields.Char(string='Casting', compute='_compute_pattern_casting_display')
    pattern_inward_date = fields.Date(string='Pattern Inward Date', compute='_compute_pattern_inward_date')
    pattern_age_days = fields.Integer(string='Pattern Age (Remaining Life)', compute='_compute_pattern_age_days')
    pattern_total_mold = fields.Float(string='Total Mold', compute='_compute_pattern_total_mold')
    pattern_total_cost = fields.Float(string='Total Cost', compute='_compute_pattern_total_cost')
    pattern_prod_qty_between_dates = fields.Float(string='Production Qty b/w Dates', compute='_compute_pattern_prod_qty_between_dates')
    pattern_casting_weight = fields.Float(string='Weight', compute='_compute_pattern_casting_weight')
    pattern_amortise_cost = fields.Float(string='Pattern Amortise Cost', compute='_compute_pattern_amortise_cost')

    @api.depends('methoding_line_ids.casting_id')
    def _compute_pattern_casting_display(self):
        for record in self:
            castings = record.methoding_line_ids.mapped('casting_id')
            direct_castings = self.env['product.template'].search([
                ('casting_ok', '=', True),
                ('pattern_id', '=', record.id)
            ])
            all_castings = castings | direct_castings
            record.pattern_casting_display = ", ".join(all_castings.mapped('name'))

    def _compute_pattern_inward_date(self):
        for record in self:
            # Search for the latest confirmed purchase order line for this pattern template
            purchase_line = self.env['purchase.order.line'].search([
                ('product_id.product_tmpl_id', '=', record.id),
                ('state', 'in', ['purchase', 'done'])
            ], order='id desc', limit=1)

            if purchase_line:
                po_date = purchase_line.order_id.date_approve or purchase_line.order_id.date_order
                record.pattern_inward_date = po_date.date() if po_date else (record.inward_date or False)
            else:
                record.pattern_inward_date = record.inward_date or False

    @api.depends('pattern_life', 'pattern_total_mold')
    def _compute_pattern_age_days(self):
        for record in self:
            record.pattern_age_days = int(record.pattern_life - record.pattern_total_mold)

    def _compute_pattern_total_mold(self):
        for record in self:
            molding_lines = self.env['casting.molding.production.line'].search([
                ('pattern_id', '=', record.id)
            ])
            record.pattern_total_mold = sum(line.production_id.mold_qty for line in molding_lines)

    @api.depends('pattern_value', 'cost_modification', 'pattern_life')
    def _compute_mold_value(self):
        for record in self:
            base_cost = record.pattern_value + record.cost_modification
            if record.pattern_life > 0:
                record.mold_value = base_cost / record.pattern_life
            else:
                record.mold_value = 0.0

    @api.depends('pattern_value', 'cost_modification', 'pattern_life', 'pattern_total_mold', 'mold_value')
    def _compute_pattern_total_cost(self):
        for record in self:
            per_mold_price = record.mold_value
            if not per_mold_price and record.pattern_life > 0:
                base_cost = record.pattern_value + record.cost_modification
                per_mold_price = base_cost / record.pattern_life
            record.pattern_total_cost = per_mold_price * record.pattern_total_mold

    @api.depends('methoding_line_ids.casting_id')
    def _compute_pattern_prod_qty_between_dates(self):
        prod_filter = self.env.context.get('prod_filter')
        start_date = False
        end_date = False
        
        today = fields.Date.context_today(self)
        if prod_filter == 'this_month':
            start_date = today.replace(day=1)
            end_date = today
        elif prod_filter == 'last_month':
            first_this_month = today.replace(day=1)
            end_date = first_this_month - timedelta(days=1)
            start_date = end_date.replace(day=1)
        elif prod_filter == 'this_year':
            start_date = today.replace(month=1, day=1)
            end_date = today
        else:
            start_date_val = self.env.context.get('start_date')
            end_date_val = self.env.context.get('end_date')
            if start_date_val:
                start_date = fields.Date.to_date(start_date_val)
            if end_date_val:
                end_date = fields.Date.to_date(end_date_val)

        for record in self:
            castings = record.methoding_line_ids.mapped('casting_id')
            direct_castings = self.env['product.template'].search([
                ('casting_ok', '=', True),
                ('pattern_id', '=', record.id)
            ])
            all_castings = castings | direct_castings
            
            if not all_castings:
                record.pattern_prod_qty_between_dates = 0.0
                continue
                
            domain = [
                ('casting_id', 'in', all_castings.ids),
                ('stage', '=', 'finish_goods')
            ]
            if start_date:
                domain.append(('date', '>=', start_date))
            if end_date:
                domain.append(('date', '<=', end_date))
                
            entries = self.env['casting.production.entry'].search(domain)
            record.pattern_prod_qty_between_dates = sum(entry.actual_production for entry in entries)

    @api.depends('methoding_line_ids.casting_id.spec_after_fettling_weight')
    def _compute_pattern_casting_weight(self):
        for record in self:
            castings = record.methoding_line_ids.mapped('casting_id')
            direct_castings = self.env['product.template'].search([
                ('casting_ok', '=', True),
                ('pattern_id', '=', record.id)
            ])
            all_castings = castings | direct_castings
            record.pattern_casting_weight = sum(c.spec_after_fettling_weight for c in all_castings)

    @api.depends('pattern_total_cost', 'pattern_prod_qty_between_dates')
    def _compute_pattern_amortise_cost(self):
        for record in self:
            if record.pattern_prod_qty_between_dates > 0:
                record.pattern_amortise_cost = record.pattern_total_cost / record.pattern_prod_qty_between_dates
            else:
                record.pattern_amortise_cost = 0.0


class CastingPatternLegacy(models.Model):
    _name = 'casting.pattern'
    _description = 'Legacy Pattern Master'
    name = fields.Char(string='Name')
    revision_no = fields.Char(string='Revision No')
    drawing_no = fields.Char(string='Drawing No')
    no_of_pattern = fields.Integer(string='No of Pattern')
    pattern_material = fields.Char(string='Pattern Material')
    another_methoding = fields.Boolean(string='Another Methoding')
    pattern_type = fields.Selection([('loose', 'Loose'), ('mounted', 'Mounted')], string='Pattern Type')
    cavity_per_mold = fields.Integer(string='Cavity Per Mold')
    loose_pcs_per_pattern = fields.Integer(string='Loose Pcs Per Pattern')
    loose_piece_material = fields.Char(string='Loose Piece Material')
    type_of_loose_piece = fields.Char(string='Type of Loose Piece')
    store_id = fields.Integer(string='Store')
    store_location = fields.Char(string='Location')
    status = fields.Selection([('active', 'Active'), ('inactive', 'Inactive')], string='Status')
    active_date = fields.Date(string='Active Date')
    ownership = fields.Selection([('own', 'Own By Us'), ('customer', 'Own By Customer')], string='Ownership')
    remarks = fields.Text(string='Remarks')
    molding_process_id = fields.Integer(string='Molding Process')
    mold_line_id = fields.Integer(string='Mold Line')
    sand_type_id = fields.Integer(string='Sand Type')
    mold_production = fields.Float(string='Mold Production')
    mold_production_hour = fields.Float(string='Mold Production Hour')
    coat_id = fields.Integer(string='Coat')
    moldbox_set_id = fields.Integer(string='Moldbox Set')
    sand_weight_per_mold = fields.Float(string='Sand Weight')
    mold_value = fields.Float(string='Mold Value')
    letter_detail = fields.Char(string='Letter Detail')
    pattern_value = fields.Float(string='Pattern Value')
    pattern_insured = fields.Boolean(string='Pattern Insured')
    cost_modification = fields.Float(string='Cost Modification')
    casting_prod_till_creation = fields.Float(string='Casting Prod Till Creation')
    casting_prod_total = fields.Float(string='Casting Prod Total')
    inward_date = fields.Date(string='Inward Date')
    pattern_life = fields.Integer(string='Pattern Life')
    pouring_time = fields.Float(string='Pouring Time')
    special_instruction = fields.Text(string='Special Instruction')
    reinforcement_detail = fields.Text(string='Reinforcement Detail')


class CastingPatternMethodingLine(models.Model):
    _name = 'casting.pattern.methoding.line'
    _description = 'Casting Pattern Methoding Line'

    pattern_id = fields.Many2one('product.template', string='Pattern', ondelete='cascade')
    casting_id = fields.Many2one('product.template', string='Casting Name', domain="[('casting_ok', '=', True)]")
    casting_code = fields.Char(related='casting_id.code', string='Casting Code', readonly=True)
    no_of_cavity = fields.Integer(string='No Of Cavity')


class CastingPatternMethodingCastingCode(models.Model):
    _name = 'casting.pattern.methoding.casting.code'
    _description = 'Casting Code View'
    _auto = False
    _table = 'casting_pattern_methoding_casting_code'

    name = fields.Char(string='Name', readonly=True)
    code = fields.Char(string='Code', readonly=True)
    product_tmpl_id = fields.Many2one('product.template', string='Casting Product')

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.code or "No Code"

    def init(self):
        self.env.cr.execute("""
            CREATE OR REPLACE VIEW casting_pattern_methoding_casting_code AS (
                SELECT id, name, code, id AS product_tmpl_id
                FROM product_template
                WHERE casting_ok = TRUE
            )
        """)


class CastingPatternMethodingWizard(models.TransientModel):
    _name = 'casting.pattern.methoding.wizard'
    _description = 'Pattern Methoding Wizard'

    pattern_id = fields.Many2one('product.template', string='Pattern', required=True)
    match_plate_code = fields.Char(string='Match Plate Code')
    match_plate_size = fields.Char(string='Match Plate Size')
    
    # Inputs for the active line to add
    casting_id = fields.Many2one('product.template', string='Casting Name', domain="[('casting_ok', '=', True)]")
    casting_code_id = fields.Many2one('casting.pattern.methoding.casting.code', string='Casting Code')
    no_of_cavity = fields.Integer(string='No Of Cavity')
    
    # Lines
    line_ids = fields.One2many('casting.pattern.methoding.wizard.line', 'wizard_id', string='Casting Details')
    
    bunch_weight = fields.Float(string='Bunch Weight', compute='_compute_bunch_weight', readonly=True)

    @api.onchange('casting_id')
    def _onchange_casting_id(self):
        if self.casting_id:
            self.casting_code_id = self.casting_id.id

    @api.onchange('casting_code_id')
    def _onchange_casting_code_id(self):
        if self.casting_code_id:
            self.casting_id = self.casting_code_id.id

    @api.depends('line_ids.casting_id.spec_gross_weight', 'line_ids.no_of_cavity')
    def _compute_bunch_weight(self):
        for wizard in self:
            wizard.bunch_weight = sum(line.casting_id.spec_gross_weight * line.no_of_cavity for line in wizard.line_ids)

    def action_add_line(self):
        self.ensure_one()
        if not self.casting_id:
            return {
                'name': 'Methoding',
                'type': 'ir.actions.act_window',
                'res_model': 'casting.pattern.methoding.wizard',
                'view_mode': 'form',
                'res_id': self.id,
                'target': 'new',
            }
        
        # Check if casting already exists in wizard lines
        existing_line = self.line_ids.filtered(lambda l: l.casting_id == self.casting_id)
        if existing_line:
            existing_line.no_of_cavity += self.no_of_cavity or 1
        else:
            self.write({
                'line_ids': [(0, 0, {
                    'casting_id': self.casting_id.id,
                    'no_of_cavity': self.no_of_cavity or 1
                })]
            })
        
        # Clear inputs
        self.write({
            'casting_id': False,
            'casting_code_id': False,
            'no_of_cavity': 0
        })
        
        return {
            'name': 'Methoding',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.pattern.methoding.wizard',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_clear_inputs(self):
        self.ensure_one()
        self.write({
            'casting_id': False,
            'casting_code_id': False,
            'no_of_cavity': 0
        })
        return {
            'name': 'Methoding',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.pattern.methoding.wizard',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_save(self):
        self.ensure_one()
        self.pattern_id.write({
            'match_plate_code': self.match_plate_code,
            'match_plate_size': self.match_plate_size,
            'methoding_line_ids': [(5, 0, 0)] + [
                (0, 0, {
                    'casting_id': line.casting_id.id,
                    'no_of_cavity': line.no_of_cavity
                }) for line in self.line_ids
            ]
        })
        return {'type': 'ir.actions.act_window_close'}


class CastingPatternMethodingWizardLine(models.TransientModel):
    _name = 'casting.pattern.methoding.wizard.line'
    _description = 'Pattern Methoding Wizard Line'

    wizard_id = fields.Many2one('casting.pattern.methoding.wizard', string='Wizard', ondelete='cascade')
    casting_id = fields.Many2one('product.template', string='Casting Name', domain="[('casting_ok', '=', True)]")
    casting_code = fields.Char(related='casting_id.code', string='Casting Code', readonly=True)
    no_of_cavity = fields.Integer(string='No Of Cavity')
