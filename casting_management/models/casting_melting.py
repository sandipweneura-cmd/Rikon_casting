# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.exceptions import UserError
from odoo.tools import float_compare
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

def _get_nearest_time_string_val(dt_val=None):
    if dt_val is None:
        dt_val = datetime.now()
    minute = 5 * round(dt_val.minute / 5)
    hour = dt_val.hour
    if minute == 60:
        minute = 0
        hour = (hour + 1) % 24
    hour_12 = hour % 12
    if hour_12 == 0:
        hour_12 = 12
    period = "AM" if hour < 12 else "PM"
    return f"{str(hour_12).zfill(2)}:{str(minute).zfill(2)} {period}"

class CastingMeltingEntry(models.Model):
    _name = 'casting.melting.entry'
    _description = 'Melting Entry'
    _order = 'date desc, id desc'

    name = fields.Char(string='Entry No', required=True, copy=False, readonly=True, index=True, default='New')
    date = fields.Date(string='Melting Date', default=fields.Date.context_today, required=True)
    furnace_id = fields.Many2one('casting.furnace', string='Furnace', required=True)
    shift_id = fields.Many2one('casting.shift', string='Shift', required=True)
    shift_short_code = fields.Char(related='shift_id.short_code', string='ShortCode', store=True, readonly=True)
    heat_no = fields.Char(string='Heat No', required=True)
    metal_grade_id = fields.Many2one('casting.metal.grade', string='Metal', required=True)
    melter_id = fields.Many2one(
        'hr.employee', string='Melter',
        domain="[('department_id.name', '=', 'Melting/Pouring')]",
        required=True
    )
    is_applied = fields.Boolean(string='Applied to Stock', default=False, copy=False, readonly=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('registered', 'Registered')
    ], string='Status', compute='_compute_state', store=True)

    @api.depends('is_applied')
    def _compute_state(self):
        for rec in self:
            rec.state = 'registered' if rec.is_applied else 'draft'

    pouring_ids = fields.One2many('casting.pouring.entry', 'heat_no_id', string='Pouring Entries')
    is_poured = fields.Boolean(string='Is Poured', compute='_compute_is_poured', store=True)

    @api.depends('pouring_ids.state')
    def _compute_is_poured(self):
        for rec in self:
            rec.is_poured = any(p.state == 'registered' for p in rec.pouring_ids)
            
    is_stock_sufficient = fields.Boolean(string='Is Stock Sufficient', compute='_compute_is_stock_sufficient')

    # Tab 1: Heat Property Details
    logsheet_no = fields.Char(string='LogsheetNo')
    start_time = fields.Selection(selection=_get_time_selection, string='Start Time')
    end_time = fields.Selection(selection=_get_time_selection, string='End Time')
    super_heat_time = fields.Selection(selection=_get_time_selection, string='Super Heat Time')
    time_duration = fields.Char(string='Time Duration', compute='_compute_time_duration', store=True)
    
    start_meter = fields.Float(string='Start Meter Reading')
    end_meter = fields.Float(string='End Meter Reading')
    meter_difference = fields.Float(string='Difference', compute='_compute_units', store=True)
    multiplication_factor = fields.Float(string='Multiplication Factor', default=1.0)
    unit_consumed = fields.Float(string='Unit Consumed', compute='_compute_units', store=True)

    melting_temp = fields.Float(string='Melting Temp (°C)')
    first_box_pouring_temp = fields.Float(string='First Box Pouring Temp (°C)')
    last_box_pouring_temp = fields.Float(string='Last Box Pouring Temp (°C)')

    # Lining Details
    new_lining = fields.Boolean(string='New Lining from this Heat')
    heats_after_lining = fields.Integer(string='No of heat after last lining', compute='_compute_heats_after_lining', store=True)
    life_of_lining = fields.Integer(string='Life of lining')

    # Tab 2: Consumption Details
    select_metal_charge_id = fields.Many2one('casting.charge.master', string='Select Metal Charge', domain="[('metal_grade_id', '=', metal_grade_id)]")
    total_charging_qty = fields.Float(string='Total Charging Qty (KG)')
    consumption_line_ids = fields.One2many('casting.melting.consumption.line', 'melting_id', string='Charging Material Consumption')
    tapping_line_ids = fields.One2many('casting.melting.tapping.line', 'melting_id', string='Tapping Details')
    diff_with_total = fields.Float(string='Diff with Total', compute='_compute_diff_with_total', store=True)
    melt_convert_to_rr = fields.Boolean(string='Melt Convert To RR')
    total_pour = fields.Float(string='Ttl Pour (Kg)', compute='_compute_pouring_totals')
    loss = fields.Float(string='Loss (Kg)', compute='_compute_pouring_totals')
    rr = fields.Float(string='RR', compute='_compute_pouring_totals')
    net_wt = fields.Float(string='Nt Wt. (Kg)', compute='_compute_pouring_totals')
    loss_percent = fields.Float(string='Loss %', compute='_compute_pouring_totals')
    sequence_display = fields.Char(string='Sr No', compute='_compute_sequence_display', store=True)
    total_pouring = fields.Float(string='Total Pouring', related='total_pour', readonly=True)
    lm_qty = fields.Float(string='LM Qty', related='total_charging_qty', readonly=True)
    ok_weight = fields.Float(string='OK Weight', related='net_wt', readonly=True)
    rej_weight = fields.Float(string='Rej. Wt.', compute='_compute_melting_summary_details')
    rej_percent = fields.Float(string='Rej. Per.', compute='_compute_melting_summary_details')
    unit_per_ton = fields.Float(string='Unit/Ton', compute='_compute_melting_summary_details')
    ingot_qty = fields.Float(string='Ingot Qty', default=0.0)
    back_to_furnace = fields.Float(string='Back To Furnace', default=0.0)
    yield_percent = fields.Float(string='Yield (%)', compute='_compute_melting_summary_details')

    # Tab 3: Ref Doc
    ref_doc = fields.Binary(string='Ref Doc')
    ref_doc_filename = fields.Char(string='Ref Doc Filename')



    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.heat_no} ({rec.name})" if rec.heat_no else rec.name

    @api.depends('date', 'name')
    def _compute_sequence_display(self):
        for idx, rec in enumerate(self):
            rec.sequence_display = str(idx + 1)

    @api.depends('total_charging_qty', 'unit_consumed', 'net_wt', 'total_pour', 'heat_no')
    def _compute_melting_summary_details(self):
        for rec in self:
            prod_entries = self.env['casting.production.entry'].search([
                ('heat_line_ids.heat_no_id', '=', rec.id)
            ])
            rej_wt = sum(prod_entries.mapped('rej_weight'))
            rec.rej_weight = rej_wt
            
            if rec.total_pour > 0:
                rec.rej_percent = (rej_wt / rec.total_pour) * 100.0
            else:
                rec.rej_percent = 0.0
                
            if rec.total_charging_qty > 0:
                rec.unit_per_ton = rec.unit_consumed / (rec.total_charging_qty / 1000.0)
            else:
                rec.unit_per_ton = 0.0
                
            if rec.total_charging_qty > 0:
                rec.yield_percent = (rec.net_wt / rec.total_charging_qty) * 100.0
            else:
                rec.yield_percent = 0.0

    @api.depends('start_time', 'end_time')
    def _compute_time_duration(self):
        for rec in self:
            if rec.start_time and rec.end_time:
                try:
                    t1 = _parse_datetime(rec.start_time)
                    t2 = _parse_datetime(rec.end_time)
                    if t1 and t2:
                        diff = t2 - t1
                        tot_sec = diff.total_seconds()
                        if tot_sec < 0:
                            tot_sec = 0
                        mins = int((tot_sec % 3600) // 60)
                        hrs = int(tot_sec // 3600)
                        rec.time_duration = f"{str(hrs).zfill(2)}:{str(mins).zfill(2)}"
                    else:
                        rec.time_duration = ""
                except Exception:
                    rec.time_duration = ""
            else:
                rec.time_duration = ""

    @api.depends('start_meter', 'end_meter', 'multiplication_factor')
    def _compute_units(self):
        for rec in self:
            rec.meter_difference = rec.end_meter - rec.start_meter
            rec.unit_consumed = rec.meter_difference * rec.multiplication_factor

    @api.depends('consumption_line_ids.consumption_qty', 'consumption_line_ids.avail_stock')
    def _compute_is_stock_sufficient(self):
        for rec in self:
            sufficient = True
            for line in rec.consumption_line_ids:
                if line.raw_material_id:
                    if line.avail_stock < line.consumption_qty:
                        sufficient = False
                        break
            rec.is_stock_sufficient = sufficient

    def _time_to_minutes(self, time_str):
        if not time_str:
            return 0
        try:
            dt = datetime.strptime(time_str.strip().upper(), '%I:%M %p')
            return dt.hour * 60 + dt.minute
        except ValueError:
            try:
                dt = datetime.strptime(time_str.strip(), '%H:%M')
                return dt.hour * 60 + dt.minute
            except ValueError:
                return 0

    def action_save_and_verify(self):
        self.ensure_one()
        insufficient_lines = []
        for line in self.consumption_line_ids:
            if line.raw_material_id:
                if line.avail_stock < line.consumption_qty:
                    insufficient_lines.append(line)
        
        if insufficient_lines:
            # Open verification wizard
            wizard_lines = []
            for line in self.consumption_line_ids:
                if line.raw_material_id:
                    product = line.raw_material_id.product_variant_id
                    qty_on_hand = line.avail_stock
                    wizard_lines.append((0, 0, {
                        'item_name': line.raw_material_id.name,
                        'item_code': product.default_code if product else '',
                        'available_stock': qty_on_hand,
                        'consumed_qty': line.consumption_qty,
                    }))
            wizard = self.env['casting.melting.verify.stock.wizard'].create({
                'melting_id': self.id,
                'line_ids': wizard_lines,
            })
            return {
                'name': 'Verify Stock',
                'type': 'ir.actions.act_window',
                'res_model': 'casting.melting.verify.stock.wizard',
                'view_mode': 'form',
                'res_id': wizard.id,
                'target': 'new',
            }
        
        # Check melting time duration limit warning
        if self.metal_grade_id and self.metal_grade_id.melting_time > 0:
            if self.start_time and self.end_time:
                t1 = _parse_datetime(self.start_time)
                t2 = _parse_datetime(self.end_time)
                if t1 and t2:
                    diff_seconds = (t2 - t1).total_seconds()
                    diff_minutes = int(diff_seconds // 60)
                    if diff_minutes > self.metal_grade_id.melting_time:
                        excess_minutes = diff_minutes - self.metal_grade_id.melting_time
                        wizard = self.env['casting.melting.heat.reason.wizard'].create({
                            'melting_id': self.id,
                            'start_time': self.start_time,
                            'end_time': self.end_time,
                            'allowed_melting_time': self.metal_grade_id.melting_time,
                            'time_duration': self.time_duration,
                            'time_difference': f"{excess_minutes} minutes",
                            'time_diff_minutes': excess_minutes,
                        })
                        return {
                            'name': 'Melting Time Warning',
                            'type': 'ir.actions.act_window',
                            'res_model': 'casting.melting.heat.reason.wizard',
                            'view_mode': 'form',
                            'res_id': wizard.id,
                            'target': 'new',
                        }

        self.write({'is_applied': True})
        self._adjust_material_stock()
        return True

    @api.depends('new_lining', 'date', 'furnace_id')
    def _compute_heats_after_lining(self):
        for rec in self:
            if not rec.furnace_id:
                rec.heats_after_lining = 0
                continue
            if rec.new_lining:
                rec.heats_after_lining = 1
            else:
                last_lining_entry = self.search([
                    ('furnace_id', '=', rec.furnace_id.id),
                    ('new_lining', '=', True),
                    ('date', '<=', rec.date),
                    ('id', '!=', rec.id or False)
                ], order='date desc, id desc', limit=1)
                if last_lining_entry:
                    count = self.search_count([
                        ('furnace_id', '=', rec.furnace_id.id),
                        ('date', '>=', last_lining_entry.date),
                        ('date', '<=', rec.date),
                        ('id', '!=', rec.id or False)
                    ])
                    rec.heats_after_lining = last_lining_entry.heats_after_lining + count
                else:
                    count = self.search_count([
                        ('furnace_id', '=', rec.furnace_id.id),
                        ('date', '<=', rec.date),
                        ('id', '!=', rec.id or False)
                    ])
                    rec.heats_after_lining = count + 1

    @api.onchange('end_time')
    def _onchange_end_time(self):
        if self.end_time:
            self.super_heat_time = self.end_time

    @api.onchange('furnace_id')
    def _onchange_furnace_id(self):
        if self.furnace_id:
            self.life_of_lining = self.furnace_id.life_of_lining

    @api.onchange('metal_grade_id')
    def _onchange_metal_grade_id(self):
        if self.metal_grade_id:
            default_charge = self.env['casting.charge.master'].search([
                ('metal_grade_id', '=', self.metal_grade_id.id),
                ('is_default', '=', True)
            ], limit=1)
            if default_charge:
                self.select_metal_charge_id = default_charge.id
            else:
                any_charge = self.env['casting.charge.master'].search([
                    ('metal_grade_id', '=', self.metal_grade_id.id)
                ], limit=1)
                self.select_metal_charge_id = any_charge.id if any_charge else False
        else:
            self.select_metal_charge_id = False

    @api.onchange('select_metal_charge_id')
    def _onchange_select_metal_charge_id(self):
        if self.select_metal_charge_id:
            lines = []
            total_ratio = sum(line.usage_qty for line in self.select_metal_charge_id.charging_line_ids if not line.exclude_consumption)
            # Add charging materials
            for line in self.select_metal_charge_id.charging_line_ids:
                is_metal = not line.exclude_consumption
                consumption = 0.0
                if is_metal and total_ratio > 0.0:
                    consumption = self.total_charging_qty * (line.usage_qty / total_ratio)
                
                lines.append((0, 0, {
                    'raw_material_id': line.product_id.id,
                    'ratio': line.usage_qty,
                    'is_metal_charge': is_metal,
                    'consumption_qty': consumption,
                }))
            self.consumption_line_ids = [(5, 0, 0)] + lines
        else:
            self.consumption_line_ids = [(5, 0, 0)]

    @api.onchange('consumption_line_ids')
    def _onchange_consumption_line_ids(self):
        metal_charge_lines = [l for l in self.consumption_line_ids if l.is_metal_charge]
        self.total_charging_qty = sum(l.consumption_qty for l in metal_charge_lines)

    @api.onchange('total_charging_qty')
    def _onchange_total_charging_qty(self):
        metal_charge_lines = [l for l in self.consumption_line_ids if l.is_metal_charge]
        current_sum = sum(l.consumption_qty for l in metal_charge_lines)
        if float_compare(self.total_charging_qty, current_sum, precision_digits=4) == 0:
            return
        total_ratio = sum(l.ratio for l in metal_charge_lines)
        for line in self.consumption_line_ids:
            if line.is_metal_charge and total_ratio > 0.0:
                line.consumption_qty = self.total_charging_qty * (line.ratio / total_ratio)
            else:
                line.consumption_qty = 0.0

    @api.depends('total_charging_qty', 'consumption_line_ids.consumption_qty', 'consumption_line_ids.is_metal_charge')
    def _compute_diff_with_total(self):
        for rec in self:
            metal_charge_sum = sum(line.consumption_qty for line in rec.consumption_line_ids if line.is_metal_charge)
            rec.diff_with_total = rec.total_charging_qty - metal_charge_sum

    @api.depends('melt_convert_to_rr', 'total_charging_qty')
    def _compute_pouring_totals(self):
        for rec in self:
            if rec.melt_convert_to_rr:
                rec.total_pour = rec.total_charging_qty
                rec.loss = 0.0
                rec.rr = rec.total_charging_qty
                rec.net_wt = 0.0
                rec.loss_percent = 0.0
            else:
                pouring = self.env['casting.pouring.entry'].search([('heat_no_id', '=', rec.id)], limit=1)
                if pouring:
                    rec.total_pour = pouring.total_pour
                    rec.loss = pouring.loss
                    rec.rr = pouring.rr
                    rec.net_wt = pouring.net_wt
                    rec.loss_percent = pouring.loss_percent
                else:
                    rec.total_pour = 0.0
                    rec.loss = 0.0
                    rec.rr = 0.0
                    rec.net_wt = 0.0
                    rec.loss_percent = 0.0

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
                    SELECT name FROM casting_melting_entry 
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
        records = super(CastingMeltingEntry, self).create(vals_list)
        for rec in records:
            if rec.is_applied:
                rec._adjust_material_stock()
        
        # Update furnace lines
        dates = records.mapped('date')
        if dates:
            records._update_furnace_power_units(dates)
            
        return records

    def write(self, vals):
        old_lines_map = {}
        for rec in self:
            if rec.is_applied:
                old_lines_map[rec.id] = [{
                    'product_variant_id': l.raw_material_id.product_variant_id,
                    'consumption_qty': l.consumption_qty,
                    'lot_id': l.lot_id.id if l.lot_id else False
                } for l in rec.consumption_line_ids]
            
        dates_before = self.mapped('date')
        res = super(CastingMeltingEntry, self).write(vals)
        
        for rec in self:
            if rec.is_applied:
                old_lines = old_lines_map.get(rec.id, [])
                rec._adjust_material_stock(old_lines_data=old_lines)
            
        # Update furnace lines if date or meter readings changed
        if any(f in vals for f in ['date', 'start_meter', 'end_meter', 'multiplication_factor']):
            dates_after = self.mapped('date')
            all_dates = list(set(dates_before + dates_after))
            self._update_furnace_power_units(all_dates)
            
        return res

    def unlink(self):
        dates = self.mapped('date')
        for rec in self:
            if rec.is_applied:
                old_lines = [{
                    'product_variant_id': l.raw_material_id.product_variant_id,
                    'consumption_qty': l.consumption_qty,
                    'lot_id': l.lot_id.id if l.lot_id else False
                } for l in rec.consumption_line_ids]
                rec._adjust_material_stock(old_lines_data=old_lines, revert_all=True)
        res = super(CastingMeltingEntry, self).unlink()
        
        if dates:
            self._update_furnace_power_units(dates)
            
        return res

    def _update_furnace_power_units(self, dates):
        if not dates:
            return
        # Find all furnace lines for these dates
        furnace_lines = self.env['casting.power.consumption.furnace.line'].search([
            ('date', 'in', list(set(dates)))
        ])
        for line in furnace_lines:
            melting_entries = self.env['casting.melting.entry'].search([
                ('date', '=', line.date)
            ])
            total_diff = sum(entry.meter_difference for entry in melting_entries)
            line.write({
                'start_unit_kwh': 0.0,
                'end_unit_kwh': total_diff,
            })

    def _adjust_material_stock(self, old_lines_data=None, revert_all=False):
        self.ensure_one()
        warehouse = self.env['stock.warehouse'].search([('company_id', '=', self.env.company.id)], limit=1)
        location = warehouse.lot_stock_id
        if not location:
            location = self.env['stock.location'].search([
                ('usage', '=', 'internal'),
                ('company_id', '=', self.env.company.id)
            ], limit=1)
        if not location:
            location = self.env['stock.location'].search([('usage', '=', 'internal')], limit=1)
        if not location:
            return

        # 1. Revert old consumption
        if old_lines_data:
            for old_line in old_lines_data:
                prod_variant = old_line['product_variant_id']
                old_qty = old_line['consumption_qty']
                old_lot_id = old_line['lot_id']
                if prod_variant and old_qty > 0.0:
                    if not prod_variant.is_storable:
                        continue
                    quant = self.env['stock.quant'].search([
                        ('product_id', '=', prod_variant.id),
                        ('location_id', '=', location.id),
                        ('lot_id', '=', old_lot_id)
                    ], limit=1)
                    if quant:
                        quant.write({'quantity': quant.quantity + old_qty})
                    else:
                        self.env['stock.quant'].create({
                            'product_id': prod_variant.id,
                            'location_id': location.id,
                            'lot_id': old_lot_id,
                            'quantity': old_qty
                        })

        # 2. Apply new consumption (unless reverting all)
        if not revert_all:
            for line in self.consumption_line_ids:
                if line.raw_material_id and line.consumption_qty > 0.0:
                    prod_variant = line.raw_material_id.product_variant_id
                    if not prod_variant or not prod_variant.is_storable:
                        continue
                    quant = self.env['stock.quant'].search([
                        ('product_id', '=', prod_variant.id),
                        ('location_id', '=', location.id),
                        ('lot_id', '=', line.lot_id.id if line.lot_id else False)
                    ], limit=1)
                    if quant:
                        quant.write({'quantity': quant.quantity - line.consumption_qty})
                    else:
                        self.env['stock.quant'].create({
                            'product_id': prod_variant.id,
                            'location_id': location.id,
                            'lot_id': line.lot_id.id if line.lot_id else False,
                            'quantity': -line.consumption_qty
                        })

    def action_fetch_previous(self):
        self.ensure_one()
        prev = self.search([('id', '!=', self.id or False)], order='date desc, id desc', limit=1)
        if prev:
            self.furnace_id = prev.furnace_id
            self.shift_id = prev.shift_id
            self.metal_grade_id = prev.metal_grade_id
            self.melter_id = prev.melter_id
            self.logsheet_no = prev.logsheet_no
            self.start_meter = prev.end_meter
            self.multiplication_factor = prev.multiplication_factor
            self.select_metal_charge_id = prev.select_metal_charge_id
            self.total_charging_qty = prev.total_charging_qty
            
            lines = []
            for line in prev.consumption_line_ids:
                lines.append((0, 0, {
                    'raw_material_id': line.raw_material_id.id,
                    'ratio': line.ratio,
                    'consumption_qty': line.consumption_qty,
                    'is_metal_charge': line.is_metal_charge,
                }))
            self.consumption_line_ids = [(5, 0, 0)] + lines

    def action_register(self):
        self.ensure_one()
        return True

    def action_tapping_detail(self):
        self.ensure_one()
        # Create a new wizard
        wizard = self.env['casting.melting.tapping.wizard'].create({
            'melting_id': self.id,
            'tap_seq': f"Tap{len(self.tapping_line_ids) + 1}",
            'tapping_time': self.end_time or _get_nearest_time_string_val(),
            'start_temp': self.first_box_pouring_temp,
            'end_temp': self.last_box_pouring_temp,
        })
        # Copy existing lines to the wizard
        for line in self.tapping_line_ids:
            self.env['casting.melting.tapping.wizard.line'].create({
                'wizard_id': wizard.id,
                'tap_seq': line.tap_seq,
                'ladle_id': line.ladle_id.id,
                'start_temp': line.start_temp,
                'end_temp': line.end_temp,
                'tapping_time': line.tapping_time,
                'firing_time': line.firing_time,
                'hanging_sec': line.hanging_sec,
                'new_lining': line.new_lining,
                'tappings_after_lining': line.tappings_after_lining,
                'life_of_lining': line.life_of_lining,
            })
        return {
            'name': 'Tapping Details',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.melting.tapping.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'target': 'new',
        }


class CastingMeltingConsumptionLine(models.Model):
    _name = 'casting.melting.consumption.line'
    _description = 'Melting Consumption Line'

    melting_id = fields.Many2one('casting.melting.entry', ondelete='cascade')
    raw_material_id = fields.Many2one('product.template', string='Item Name', required=True)
    ratio = fields.Float(string='Ratio')
    consumption_qty = fields.Float(string='Consumption Qty')
    lot_id = fields.Many2one('stock.lot', string='Lot/Batch')
    avail_stock = fields.Float(string='Stock', compute='_compute_avail_stock')
    is_metal_charge = fields.Boolean(string='Is Metal Charge', default=True)

    @api.depends('raw_material_id', 'lot_id')
    def _compute_avail_stock(self):
        for line in self:
            if line.raw_material_id:
                product = line.raw_material_id.product_variant_id
                if line.lot_id and product:
                    quants = self.env['stock.quant'].search([
                        ('product_id', '=', product.id),
                        ('lot_id', '=', line.lot_id.id),
                        ('location_id.usage', '=', 'internal')
                    ])
                    line.avail_stock = sum(q.quantity for q in quants)
                else:
                    line.avail_stock = line.raw_material_id.qty_available
            else:
                line.avail_stock = 0.0

    @api.onchange('ratio')
    def _onchange_ratio(self):
        if self.melting_id:
            self.melting_id._onchange_total_charging_qty()

    def action_open_lot_wizard(self):
        self.ensure_one()
        wizard = self.env['casting.melting.consumption.lot.wizard'].create({
            'line_id': self.id,
            'lot_id': self.lot_id.id if self.lot_id else False,
        })
        return {
            'name': 'Select Lot/Batch Number',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.melting.consumption.lot.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'target': 'new',
        }



class ProductTemplate(models.Model):
    _inherit = 'product.template'

    charging_ok = fields.Boolean(string='Charging Product')


class CastingMeltingTappingLine(models.Model):
    _name = 'casting.melting.tapping.line'
    _description = 'Melting Tapping Line'
    _order = 'id'

    melting_id = fields.Many2one('casting.melting.entry', ondelete='cascade')
    date = fields.Date(related='melting_id.date', store=True)
    tap_seq = fields.Char(string='Tap Seq.')
    ladle_id = fields.Many2one('casting.ladle.master', string='Ladle')
    start_temp = fields.Float(string='Start Temp')
    end_temp = fields.Float(string='End Temp')
    tapping_time = fields.Selection(selection=_get_time_selection, string='Tapping Time')
    firing_time = fields.Float(string='Firing Time (min)')
    hanging_sec = fields.Float(string='Hanging Sec')
    new_lining = fields.Boolean(string='New Lining')
    tappings_after_lining = fields.Integer(string='Tappings After Lining')
    life_of_lining = fields.Integer(string='Life of Lining')


class CastingMeltingTappingWizard(models.TransientModel):
    _name = 'casting.melting.tapping.wizard'
    _description = 'Melting Tapping Wizard'

    melting_id = fields.Many2one('casting.melting.entry', string='Melting Entry')
    tap_seq = fields.Char(string='Tap Seq.', required=True)
    ladle_id = fields.Many2one('casting.ladle.master', string='Ladle')
    start_temp = fields.Float(string='Start Temperature')
    end_temp = fields.Float(string='End Temperature')
    tapping_time = fields.Selection(selection=_get_time_selection, string='Tapping Time', default=lambda self: _get_nearest_time_string_val())
    firing_time = fields.Float(string='Firing Time (min)')
    hanging_sec = fields.Float(string='Hanging Sec')
    new_lining = fields.Boolean(string='New Lining from this Tapping')
    no_of_tapping_after_last_lining = fields.Integer(string='No of Tapping after last lining', compute='_compute_lining_details', store=True, readonly=False)
    life_of_lining = fields.Integer(string='Life of lining', compute='_compute_lining_details', store=True, readonly=False)
    line_ids = fields.One2many('casting.melting.tapping.wizard.line', 'wizard_id', string='Tapping Lines')

    @api.depends('ladle_id', 'new_lining')
    def _compute_lining_details(self):
        for wizard in self:
            if not wizard.ladle_id:
                wizard.no_of_tapping_after_last_lining = 0
                wizard.life_of_lining = 0
                continue
            
            wizard.life_of_lining = wizard.ladle_id.life_of_lining
            
            if wizard.new_lining:
                wizard.no_of_tapping_after_last_lining = 1
            else:
                last_lining_line = self.env['casting.melting.tapping.line'].search([
                    ('ladle_id', '=', wizard.ladle_id.id),
                    ('new_lining', '=', True)
                ], order='date desc, id desc', limit=1)
                
                if last_lining_line:
                    db_count = self.env['casting.melting.tapping.line'].search_count([
                        ('ladle_id', '=', wizard.ladle_id.id),
                        ('date', '>=', last_lining_line.date),
                        ('id', '!=', last_lining_line.id)
                    ])
                    wizard.no_of_tapping_after_last_lining = last_lining_line.tappings_after_lining + db_count
                else:
                    db_count = self.env['casting.melting.tapping.line'].search_count([
                        ('ladle_id', '=', wizard.ladle_id.id)
                    ])
                    wizard.no_of_tapping_after_last_lining = db_count + 1
                    
                # Add count from the wizard's unsaved lines for this ladle
                wizard_count = len([l for l in wizard.line_ids if l.ladle_id.id == wizard.ladle_id.id])
                wizard.no_of_tapping_after_last_lining += wizard_count

    def action_add_line(self):
        self.ensure_one()
        if self.melting_id.first_box_pouring_temp > 0 or self.melting_id.last_box_pouring_temp > 0:
            low_bound = min(self.melting_id.first_box_pouring_temp, self.melting_id.last_box_pouring_temp)
            high_bound = max(self.melting_id.first_box_pouring_temp, self.melting_id.last_box_pouring_temp)
            if self.end_temp < low_bound or self.end_temp > high_bound:
                raise UserError(_("End Temperature must be between %s and %s!") % (low_bound, high_bound))
            
        self.env['casting.melting.tapping.wizard.line'].create({
            'wizard_id': self.id,
            'tap_seq': self.tap_seq,
            'ladle_id': self.ladle_id.id if self.ladle_id else False,
            'start_temp': self.start_temp,
            'end_temp': self.end_temp,
            'tapping_time': self.tapping_time,
            'firing_time': self.firing_time,
            'hanging_sec': self.hanging_sec,
            'new_lining': self.new_lining,
            'tappings_after_lining': self.no_of_tapping_after_last_lining,
            'life_of_lining': self.life_of_lining,
        })
        
        existing_seqs = [int(l.tap_seq.replace('Tap', '')) for l in self.line_ids if l.tap_seq and l.tap_seq.startswith('Tap') and l.tap_seq.replace('Tap', '').isdigit()]
        next_seq_num = max(existing_seqs) + 1 if existing_seqs else len(self.line_ids) + 1
        
        self.write({
            'tap_seq': f"Tap{next_seq_num}",
            'ladle_id': False,
            'start_temp': self.melting_id.first_box_pouring_temp,
            'end_temp': self.melting_id.last_box_pouring_temp,
            'tapping_time': self.melting_id.end_time or _get_nearest_time_string_val(),
            'firing_time': 0.0,
            'hanging_sec': 0.0,
            'new_lining': False,
        })
        
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'casting.melting.tapping.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def action_save(self):
        self.ensure_one()
        self.melting_id.tapping_line_ids.unlink()
        
        lines = []
        for line in self.line_ids:
            lines.append((0, 0, {
                'melting_id': self.melting_id.id,
                'tap_seq': line.tap_seq,
                'ladle_id': line.ladle_id.id if line.ladle_id else False,
                'start_temp': line.start_temp,
                'end_temp': line.end_temp,
                'tapping_time': line.tapping_time,
                'firing_time': line.firing_time,
                'hanging_sec': line.hanging_sec,
                'new_lining': line.new_lining,
                'tappings_after_lining': line.tappings_after_lining,
                'life_of_lining': line.life_of_lining,
            }))
            
        first_box_pouring_temp = 0.0
        last_box_pouring_temp = 0.0
        if self.line_ids:
            first_box_pouring_temp = self.line_ids[0].start_temp
            last_box_pouring_temp = self.line_ids[-1].end_temp
            
        self.melting_id.write({
            'tapping_line_ids': lines,
            'first_box_pouring_temp': first_box_pouring_temp,
            'last_box_pouring_temp': last_box_pouring_temp,
        })
        return {'type': 'ir.actions.act_window_close'}


class CastingMeltingTappingWizardLine(models.TransientModel):
    _name = 'casting.melting.tapping.wizard.line'
    _description = 'Melting Tapping Wizard Line'

    wizard_id = fields.Many2one('casting.melting.tapping.wizard', ondelete='cascade')
    tap_seq = fields.Char(string='Tap Seq.')
    ladle_id = fields.Many2one('casting.ladle.master', string='Ladle')
    start_temp = fields.Float(string='Start Temp')
    end_temp = fields.Float(string='End Temp')
    tapping_time = fields.Selection(selection=_get_time_selection, string='Tapping Time')
    firing_time = fields.Float(string='Firing Time (min)')
    hanging_sec = fields.Float(string='Hanging Sec')
    new_lining = fields.Boolean(string='New Lining')
    tappings_after_lining = fields.Integer(string='Tappings After Lining')
    life_of_lining = fields.Integer(string='Life of Lining')

    def action_delete_line(self):
        self.ensure_one()
        wizard = self.wizard_id
        self.unlink()
        
        # Re-sequence remaining lines
        for i, line in enumerate(wizard.line_ids.sorted(key=lambda l: l.id)):
            line.tap_seq = f"Tap{i+1}"
            
        # Update the next tap_seq in the wizard
        wizard.tap_seq = f"Tap{len(wizard.line_ids) + 1}"
        
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'casting.melting.tapping.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'target': 'new',
        }


class CastingMeltingVerifyStockWizard(models.TransientModel):
    _name = 'casting.melting.verify.stock.wizard'
    _description = 'Melting Verify Stock Wizard'

    melting_id = fields.Many2one('casting.melting.entry', string='Melting Entry', readonly=True)
    line_ids = fields.One2many('casting.melting.verify.stock.wizard.line', 'wizard_id', string='Stock Lines')


class CastingMeltingVerifyStockWizardLine(models.TransientModel):
    _name = 'casting.melting.verify.stock.wizard.line'
    _description = 'Melting Verify Stock Wizard Line'

    wizard_id = fields.Many2one('casting.melting.verify.stock.wizard', ondelete='cascade')
    item_name = fields.Char(string='Item Name', readonly=True)
    item_code = fields.Char(string='Item Code', readonly=True)
    available_stock = fields.Float(string='Available Stock', readonly=True)
    consumed_qty = fields.Float(string='Consumed Qty', readonly=True)


class CastingMeltingHeatReasonWizard(models.TransientModel):
    _name = 'casting.melting.heat.reason.wizard'
    _description = 'Melting Heat Reason Wizard'

    melting_id = fields.Many2one('casting.melting.entry', string='Melting Entry', readonly=True)
    start_time = fields.Selection(selection=_get_time_selection, string='Start Time', readonly=True)
    end_time = fields.Selection(selection=_get_time_selection, string='End Time', readonly=True)
    allowed_melting_time = fields.Integer(string='Allowed Melting Time (min)', readonly=True)
    time_duration = fields.Char(string='Time Duration', readonly=True)
    time_difference = fields.Char(string='Excess Time', readonly=True)
    time_diff_minutes = fields.Integer(string='Excess Time (min)', readonly=True)
    reason = fields.Text(string='Reason')

    def action_confirm(self):
        self.ensure_one()
        if not self.reason:
            raise UserError(_("Please provide a reason."))

        melting = self.melting_id
        date = melting.date
        month = str(date.month)
        year = str(date.year)

        # Search for existing heat reason production entry
        parent = self.env['casting.production.entry'].search([
            ('stage', '=', 'heat_reason'),
            ('heat_reason_month', '=', month),
            ('heat_reason_year', '=', year)
        ], limit=1)

        if not parent:
            parent = self.env['casting.production.entry'].create({
                'stage': 'heat_reason',
                'heat_reason_month': month,
                'heat_reason_year': year,
                'date': date,
            })

        # Create heat reason line
        self.env['casting.production.heat.reason.line'].create({
            'production_id': parent.id,
            'date': date,
            'total_heat': self.time_diff_minutes,
            'reason': self.reason
        })

        # Register the melting entry
        melting.write({'is_applied': True})
        melting._adjust_material_stock()
        return {'type': 'ir.actions.act_window_close'}

