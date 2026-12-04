# -*- coding: utf-8 -*-
import base64
import io
from datetime import datetime

from PIL import Image, ImageOps

from odoo import fields, models, api
from odoo.exceptions import ValidationError

class CastingPatternHistoryCard(models.Model):
    _name = 'casting.pattern.history.card'
    _description = 'Tool / Pattern History Card'
    _order = 'year desc, name desc, id desc'

    tool_type = fields.Selection([
        ('pattern', 'Pattern'),
        ('core', 'Core Box')
    ], string='Tool Type', default='pattern', required=True)

    name = fields.Char(string='History Card No.', required=True, copy=False, readonly=True, default='New')
    format_no = fields.Char(string='Format No.', default='RMC/QA/F/01')
    year = fields.Char(string='Year / Period', default=lambda self: str(datetime.now().year), required=True)
    pattern_id = fields.Many2one('product.template', string='Pattern', domain="[('pattern_ok', '=', True)]")
    core_id = fields.Many2one('product.template', string='Core Box', domain="[('core_ok', '=', True)]")
    tool_name = fields.Char(string='Tool Name', compute='_compute_tool_name', store=True)

    partner_id = fields.Many2one('res.partner', string='Customer')
    item_name = fields.Char(string='Item Name')
    part_no = fields.Char(string='Casting Code')
    drawing_no = fields.Char(string='Drawing No.')
    cavity = fields.Integer(string='Cavity')
    asset_no = fields.Char(string='Asset No.')
    pattern_material = fields.Char(string='Pattern Material')
    pattern_life = fields.Integer(string='Life of the Pattern')
    location_id = fields.Many2one('stock.location', string='Location', domain="[('usage', '=', 'internal')]")
    inward_date = fields.Date(string='Pattern Inward Date')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)

    @api.depends('tool_type', 'pattern_id', 'core_id')
    def _compute_tool_name(self):
        for rec in self:
            if rec.tool_type == 'core' and rec.core_id:
                rec.tool_name = rec.core_id.name
            elif rec.pattern_id:
                rec.tool_name = rec.pattern_id.name
            else:
                rec.tool_name = ''

    @api.constrains('tool_type', 'pattern_id', 'core_id')
    def _check_tool_selection(self):
        for rec in self:
            if rec.tool_type == 'pattern' and not rec.pattern_id:
                raise ValidationError("Please select a Pattern for this Tool History Card.")
            elif rec.tool_type == 'core' and not rec.core_id:
                raise ValidationError("Please select a Core Box for this Tool History Card.")

    # Opening cumulative production from prior cards
    initial_cumulative_qty = fields.Float(string='Opening Cumulative Qty', default=0.0,
                                          help="Cumulative production quantity carried forward from previous years.")

    # Photos
    cope_photo = fields.Binary(string='Cope Pattern Photo')
    drag_photo = fields.Binary(string='Drag Pattern Photo')

    # Dynamic Pattern Master images checked for display on Tool History Card
    show_pattern_image_1 = fields.Boolean(compute='_compute_pattern_card_images')
    pattern_image_1_display = fields.Binary(string='Cope Pattern Image', compute='_compute_pattern_card_images')
    show_pattern_image_2 = fields.Boolean(compute='_compute_pattern_card_images')
    pattern_image_2_display = fields.Binary(string='Drag Pattern Image', compute='_compute_pattern_card_images')
    show_pattern_image_3 = fields.Boolean(compute='_compute_pattern_card_images')
    pattern_image_3_display = fields.Binary(string='Side / Other Image 1', compute='_compute_pattern_card_images')
    show_pattern_image_4 = fields.Boolean(compute='_compute_pattern_card_images')
    pattern_image_4_display = fields.Binary(string='Side / Other Image 2', compute='_compute_pattern_card_images')
    has_selected_pattern_images = fields.Boolean(compute='_compute_pattern_card_images')

    @api.model
    def _get_pattern_image_slots(self):
        """Return slot metadata (label, image field, checkbox field, card show field, card image field)."""
        return [
            ('Cope', 'pattern_image', 'pattern_image_show_in_card', 'show_pattern_image_1', 'pattern_image_1_display'),
            ('Drag', 'pattern_image_2', 'pattern_image_2_show_in_card', 'show_pattern_image_2', 'pattern_image_2_display'),
            ('Side / Other 1', 'pattern_image_3', 'pattern_image_3_show_in_card', 'show_pattern_image_3', 'pattern_image_3_display'),
            ('Side / Other 2', 'pattern_image_4', 'pattern_image_4_show_in_card', 'show_pattern_image_4', 'pattern_image_4_display'),
        ]

    @api.depends(
        'tool_type', 'pattern_id',
        'pattern_id.pattern_image', 'pattern_id.pattern_image_show_in_card',
        'pattern_id.pattern_image_2', 'pattern_id.pattern_image_2_show_in_card',
        'pattern_id.pattern_image_3', 'pattern_id.pattern_image_3_show_in_card',
        'pattern_id.pattern_image_4', 'pattern_id.pattern_image_4_show_in_card',
    )
    def _compute_pattern_card_images(self):
        slots = self._get_pattern_image_slots()
        for rec in self:
            p = rec.pattern_id if rec.tool_type == 'pattern' else False
            any_selected = False
            for _label, img_field, check_field, show_field, disp_field in slots:
                is_shown = bool(p and p[check_field] and p[img_field])
                setattr(rec, show_field, is_shown)
                setattr(rec, disp_field, p[img_field] if is_shown else False)
                if is_shown:
                    any_selected = True
            rec.has_selected_pattern_images = any_selected

    @api.model
    def get_report_image_b64(self, img_b64):
        """Rotate vertical images 90 degrees so they fit wide landscape report boxes."""
        if not img_b64:
            return img_b64
        try:
            raw = base64.b64decode(img_b64)
            with Image.open(io.BytesIO(raw)) as opened:
                orig_format = (opened.format or '').upper()
                img = ImageOps.exif_transpose(opened)
                rotated = img.height > img.width
                if rotated:
                    img = img.rotate(-90, expand=True)
                elif img is opened:
                    # Neither EXIF transpose nor rotation changed the image
                    return img_b64

                out = io.BytesIO()
                if orig_format == 'PNG' or img.mode in ('RGBA', 'LA', 'P'):
                    img.save(out, format='PNG')
                else:
                    if img.mode != 'RGB':
                        img = img.convert('RGB')
                    img.save(out, format='JPEG', quality=90)
                return base64.b64encode(out.getvalue())
        except Exception:
            return img_b64

    def get_selected_pattern_images(self):
        """Return checked Pattern Master images for QWeb report rendering."""
        self.ensure_one()
        if self.tool_type != 'pattern' or not self.pattern_id:
            return []
        selected = []
        for label, img_field, check_field, _show_field, _disp_field in self._get_pattern_image_slots():
            img = self.pattern_id[img_field]
            if self.pattern_id[check_field] and img:
                selected.append({'label': label, 'image': self.get_report_image_b64(img)})
        return selected

    # Line details
    line_ids = fields.One2many('casting.pattern.history.card.line', 'card_id', string='Monthly Records', copy=True)
    maintenance_line_ids = fields.One2many('casting.pattern.history.card.maintenance.line', 'card_id', string='Maintenance Records', copy=True)

    sign = fields.Char(string='Sign / Verified By')
    sign_user_id = fields.Many2one('res.users', string='Verified By (User)', default=lambda self: self.env.user)
    sign_date = fields.Date(string='Sign Date', default=fields.Date.context_today)
    maintenance_notes = fields.Text(
        string='Maintenance Policy / Notes',
        default="* Take Production Data Every Month.\n* Inspect Pattern Every 3 Month if any Problem found then do the rework, If Problem Not Reworkable Then Pattern/Tool Move To Scrap Area."
    )

    @api.model
    def default_get(self, fields_list):
        res = super(CastingPatternHistoryCard, self).default_get(fields_list)
        if 'line_ids' in fields_list and not res.get('line_ids'):
            months = [
                'April', 'May', 'June', 'July', 'August', 'September',
                'October', 'November', 'December', 'January', 'February', 'March'
            ]
            lines = [(0, 0, {
                'sequence': idx + 1,
                'month': m,
                'production_qty': 0.0,
                'cumulative_production': 0.0,
                'visual': 'ok',
            }) for idx, m in enumerate(months)]
            res['line_ids'] = lines
        if res.get('pattern_id') and res.get('tool_type', 'pattern') == 'pattern':
            pattern = self.env['product.template'].browse(res['pattern_id'])
            for key, val in self._get_pattern_autofill_vals(pattern).items():
                if key in fields_list and not res.get(key):
                    res[key] = val
        return res

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                seq = self.env['ir.sequence'].next_by_code('casting.pattern.history.card')
                vals['name'] = seq if seq else 'THC-%s-0001' % (vals.get('year') or fields.Date.today().year)
            if vals.get('tool_type', 'pattern') == 'pattern' and vals.get('pattern_id'):
                pattern = self.env['product.template'].browse(vals['pattern_id'])
                for key, val in self._get_pattern_autofill_vals(pattern).items():
                    if key not in vals and val:
                        vals[key] = val
        return super(CastingPatternHistoryCard, self).create(vals_list)

    @api.onchange('tool_type')
    def _onchange_tool_type(self):
        if self.tool_type == 'core':
            self.pattern_id = False
            self.maintenance_notes = (
                "* Take Production Data Every Month.\n"
                "* Inspect Core Box Every 3 Month if any Problem found then do the rework, "
                "If Problem Not Reworkable Then Core Box/Tool Move To Scrap Area."
            )
            if self.core_id:
                self._onchange_core_id()
        else:
            self.core_id = False
            self.maintenance_notes = (
                "* Take Production Data Every Month.\n"
                "* Inspect Pattern Every 3 Month if any Problem found then do the rework, "
                "If Problem Not Reworkable Then Pattern/Tool Move To Scrap Area."
            )
            if self.pattern_id:
                self._onchange_pattern_id()

    @api.model
    def _get_pattern_autofill_vals(self, pattern):
        """Return History Card field values derived from a Pattern Master record."""
        if not pattern:
            return {}
        casting = (
            pattern.methoding_line_ids[0].casting_id
            if (pattern.methoding_line_ids and pattern.methoding_line_ids[0].casting_id)
            else False
        )
        return {
            'partner_id': pattern.customer_ids[0].id if pattern.customer_ids else False,
            'item_name': pattern.pattern_item_name or (casting.name if casting else pattern.name),
            'part_no': pattern.pattern_casting_code or ((casting.code or casting.default_code) if casting else '') or '',
            'drawing_no': pattern.drawing_no or '',
            'cavity': pattern.cavity_per_mold,
            'pattern_material': pattern.pattern_material,
            'pattern_life': pattern.pattern_life,
            'location_id': pattern.pattern_location_id.id if pattern.pattern_location_id else False,
            'inward_date': pattern.inward_date,
        }

    @api.onchange('pattern_id')
    def _onchange_pattern_id(self):
        if self.pattern_id:
            for key, val in self._get_pattern_autofill_vals(self.pattern_id).items():
                setattr(self, key, val)
        elif self.tool_type == 'pattern':
            self.partner_id = False
            self.item_name = False
            self.part_no = False
            self.drawing_no = False
            self.cavity = 0
            self.pattern_material = False
            self.pattern_life = 0
            self.location_id = False
            self.inward_date = False

    @api.onchange('core_id')
    def _onchange_core_id(self):
        if self.core_id:
            c = self.core_id
            cust = False
            if c.casting_id and c.casting_id.customer_ids:
                cust = c.casting_id.customer_ids[0]
            elif c.casting_id and c.casting_id.pattern_id and c.casting_id.pattern_id.customer_ids:
                cust = c.casting_id.pattern_id.customer_ids[0]
            elif c.customer_ids:
                cust = c.customer_ids[0]
            if cust:
                self.partner_id = cust.id

            if c.casting_id:
                self.item_name = c.casting_id.name
                self.part_no = c.casting_id.default_code or getattr(c.casting_id, 'code', '') or c.drawing_no or ''
                self.drawing_no = c.drawing_no or c.casting_id.drawing_no or ''
            else:
                self.item_name = c.name
                self.part_no = c.drawing_no or ''
                self.drawing_no = c.drawing_no or ''

            self.cavity = int(c.no_of_cavity_per_box or 0)
            self.pattern_material = c.core_box_material or ''
            self.pattern_life = int(c.core_box_life or 0)
            self.location_id = (
                c.pattern_location_id.id if c.pattern_location_id
                else (c.casting_id.pattern_id.pattern_location_id.id if (c.casting_id and c.casting_id.pattern_id and c.casting_id.pattern_id.pattern_location_id) else False)
            )
            self.inward_date = (
                c.inward_date
                or (c.casting_id.pattern_id.inward_date if (c.casting_id and c.casting_id.pattern_id) else False)
            )


class CastingPatternHistoryCardLine(models.Model):
    _name = 'casting.pattern.history.card.line'
    _description = 'Tool History Card Monthly Production & Inspection Line'
    _order = 'card_id, sequence, id'

    card_id = fields.Many2one('casting.pattern.history.card', string='History Card', ondelete='cascade', required=True)
    sequence = fields.Integer(string='Sr.No.', default=1)
    month = fields.Char(string='Month', required=True)

    # Production Data
    production_qty = fields.Float(string='Production Qty', default=0.0)
    cumulative_production = fields.Float(
        string='Cumulativ production',
        compute='_compute_cumulative_production',
        store=True,
        readonly=False,
        default=0.0
    )
    prod_remarks = fields.Char(string='Remarks (Prod)')

    # Pattern Inspection Data
    od = fields.Char(string='OD')
    id_dim = fields.Char(string='ID')
    height = fields.Char(string='Height')
    length = fields.Char(string='Length')
    visual = fields.Char(string='Visual')
  
    insp_remarks = fields.Char(string='Remarks (Insp)')

    @api.depends('production_qty', 'card_id.initial_cumulative_qty', 'card_id.line_ids.production_qty')
    def _compute_cumulative_production(self):
        for card in self.mapped('card_id'):
            running_total = card.initial_cumulative_qty or 0.0
            lines = card.line_ids.sorted(key=lambda l: (l.sequence or 0, l.id or 0))
            for line in lines:
                running_total += (line.production_qty or 0.0)
                line.cumulative_production = running_total


class CastingPatternHistoryCardMaintenanceLine(models.Model):
    _name = 'casting.pattern.history.card.maintenance.line'
    _description = 'Tool History Card Maintenance Record Line'
    _order = 'date desc, id desc'

    card_id = fields.Many2one('casting.pattern.history.card', string='History Card', ondelete='cascade', required=True)
    date = fields.Date(string='Date', default=fields.Date.context_today, required=True)
    description = fields.Text(string='Problem / Maintenance Detail', required=True)
    action_taken = fields.Text(string='Action Taken / Rework Done')
    sign_user_id = fields.Many2one('res.users', string='Done / Verified By', default=lambda self: self.env.user)
    sign = fields.Char(string='Sign')
    remarks = fields.Char(string='Remarks')
