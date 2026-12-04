# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.exceptions import UserError
from datetime import datetime

def _parse_datetime(value):
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    try:
        return fields.Datetime.to_datetime(value)
    except Exception:
        pass
    try:
        dt = datetime.strptime(value.strip().upper(), '%I:%M %p')
        return datetime.combine(datetime.today(), dt.time())
    except Exception:
        pass
    try:
        dt = datetime.strptime(value.strip(), '%H:%M')
        return datetime.combine(datetime.today(), dt.time())
    except Exception:
        pass
    return None

def _get_time_selection(self=None):
    selection = []
    for h in range(24):
        hour_12 = h % 12
        if hour_12 == 0:
            hour_12 = 12
        period = "AM" if h < 12 else "PM"
        for m in (0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55):
            time_str = f"{str(hour_12).zfill(2)}:{str(m).zfill(2)} {period}"
            selection.append((time_str, time_str))
    return selection

class CastingKnockoutEntry(models.Model):
    _name = 'casting.knockout.entry'
    _description = 'Knockout Entry'
    _order = 'date desc, id desc'

    name = fields.Char(string='Entry No', required=True, copy=False, readonly=True, index=True, default='New')
    
    # Tab 1: Process Perform
    casting_id = fields.Many2one('product.template', string='Casting Name', domain="[('casting_ok', '=', True)]")
    casting_code_id = fields.Many2one('casting.master.code', string='Casting Code')
    metal_grade_id = fields.Many2one('casting.metal.grade', string='Select Metal Grade')
    prev_process = fields.Char(string='Prev Process', default='POURING', readonly=True)
    next_process = fields.Char(string='Next Process', compute='_compute_next_process', store=True)
    qty = fields.Float(string='Qty', default=1.0)
    available_stock_display = fields.Char(string='Available Stock', compute='_compute_available_stock_display')
    weight = fields.Float(string='Weight', related='casting_id.spec_after_fettling_weight', readonly=True)

    STAGE_LABEL_MAP = {
        'fettling': 'FETTLING',
        'shotblast': 'SHOTBLAST',
        'grinder': 'GRINDER',
        'visual_inspection': 'VISUAL INSPECTION',
        'painting': 'PAINTING',
        'galvanize': 'GALVANIZE',
        'machining': 'MACHINING',
        'ced_coating': 'CED COATING',
        'oil_deeping': 'OIL DEEPING',
        'finish_goods': 'FINISH GOODS',
        'heat_treatment_entry': 'HEAT TREATMENT',
        'first_stage_inspection': 'FIRST STAGE INSPECTION',
        'second_stage_inspection': 'SECOND STAGE INSPECTION',
    }

    @api.depends('casting_id', 'metal_grade_id')
    def _compute_next_process(self):
        for rec in self:
            if not rec.casting_id:
                rec.next_process = ''
                continue
            route = self.env['casting.route.master'].search([
                ('product_id', '=', rec.casting_id.id),
                ('metal_grade_id', '=', rec.metal_grade_id.id) if rec.metal_grade_id else ('metal_grade_id', '=', False),
            ], limit=1)
            if not route and rec.metal_grade_id:
                route = self.env['casting.route.master'].search([
                    ('product_id', '=', rec.casting_id.id),
                ], limit=1)
            if not route:
                rec.next_process = ''
                continue
            stages = []
            for line in route.route_line_ids.sorted('sequence'):
                if line.process_id and line.process_id.name:
                    stg = self.env['casting.production.entry']._process_to_stage(line.process_id.name)
                    if stg:
                        stages.append(stg)
            try:
                ko_idx = -1
                if 'knockout' in stages:
                    ko_idx = stages.index('knockout')
                elif 'knockout_entry' in stages:
                    ko_idx = stages.index('knockout_entry')
            except Exception:
                ko_idx = -1
            if ko_idx >= 0 and ko_idx + 1 < len(stages):
                next_stg = stages[ko_idx + 1]
                rec.next_process = rec.STAGE_LABEL_MAP.get(next_stg, next_stg.upper().replace('_', ' '))
            else:
                rec.next_process = ''

    # Tab 2: Item Details
    item_line_ids = fields.One2many('casting.knockout.item.line', 'knockout_id', string='Item Details')

    # Tab 3: Time Details
    shift_id = fields.Many2one('casting.shift', string='Shift')
    date = fields.Date(string='Process Start Date', default=fields.Date.context_today)
    start_time = fields.Selection(selection=_get_time_selection, string='Start Time', default='11:35 AM')
    end_date = fields.Date(string='Process End Date', default=fields.Date.context_today)
    end_time = fields.Selection(selection=_get_time_selection, string='End Time', default='11:35 AM')
    time_duration = fields.Char(string='Time Duration', compute='_compute_time_duration')

    # Load/Unload (Per Casting)
    ideal_time = fields.Char(string='Ideal Time', default='00:00')
    act_time = fields.Char(string='Act. Time', default='00:00')
    time_diff = fields.Char(string='Time Diff.', default='00:00')

    casting_should_be_produced = fields.Float(string='Casting should be Produced', default=0.0)
    actual_production = fields.Float(string='Actual Production', default=1.0)
    difference = fields.Float(string='Difference', compute='_compute_difference', store=True)

    # Other Detail (Bottom Panel)
    machine_id = fields.Many2one('casting.equipment', string='Machine', domain="[('category', '=', 'MACHINES')]")
    employee_id = fields.Many2one('hr.employee', string='Contractor/Emp Name')
    remark = fields.Text(string='Remark')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('registered', 'Registered')
    ], string='Status', default='draft', required=True)

    # Heatwise breakdown lines (stored)
    heat_line_ids = fields.One2many('casting.knockout.heat.line', 'knockout_id', string='Heatwise Details')

    @api.onchange('casting_id')
    def _onchange_casting_id(self):
        if self.casting_id:
            self.casting_code_id = self.casting_id.id
            if self.casting_id.spec_metal_name_id:
                self.metal_grade_id = self.casting_id.spec_metal_name_id.id


    @api.onchange('casting_code_id')
    def _onchange_casting_code_id(self):
        if self.casting_code_id:
            self.casting_id = self.casting_code_id.id
            self._onchange_casting_id()

    @api.onchange('qty')
    def _onchange_qty(self):
        self.actual_production = self.qty

    @api.depends('casting_id')
    def _compute_available_stock_display(self):
        for rec in self:
            if not rec.casting_id:
                rec.available_stock_display = "0 / 0"
                continue
            
            pouring_lines = self.env['casting.pouring.entry.line'].search([
                ('casting_id', '=', rec.casting_id.id),
                ('pouring_id.state', '=', 'registered')
            ])
            total_poured = sum(line.qty for line in pouring_lines)
            
            knockout_entries = self.env['casting.knockout.entry'].search([
                ('casting_id', '=', rec.casting_id.id),
                ('id', '!=', rec.id),
                ('state', '=', 'registered')
            ])
            total_knocked_out = sum(e.qty for e in knockout_entries)
            
            available_to_knockout = max(0.0, total_poured - total_knocked_out)
            rec.available_stock_display = f"{int(available_to_knockout)} / {int(rec.casting_id.qty_available or total_poured)}"

    @api.constrains('qty', 'casting_id')
    def _check_available_stock_knockout(self):
        if self.env.context.get('skip_rejection_constrain') or self.env.context.get('skip_stock_check'):
            return
        for rec in self:
            if rec.casting_id:
                pouring_lines = self.env['casting.pouring.entry.line'].search([
                    ('casting_id', '=', rec.casting_id.id),
                    ('pouring_id.state', '=', 'registered')
                ])
                total_poured = sum(line.qty for line in pouring_lines)
                
                knockout_entries = self.env['casting.knockout.entry'].search([
                    ('casting_id', '=', rec.casting_id.id),
                    ('id', '!=', rec._origin.id or rec.id),
                    ('state', '=', 'registered')
                ])
                total_knocked_out = sum(e.qty for e in knockout_entries)
                
                available_to_knockout = max(0.0, total_poured - total_knocked_out)
                if rec.qty > available_to_knockout:
                    raise UserError(_("Entered quantity (%s) cannot exceed available stock (%s) for casting %s.") % (rec.qty, available_to_knockout, rec.casting_id.display_name))

    @api.depends('start_time', 'end_time')
    def _compute_time_duration(self):
        for rec in self:
            if not rec.start_time or not rec.end_time:
                rec.time_duration = "00:00"
                continue
            try:
                t1 = _parse_datetime(rec.start_time)
                t2 = _parse_datetime(rec.end_time)
                if t1 and t2:
                    diff = t2 - t1
                    hours, remainder = divmod(diff.total_seconds(), 3600)
                    minutes, _ = divmod(remainder, 60)
                    rec.time_duration = f"{int(hours):02d}:{int(minutes):02d}"
                else:
                    rec.time_duration = "00:00"
            except Exception:
                rec.time_duration = "00:00"

    @api.depends('casting_should_be_produced', 'actual_production')
    def _compute_difference(self):
        for rec in self:
            rec.difference = rec.actual_production - rec.casting_should_be_produced

    def action_register(self):
        self.ensure_one()
        self.write({'state': 'registered'})
        return True

    def action_open_heatwise_wizard(self):
        self.ensure_one()
        if not self.casting_id:
            raise UserError(_("Please select a Casting Name first."))
            
        wizard = self.env['casting.knockout.heatwise.wizard'].create({
            'knockout_id': self.id,
            'casting_id': self.casting_id.id,
        })
        wizard._populate_lines()
        
        return {
            'name': _('Heatwise Entry'),
            'type': 'ir.actions.act_window',
            'res_model': 'casting.knockout.heatwise.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new',
        }

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name') or vals.get('name') == 'New':
                date_val = fields.Date.to_date(vals.get('date')) or fields.Date.context_today(self)
                day_str = date_val.strftime('%d')
                year_str = date_val.strftime('%y')
                month_str = date_val.strftime('%m')
                prefix = f"KO{day_str}{year_str}{month_str}"
                
                self.env.cr.execute("""
                    SELECT name FROM casting_knockout_entry 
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
        return super(CastingKnockoutEntry, self).create(vals_list)


class CastingKnockoutItemLine(models.Model):
    _name = 'casting.knockout.item.line'
    _description = 'Casting Knockout Item Line'

    knockout_id = fields.Many2one('casting.knockout.entry', ondelete='cascade')
    item_id = fields.Many2one('product.template', string='Item Name', domain="[('purchase_ok', '=', True)]")
    item_code_id = fields.Many2one('product.template', string='Item Code', domain="[('purchase_ok', '=', True)]")
    available_stock = fields.Float(string='Available Stock', readonly=True)
    qty = fields.Float(string='Qty', default=0.0)

    @api.onchange('item_id')
    def _onchange_item_id(self):
        if self.item_id:
            self.item_code_id = self.item_id.id
            self.available_stock = self.item_id.qty_available

    @api.onchange('item_code_id')
    def _onchange_item_code_id(self):
        if self.item_code_id:
            self.item_id = self.item_code_id.id
            self._onchange_item_id()


class CastingKnockoutHeatLine(models.Model):
    _name = 'casting.knockout.heat.line'
    _description = 'Casting Knockout Heat Line'

    knockout_id = fields.Many2one('casting.knockout.entry', ondelete='cascade')
    heat_no_id = fields.Many2one('casting.melting.entry', string='Heat No', required=True)
    qty = fields.Float(string='Transfer Qty', default=0.0)


class CastingKnockoutHeatwiseWizard(models.TransientModel):
    _name = 'casting.knockout.heatwise.wizard'
    _description = 'Knockout Heatwise Wizard'

    knockout_id = fields.Many2one('casting.knockout.entry', required=True)
    casting_id = fields.Many2one('product.template', required=True)
    line_ids = fields.One2many('casting.knockout.heatwise.wizard.line', 'wizard_id', string='Lines')

    def _populate_lines(self):
        self.ensure_one()
        # Find all pouring lines for this casting
        pouring_lines = self.env['casting.pouring.entry.line'].search([
            ('casting_id', '=', self.casting_id.id),
        ])

        
        # Group by heat_no_id (via pouring_id) and sort oldest first for FIFO
        heats = pouring_lines.mapped('pouring_id.heat_no_id')
        heats = heats.sorted(key=lambda h: (h.date or '', h.id))
        
        # Calculate discrepancy between actual registered knockout entries and heat lines
        all_knockout_lines = self.env['casting.knockout.heat.line'].search([
            ('knockout_id.casting_id', '=', self.casting_id.id),
            ('knockout_id', '!=', self.knockout_id.id)
        ])
        total_heat_knocked = sum(line.qty for line in all_knockout_lines)
        
        current_ko_entries = self.env['casting.knockout.entry'].search([
            ('casting_id', '=', self.casting_id.id),
            ('state', '=', 'registered'),
            ('id', '!=', self.knockout_id.id)
        ])
        total_actual_knocked = sum(e.qty for e in current_ko_entries)
        
        discrepancy = max(0.0, total_actual_knocked - total_heat_knocked)
        
        remaining_qty = self.knockout_id.qty
        
        wizard_lines = []
        for heat in heats:
            # 1. Total poured for this casting and heat
            poured_qty = sum(line.qty for line in pouring_lines.filtered(lambda l: l.pouring_id.heat_no_id.id == heat.id))

            # 2. Total knocked out for this casting and heat (excluding current record)
            knockout_lines = all_knockout_lines.filtered(lambda l: l.heat_no_id.id == heat.id)

            knocked_qty = sum(line.qty for line in knockout_lines)
            
            # Deduct discrepancy from this heat's stock
            if discrepancy > 0:
                avail_to_deduct = max(0.0, poured_qty - knocked_qty)
                deduction = min(avail_to_deduct, discrepancy)
                knocked_qty += deduction
                discrepancy -= deduction
                
            batch_stock = max(0.0, poured_qty - knocked_qty)
            if batch_stock <= 0:
                continue
                
            # FIFO distribution:
            if remaining_qty > 0:
                transfer_qty = min(batch_stock, remaining_qty)
                remaining_qty -= transfer_qty
            else:
                transfer_qty = 0.0
            
            metal_name = heat.metal_grade_id.name if heat.metal_grade_id else ''
            
            wizard_lines.append((0, 0, {
                'heat_no_id': heat.id,
                'metal_name': metal_name,
                'batch_stock': batch_stock,
                'transfer_qty': transfer_qty,
            }))
            
        self.line_ids = wizard_lines

    def action_apply(self):
        self.ensure_one()
        # Clear existing heat lines on the entry
        self.knockout_id.heat_line_ids.unlink()
        
        new_heat_lines = []
        total_qty = 0.0
        for line in self.line_ids:
            if line.transfer_qty > 0:
                if line.transfer_qty > line.batch_stock:
                    raise UserError(_("Transfer Qty cannot exceed Batch Stock for Heat %s.") % line.heat_no_id.name)
                new_heat_lines.append((0, 0, {
                    'heat_no_id': line.heat_no_id.id,
                    'qty': line.transfer_qty,
                }))
                total_qty += line.transfer_qty
                
        self.knockout_id.write({
            'heat_line_ids': new_heat_lines,
            'qty': total_qty,
            'actual_production': total_qty,
        })
        return True


class CastingKnockoutHeatwiseWizardLine(models.TransientModel):
    _name = 'casting.knockout.heatwise.wizard.line'
    _description = 'Knockout Heatwise Wizard Line'

    wizard_id = fields.Many2one('casting.knockout.heatwise.wizard', ondelete='cascade')
    heat_no_id = fields.Many2one('casting.melting.entry', string='Heat No', readonly=True)
    process_name = fields.Char(string='Stock In KNOCKOUT', default='POURING', readonly=True)
    metal_name = fields.Char(string='Metal Name', readonly=True)
    batch_stock = fields.Float(string='Batch Stock', readonly=True)
    transfer_qty = fields.Float(string='Transfer Qty')
