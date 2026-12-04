# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.exceptions import UserError

class CastingPouringEntry(models.Model):
    _name = 'casting.pouring.entry'
    _description = 'Pouring Entry'
    _order = 'date desc, id desc'

    sequence = fields.Integer(string='Sr No', compute='_compute_entry_sequence')
    name = fields.Char(string='Entry No', required=True, copy=False, readonly=True, index=True, default='New')
    date = fields.Date(string='Date', default=fields.Date.context_today, required=True)
    heat_no_id = fields.Many2one(
        'casting.melting.entry', 
        string='Heat No', 
        required=True,
        domain="[('state', '=', 'registered'), ('is_poured', '=', False)]"
    )
    metal = fields.Char(string='Metal', related='heat_no_id.metal_grade_id.name', readonly=True)
    furnace_id = fields.Many2one('casting.furnace', related='heat_no_id.furnace_id', string='Furnace', readonly=True, store=True)
    shift_id = fields.Many2one('casting.shift', related='heat_no_id.shift_id', string='Shift', readonly=True, store=True)
    
    operator_id = fields.Many2one(
        'hr.employee', string='Operator',
        domain="[('department_id.name', '=', 'Melting/Pouring')]",
        required=True
    )
    helper_id = fields.Many2one(
        'hr.employee', string='Helper',
        domain="[('department_id.name', '=', 'Melting/Pouring')]"
    )

    # Main Grid
    line_ids = fields.One2many('casting.pouring.entry.line', 'pouring_id', string='Pouring Details')

    # Totals
    total_melt = fields.Float(string='Total Melt(Kg)', compute='_compute_total_melt', store=True, readonly=False)
    total_pour = fields.Float(string='Total Pour(Kg)', compute='_compute_totals', store=True)

    @api.depends('heat_no_id.total_charging_qty')
    def _compute_total_melt(self):
        for rec in self:
            if rec.heat_no_id:
                rec.total_melt = rec.heat_no_id.total_charging_qty
            else:
                rec.total_melt = 520.0

    def _compute_entry_sequence(self):
        self.env.cr.execute("""
            SELECT id FROM casting_pouring_entry
            ORDER BY date DESC, id DESC
        """)
        ids = [row[0] for row in self.env.cr.fetchall()]
        for rec in self:
            try:
                rec.sequence = ids.index(rec.id) + 1
            except ValueError:
                rec.sequence = 0

    net_wt = fields.Float(string='Nt Wt. (Kg)', compute='_compute_totals', store=True)
    rr = fields.Float(string='RR', compute='_compute_totals', store=True)
    loss = fields.Float(string='Loss (Kg)', compute='_compute_totals', store=True)
    loss_percent = fields.Float(string='Loss %', compute='_compute_totals', store=True)

    remarks = fields.Text(string='Remarks')
    ref_doc = fields.Binary(string='Ref Doc')
    ref_doc_filename = fields.Char(string='Ref Doc Filename')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('registered', 'Registered')
    ], string='Status', default='draft', required=True)

    @api.depends('line_ids.total_gross_weight', 'line_ids.total_net_weight', 'total_melt')
    def _compute_totals(self):
        for rec in self:
            total_pour = sum(line.total_gross_weight for line in rec.line_ids)
            net_wt = sum(line.total_net_weight for line in rec.line_ids)
            rec.total_pour = total_pour
            rec.net_wt = net_wt
            if rec.total_melt >= total_pour:
                rec.loss = 0.0
                rec.loss_percent = 0.0
                rec.rr = total_pour - net_wt + (rec.total_melt - total_pour)
            else:
                rec.loss = rec.total_melt - total_pour
                rec.rr = total_pour - net_wt
                if rec.total_melt > 0:
                    rec.loss_percent = (rec.loss / rec.total_melt) * 100.0
                else:
                    rec.loss_percent = 0.0


    def action_register(self):
        self.ensure_one()
        if not self.line_ids:
            raise UserError(_("Cannot register an entry with no details lines."))
        self.write({'state': 'registered'})
        return True

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name') or vals.get('name') == 'New':
                date_val = fields.Date.to_date(vals.get('date')) or fields.Date.context_today(self)
                day_str = date_val.strftime('%d')
                year_str = date_val.strftime('%y')
                month_str = date_val.strftime('%m')
                prefix = f"{day_str}{year_str}{month_str}"
                
                self.env.cr.execute("""
                    SELECT name FROM casting_pouring_entry 
                    WHERE name LIKE %s 
                    ORDER BY name DESC LIMIT 1
                """, (prefix + '%',))
                res = self.env.cr.fetchone()
                if res:
                    last_seq = res[0]
                    try:
                        seq_num = int(last_seq[len(prefix):]) + 1
                    except ValueError:
                        seq_num = 1
                else:
                    seq_num = 1
                vals['name'] = f"{prefix}{str(seq_num).zfill(5)}"
        return super(CastingPouringEntry, self).create(vals_list)


class CastingPouringEntryLine(models.Model):
    _name = 'casting.pouring.entry.line'
    _description = 'Casting Pouring Entry Line'

    pouring_id = fields.Many2one('casting.pouring.entry', ondelete='cascade')
    casting_id = fields.Many2one('product.template', string='Casting Name', required=True, domain="[('casting_ok', '=', True)]")
    casting_code_id = fields.Many2one('casting.master.code', string='Casting Code', required=True)
    pattern_id = fields.Many2one('product.template', string='Combi/Pattern', readonly=True)
    sand_type_id = fields.Many2one('product.template', string='Sand Type', readonly=True)

    available_mold = fields.Float(string='Available Mold', readonly=True)
    available_cavity = fields.Float(string='Available Cavity', compute='_compute_available_cavity', store=True)
    mold_qty = fields.Float(string='Poured Qty (Molds)', default=0.0)
    cavity = fields.Integer(string='Cavity', default=1, readonly=True)
    qty = fields.Float(string='Total Poured Qty (Pcs)', compute='_compute_line_totals', store=True)
    
    net_weight = fields.Float(string='Net Weight', readonly=True)
    gross_weight = fields.Float(string='Gross Weight', readonly=True)

    total_net_weight = fields.Float(string='Total Net Weight', compute='_compute_line_totals', store=True)
    total_gross_weight = fields.Float(string='Total Gross Weight', compute='_compute_line_totals', store=True)
    sequence = fields.Integer(string='Sr No', compute='_compute_sequence')

    @api.onchange('casting_id')
    def _onchange_casting_id(self):
        if self.casting_id:
            self.casting_code_id = self.casting_id.id
            pattern = self.casting_id.pattern_id
            if pattern:
                self.pattern_id = pattern.id
                self.cavity = pattern.cavity_per_mold or 1
                
                # Get Sand Type from Pattern Master directly
                self.sand_type_id = pattern.sand_type_id.id if pattern.sand_type_id else False

                # Calculate Available Mold
                molding_lines = self.env['casting.molding.production.line'].search([
                    ('pattern_id', '=', pattern.id),
                    ('production_id.state', '=', 'registered')
                ])
                molded_qty = sum(line.production_id.ok_qty for line in molding_lines)

                pouring_lines = self.env['casting.pouring.entry.line'].search([
                    ('pattern_id', '=', pattern.id),
                    ('pouring_id.state', '=', 'registered')
                ])
                poured_qty = sum(line.mold_qty for line in pouring_lines)

                self.available_mold = max(0.0, molded_qty - poured_qty)
            else:
                self.pattern_id = False
                self.cavity = 1
                self.sand_type_id = False
                self.available_mold = 0.0
            
            self.net_weight = self.casting_id.spec_after_fettling_weight
            self.gross_weight = self.casting_id.spec_gross_weight

    @api.onchange('casting_code_id')
    def _onchange_casting_code_id(self):
        if self.casting_code_id:
            self.casting_id = self.casting_code_id.id
            self._onchange_casting_id()

    @api.depends('available_mold', 'cavity')
    def _compute_available_cavity(self):
        for line in self:
            line.available_cavity = line.available_mold * line.cavity

    @api.depends('mold_qty', 'cavity', 'net_weight', 'gross_weight')
    def _compute_line_totals(self):
        for line in self:
            line.qty = line.mold_qty * line.cavity
            line.total_net_weight = line.qty * line.net_weight
            line.total_gross_weight = line.qty * line.gross_weight

    def _compute_sequence(self):
        for rec in self:
            if rec.pouring_id:
                lines = rec.pouring_id.line_ids
                try:
                    rec.sequence = list(lines).index(rec) + 1
                except ValueError:
                    rec.sequence = 1
            else:
                rec.sequence = 1
