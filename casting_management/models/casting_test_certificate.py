# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.exceptions import UserError

class CastingTestCertificate(models.Model):
    _name = 'casting.test.certificate'
    _description = 'Material Test Certificate (EN 10204 3.1)'
    _order = 'date desc, id desc'

    name = fields.Char(string='Certificate No', required=True, copy=False, readonly=True, index=True, default='New')
    date = fields.Date(string='Certificate Date', default=fields.Date.context_today, required=True)
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)
    partner_id = fields.Many2one('res.partner', string='Customer Name', required=True)
    sale_order_id = fields.Many2one('sale.order', string='Customer PO / Order', domain="[('partner_id', '=', partner_id)]")
    invoice_no = fields.Char(string='Invoice / Gatepass No')
    invoice_date = fields.Date(string='Invoice Date', default=fields.Date.context_today)
    heat_no_id = fields.Many2one('casting.melting.entry', string='Heat No', required=True)
    metal_grade_id = fields.Many2one('casting.metal.grade', string='Metal Grade', related='heat_no_id.metal_grade_id', store=True, readonly=True)
    grade_standard = fields.Char(string='Grade Standard', related='metal_grade_id.grade_standard', store=True, readonly=False)
    pattern_id = fields.Many2one('product.template', string='Part Name / Pattern', domain="[('pattern_ok', '=', True)]")
    drawing_no = fields.Char(string='Drawing No', related='pattern_id.drawing_no', store=True, readonly=False)
    
    dispatch_qty_pcs = fields.Integer(string='Dispatch Qty (Pcs)', default=1)
    dispatch_wt_kg = fields.Float(string='Dispatch Wt (KG)', default=0.0)
    dispatch_line_ids = fields.One2many('casting.test.certificate.dispatch.line', 'certificate_id', string='Dispatch Details')
    total_dispatch_qty = fields.Integer(string='Total Qty', compute='_compute_total_dispatch_qty', store=True)

    # Mechanical Properties
    tensile_strength = fields.Float(string='Tensile Strength (N/mm²)')
    yield_strength = fields.Float(string='Yield Strength (N/mm²)')
    elongation = fields.Float(string='Elongation (%)')
    hardness_bhn = fields.Float(string='Hardness (BHN)')
    
    # Microstructure & NDT
    nodularity_percent = fields.Float(string='Nodularity (%)')
    pearlite_percent = fields.Float(string='Pearlite (%)')
    ferrite_percent = fields.Float(string='Ferrite (%)')
    graphite_type = fields.Char(string='Graphite Type / Flake Size', default='Type A, Size 4-5')
    ndt_status = fields.Selection([
        ('pass', 'PASS (Radiography / UT / MPI)'),
        ('na', 'N/A')
    ], string='NDT Status', default='pass')
    
    compliance_status = fields.Selection([
        ('pass', 'CONFORMS TO SPECIFICATION'),
        ('fail', 'OUT OF SPECIFICATION')
    ], string='Compliance Status', compute='_compute_compliance_status', store=True)
    
    chemical_line_ids = fields.One2many('casting.test.certificate.chemical.line', 'certificate_id', string='Chemical Analysis')
    
    state = fields.Selection([
        ('draft', 'Draft'),
        ('approved', 'Approved / Certified')
    ], string='Status', default='draft')
    
    remark = fields.Text(string='QC Remarks / Notes')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name') or vals.get('name') == 'New':
                seq = self.env['ir.sequence'].next_by_code('casting.test.certificate')
                if not seq:
                    prefix = fields.Date.context_today(self).strftime('%Y%m%d')
                    seq = f"TC/{prefix}/001"
                vals['name'] = seq
        return super().create(vals_list)

    @api.depends('chemical_line_ids.is_out_of_range')
    def _compute_compliance_status(self):
        for rec in self:
            if any(line.is_out_of_range for line in rec.chemical_line_ids):
                rec.compliance_status = 'fail'
            else:
                rec.compliance_status = 'pass'

    @api.onchange('heat_no_id')
    def _onchange_heat_no_id(self):
        if self.heat_no_id:
            self.action_fetch_heat_data()

    @api.onchange('sale_order_id', 'pattern_id')
    def _onchange_sale_order_or_heat(self):
        if self.sale_order_id and self.sale_order_id.order_line:
            d_lines = []
            for line in self.sale_order_id.order_line:
                if getattr(line, 'display_type', False):
                    continue
                p_name = line.product_id.display_name or line.name or "Casting Item"
                dwg = getattr(line.product_id, 'drawing_no', '') or self.drawing_no or ''
                h_no = self.heat_no_id.heat_no if self.heat_no_id else ''
                qty = int(line.qty_delivered or line.product_uom_qty or 1)
                d_lines.append((0, 0, {
                    'item_description': p_name,
                    'heat_no': h_no,
                    'drawing_no': dwg,
                    'qty': qty
                }))
            if d_lines:
                self.dispatch_line_ids = [(5, 0, 0)] + d_lines
        elif self.pattern_id or self.heat_no_id:
            if not self.dispatch_line_ids:
                p_name = self.pattern_id.name if self.pattern_id else "Casting Item"
                h_no = self.heat_no_id.heat_no if self.heat_no_id else ''
                dwg = self.drawing_no or ''
                qty = self.dispatch_qty_pcs or 1
                self.dispatch_line_ids = [(5, 0, 0), (0, 0, {
                    'item_description': p_name,
                    'heat_no': h_no,
                    'drawing_no': dwg,
                    'qty': qty
                })]

    def action_fetch_heat_data(self):
        self.ensure_one()
        if not self.heat_no_id:
            raise UserError(_("Please select a Heat No before fetching quality data."))

        heat = self.heat_no_id
        prod_entries = self.env['casting.production.entry'].search([
            '|', ('heat_no_id', '=', heat.id), ('heat_line_ids.heat_no_id', '=', heat.id)
        ])

        lines = []
        pattern_found = False

        # Values for mechanical & micro properties
        tensile = 0.0
        yield_str = 0.0
        elong = 0.0
        hardness = 0.0

        nodularity = 0.0
        pearlite = 0.0
        ferrite = 0.0

        for prod in prod_entries:
            if not pattern_found and getattr(prod, 'pattern_id', False):
                self.pattern_id = prod.pattern_id.id
                pattern_found = True

            # Chemical Analysis: check 1st, 2nd, 3rd reading lines
            if not lines:
                chem_lines = prod.chemical_reading_1_ids or prod.chemical_reading_2_ids or prod.chemical_reading_3_ids
                for c in chem_lines:
                    lines.append((0, 0, {
                        'certificate_id': self.id,
                        'element_name': c.element_name,
                        'min_val': c.min_val,
                        'max_val': c.max_val,
                        'achieved_val': c.achieved_val,
                    }))

            # Mechanical Properties: check reading 1, 2, and 3
            for mech_lines in (prod.mechanical_reading_1_ids, prod.mechanical_reading_2_ids, prod.mechanical_reading_3_ids):
                for m in mech_lines:
                    name_clean = (m.element_name or '').upper().strip()
                    val = m.achieved_val or 0.0
                    if val:
                        if 'TENSILE' in name_clean or 'UTS' in name_clean:
                            tensile = val
                        elif 'YIELD' in name_clean:
                            yield_str = val
                        elif 'ELONG' in name_clean or 'ELONGATION' in name_clean:
                            elong = val
                        elif 'HARDNESS' in name_clean or 'BHN' in name_clean:
                            hardness = val

            # Microstructure Properties: check reading 1, 2, and 3
            for micro_lines in (prod.micro_reading_1_ids, prod.micro_reading_2_ids, prod.micro_reading_3_ids):
                for mic in micro_lines:
                    name_clean = (mic.element_name or '').upper().strip()
                    val = mic.achieved_val or 0.0
                    if val:
                        if 'NODUL' in name_clean or 'NODULARITY' in name_clean:
                            nodularity = val
                        elif 'PEARL' in name_clean or 'PEARLITE' in name_clean:
                            pearlite = val
                        elif 'FERR' in name_clean or 'FERRITE' in name_clean:
                            ferrite = val

        # Fallback for Chemical lines from metal grade if no chemical reading lines found in production
        if not lines and self.metal_grade_id:
            for g_line in getattr(self.metal_grade_id, 'chemical_line_ids', []):
                lines.append((0, 0, {
                    'certificate_id': self.id,
                    'element_name': g_line.element_name,
                    'min_val': g_line.min_val,
                    'max_val': g_line.max_val,
                    'achieved_val': g_line.tc_min_val or g_line.min_val or 0.0,
                }))

        # Fallback for Mechanical properties from metal grade if missing
        if self.metal_grade_id:
            for m_line in getattr(self.metal_grade_id, 'mechanical_line_ids', []):
                name_clean = (m_line.element_name or '').upper().strip()
                val = m_line.tc_min_val or m_line.min_val or 0.0
                if not tensile and ('TENSILE' in name_clean or 'UTS' in name_clean):
                    tensile = val
                elif not yield_str and 'YIELD' in name_clean:
                    yield_str = val
                elif not elong and ('ELONG' in name_clean or 'ELONGATION' in name_clean):
                    elong = val
                elif not hardness and ('HARDNESS' in name_clean or 'BHN' in name_clean):
                    hardness = val

            # Fallback for Micro properties from metal grade if missing
            for mic_line in getattr(self.metal_grade_id, 'microstructure_line_ids', []):
                name_clean = (mic_line.element_name or '').upper().strip()
                val = mic_line.tc_min_val or mic_line.min_val or 0.0
                if not nodularity and ('NODUL' in name_clean or 'NODULARITY' in name_clean):
                    nodularity = val
                elif not pearlite and ('PEARL' in name_clean or 'PEARLITE' in name_clean):
                    pearlite = val
                elif not ferrite and ('FERR' in name_clean or 'FERRITE' in name_clean):
                    ferrite = val

        # Assign mechanical and micro fields
        self.tensile_strength = tensile
        self.yield_strength = yield_str
        self.elongation = elong
        self.hardness_bhn = hardness

        self.nodularity_percent = nodularity
        self.pearlite_percent = pearlite
        self.ferrite_percent = ferrite

        # Assign chemical lines (clears existing lines and adds new ones)
        self.chemical_line_ids = [(5, 0, 0)] + lines

        if not self.dispatch_line_ids:
            self._onchange_sale_order_or_heat()

        return True

    @api.depends('dispatch_line_ids.qty', 'dispatch_qty_pcs')
    def _compute_total_dispatch_qty(self):
        for rec in self:
            if rec.dispatch_line_ids:
                rec.total_dispatch_qty = sum(line.qty for line in rec.dispatch_line_ids)
            else:
                rec.total_dispatch_qty = rec.dispatch_qty_pcs

    def action_approve(self):
        for rec in self:
            rec.state = 'approved'

    def action_set_to_draft(self):
        for rec in self:
            rec.state = 'draft'


class CastingTestCertificateDispatchLine(models.Model):
    _name = 'casting.test.certificate.dispatch.line'
    _description = 'Test Certificate Dispatch Line'
    _order = 'id'

    certificate_id = fields.Many2one('casting.test.certificate', ondelete='cascade')
    item_description = fields.Char(string='Item Description', required=True)
    heat_no = fields.Char(string='Heat No')
    drawing_no = fields.Char(string='Drawing No')
    qty = fields.Integer(string='Qty', default=1)


class CastingTestCertificateChemicalLine(models.Model):
    _name = 'casting.test.certificate.chemical.line'
    _description = 'Test Certificate Chemical Line'
    _order = 'id'

    certificate_id = fields.Many2one('casting.test.certificate', ondelete='cascade')
    element_name = fields.Char(string='Chemical Element', required=True)
    min_val = fields.Float(string='Min Spec')
    max_val = fields.Float(string='Max Spec')
    achieved_val = fields.Float(string='Achieved Result')
    is_out_of_range = fields.Boolean(string='Out of Range', compute='_compute_is_out_of_range', store=True)

    @api.depends('min_val', 'max_val', 'achieved_val')
    def _compute_is_out_of_range(self):
        for line in self:
            ach = line.achieved_val or 0.0
            mn = line.min_val or 0.0
            mx = line.max_val or 0.0
            if (mn > 0.0 and ach < mn) or (mx > 0.0 and ach > mx):
                line.is_out_of_range = True
            else:
                line.is_out_of_range = False
