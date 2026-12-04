# -*- coding: utf-8 -*-
from odoo import fields, models, api


class CastingRouteMaster(models.Model):
    _name = 'casting.route.master'
    _description = 'Route Master'
    _order = 'product_id, metal_grade_id'
    _rec_name = 'product_id'

    # ── Header fields ──────────────────────────────────────────────
    product_id = fields.Many2one(
        'product.template',
        string='Item Name',
        required=True,
        domain="[('casting_ok', '=', True)]",
        ondelete='restrict'
    )
    item_code = fields.Char(
        string='Item Code',
        related='product_id.code',
        store=True,
        readonly=True
    )
    metal_grade_id = fields.Many2one(
        'casting.metal.grade',
        string='Metal Name',
        required=True,
        domain="[('id', 'in', applicable_grade_domain_ids)]"
    )

    # computed helper: ids of grades applicable to the selected product
    applicable_grade_domain_ids = fields.Many2many(
        'casting.metal.grade',
        compute='_compute_applicable_grade_domain_ids',
        string='Applicable Grades (domain helper)'
    )

    # ── Process lines ──────────────────────────────────────────────
    route_line_ids = fields.One2many(
        'casting.route.master.line',
        'route_master_id',
        string='Process Lines'
    )

    # ── Computed domain helper ─────────────────────────────────────
    @api.depends('product_id')
    def _compute_applicable_grade_domain_ids(self):
        for rec in self:
            rec.applicable_grade_domain_ids = rec.product_id.applicable_grade_ids if rec.product_id else self.env['casting.metal.grade']

    # ── Onchange: auto-fill single metal grade ─────────────────────
    @api.onchange('product_id')
    def _onchange_product_id(self):
        self.metal_grade_id = False
        if self.product_id and len(self.product_id.applicable_grade_ids) == 1:
            self.metal_grade_id = self.product_id.applicable_grade_ids[0]




class CastingRouteMasterLine(models.Model):
    _name = 'casting.route.master.line'
    _description = 'Route Master Process Line'
    _order = 'sequence, id'

    route_master_id = fields.Many2one(
        'casting.route.master',
        string='Route Master',
        ondelete='cascade',
        required=True
    )
    sequence = fields.Integer(string='Sequence', default=10)
    process_id = fields.Many2one(
        'casting.production.process',
        string='Process Name',
        required=True
    )
    sub_process_id = fields.Many2one(
        'casting.production.process',
        string='Sub Process'
    )
    is_last_process_as_cast = fields.Boolean(string='Last Process for As Cast', default=False)
    is_raw = fields.Boolean(string='IsRaw', default=False)
    process_type = fields.Selection([
        ('inhouse', 'InHouse'),
        ('jobwork', 'Jobwork'),
    ], string='Type', default='inhouse', required=True)
    cycle_time_mins = fields.Float(string='Cycle Time (Mins)', default=1.0)
    worker_efficiency = fields.Float(string='Worker Efficiency (1.0 = 100%)', default=1.0)
    daily_working_hours = fields.Float(string='Daily Working Hours', default=8.0)

    # ── Move Up / Down ─────────────────────────────────────────────
    def action_move_up(self):
        self.ensure_one()
        lines = self.route_master_id.route_line_ids.sorted('sequence')
        idx = list(lines).index(self)
        if idx > 0:
            prev = lines[idx - 1]
            self.sequence, prev.sequence = prev.sequence, self.sequence

    def action_move_down(self):
        self.ensure_one()
        lines = self.route_master_id.route_line_ids.sorted('sequence')
        idx = list(lines).index(self)
        if idx < len(lines) - 1:
            nxt = lines[idx + 1]
            self.sequence, nxt.sequence = nxt.sequence, self.sequence
