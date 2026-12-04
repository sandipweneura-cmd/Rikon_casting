# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.exceptions import UserError

class ResPartner(models.Model):
    _inherit = 'res.partner'

    supplier_ok = fields.Boolean(string='Supplier', default=False)

    partner_type = fields.Selection([
        ('person', 'Person'),
        ('company', 'Company'),
        ('supplier', 'Supplier'),
    ], string='Partner Type', compute='_compute_partner_type', inverse='_inverse_partner_type', store=False)

    @api.depends('company_type', 'supplier_ok')
    def _compute_partner_type(self):
        for rec in self:
            if rec.supplier_ok:
                rec.partner_type = 'supplier'
            elif rec.is_company:
                rec.partner_type = 'company'
            else:
                rec.partner_type = 'person'

    def _inverse_partner_type(self):
        for rec in self:
            if rec.partner_type == 'supplier':
                rec.supplier_ok = True
                rec.is_company = True
                rec.company_type = 'company'
            elif rec.partner_type == 'company':
                rec.supplier_ok = False
                rec.is_company = True
                rec.company_type = 'company'
            else:
                rec.supplier_ok = False
                rec.is_company = False
                rec.company_type = 'person'

    @api.onchange('partner_type')
    def _onchange_partner_type(self):
        """Real-time UI update when radio button is clicked."""
        if self.partner_type == 'supplier':
            self.supplier_ok = True
            self.is_company = True
            self.company_type = 'company'
        elif self.partner_type == 'company':
            self.supplier_ok = False
            self.is_company = True
            self.company_type = 'company'
        else:
            self.supplier_ok = False
            self.is_company = False
            self.company_type = 'person'

    supplier_type_id = fields.Many2one('casting.supplier.type', string='Supplier Type', domain="[('status', '=', 'Active')]")
    supplier_group_id = fields.Many2one('casting.supplier.group', string='Supplier Group', domain="[('status', '=', 'Active')]")
    supplier_subgroup_id = fields.Many2one('casting.supplier.subgroup', string='Supplier Subgroup', domain="[('status', '=', 'Active'), ('group_id', '=', supplier_group_id)]")
    code = fields.Char(string='Supplier Code')
    transporter = fields.Boolean(string='Transporter', default=False)
    document_received = fields.Boolean(string='Document Received', default=False)

    # Financial Details
    vat_no = fields.Char(string='VAT NO')
    pan_no = fields.Char(string='PAN NO')
    reg_no = fields.Char(string='REG NO')
    cst_no = fields.Char(string='CST NO')
    ecc_no = fields.Char(string='ECC NO')
    gst_no = fields.Char(string='GST NO')
    type_of_vendor = fields.Selection([
        ('not_applicable', 'Not Applicable'),
        ('micro', 'Micro'),
        ('medium', 'Medium'),
        ('small', 'Small'),
    ], string='Type Of Vendor')
    payment_terms = fields.Integer(string='Payment Terms (Days)')
    registration_type = fields.Selection([
        ('regular', 'Regular'),
        ('consumer', 'Consumer'),
        ('composition', 'Composition'),
        ('unregistered', 'Unregistered'),
    ], string='Registration Type', default='regular')

    # Ref. Doc tab
    ref_doc_desc = fields.Text(string='Reference Document Details')
    attachment_ids = fields.Many2many('ir.attachment', string='Reference Documents')

    # Custom Address and Contact fields for custom Supplier form
    casting_city_id = fields.Many2one('casting.city', string='City')
    casting_state_id = fields.Many2one('casting.state', string='State', domain="[('country_id', '=', casting_country_id)]")
    casting_country_id = fields.Many2one('casting.country', string='Country')

    department = fields.Char(string='Department')
    is_head_office = fields.Boolean(string='Head Office', default=False)

    def action_register_supplier(self):
        # No-op action for custom view's Register button
        return True

    @api.onchange('casting_city_id')
    def _onchange_casting_city_id(self):
        if self.casting_city_id:
            self.city = self.casting_city_id.name
            if self.casting_city_id.state_id:
                self.casting_state_id = self.casting_city_id.state_id.id
                res_state = self.env['res.country.state'].search([
                    '|', ('code', '=ilike', self.casting_city_id.state_id.code),
                    ('name', '=ilike', self.casting_city_id.state_id.name)
                ], limit=1)
                if res_state:
                    self.state_id = res_state.id
            if self.casting_city_id.country_id:
                self.casting_country_id = self.casting_city_id.country_id.id
                res_country = self.env['res.country'].search([
                    '|', ('code', '=ilike', self.casting_city_id.country_id.code),
                    ('name', '=ilike', self.casting_city_id.country_id.name)
                ], limit=1)
                if res_country:
                    self.country_id = res_country.id
        else:
            self.city = False

    @api.onchange('city')
    def _onchange_city(self):
        if self.city:
            city_domain = [('name', '=ilike', self.city)]
            if self.casting_state_id:
                city_domain.append(('state_id', '=', self.casting_state_id.id))
            casting_city = self.env['casting.city'].search(city_domain, limit=1)
            if not casting_city:
                casting_city = self.env['casting.city'].search([('name', '=ilike', self.city)], limit=1)
            if not casting_city:
                casting_city = self.env['casting.city'].create({
                    'name': self.city,
                    'state_id': self.casting_state_id.id if self.casting_state_id else False,
                    'country_id': self.casting_country_id.id if self.casting_country_id else False,
                })
            self.casting_city_id = casting_city.id
        else:
            self.casting_city_id = False

    @api.onchange('casting_state_id')
    def _onchange_casting_state_id(self):
        if self.casting_state_id:
            if self.casting_state_id.country_id:
                self.casting_country_id = self.casting_state_id.country_id.id
            # Sync with Odoo's standard state_id
            res_state = self.env['res.country.state'].search([
                '|', ('code', '=ilike', self.casting_state_id.code), ('name', '=ilike', self.casting_state_id.name)
            ], limit=1)
            if res_state:
                self.state_id = res_state.id

    @api.onchange('casting_country_id')
    def _onchange_casting_country_id(self):
        if self.casting_country_id:
            # Sync with Odoo's standard country_id
            res_country = self.env['res.country'].search([
                '|', ('code', '=ilike', self.casting_country_id.code), ('name', '=ilike', self.casting_country_id.name)
            ], limit=1)
            if res_country:
                self.country_id = res_country.id

    @api.onchange('state_id')
    def _onchange_standard_state_id(self):
        if self.state_id:
            casting_state = self.env['casting.state'].search([
                '|', ('code', '=ilike', self.state_id.code), ('name', '=ilike', self.state_id.name)
            ], limit=1)
            if casting_state:
                self.casting_state_id = casting_state.id
                if casting_state.country_id:
                    self.casting_country_id = casting_state.country_id.id

    @api.onchange('country_id')
    def _onchange_standard_country_id(self):
        if self.country_id:
            casting_country = self.env['casting.country'].search([
                '|', ('code', '=ilike', self.country_id.code), ('name', '=ilike', self.country_id.name)
            ], limit=1)
            if casting_country:
                self.casting_country_id = casting_country.id

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # Sync GST/VAT
            if vals.get('vat') and not vals.get('vat_no'):
                vals['vat_no'] = vals['vat']
            if vals.get('vat') and not vals.get('gst_no'):
                vals['gst_no'] = vals['vat']
            if vals.get('vat_no') and not vals.get('vat'):
                vals['vat'] = vals['vat_no']
                vals['gst_no'] = vals['vat_no']
            if vals.get('gst_no') and not vals.get('vat'):
                vals['vat'] = vals['gst_no']
                vals['vat_no'] = vals['gst_no']

            # Sync PAN
            if vals.get('l10n_in_pan_entity_id') and not vals.get('pan_no'):
                pan_rec = self.env['l10n_in.pan.entity'].browse(vals['l10n_in_pan_entity_id'])
                vals['pan_no'] = pan_rec.name
            elif vals.get('pan_no') and not vals.get('l10n_in_pan_entity_id'):
                pan_name = vals['pan_no'].upper()
                vals['pan_no'] = pan_name
                pan_rec = self.env['l10n_in.pan.entity'].search([('name', '=', pan_name)], limit=1)
                if not pan_rec:
                    pan_rec = self.env['l10n_in.pan.entity'].create({'name': pan_name})
                vals['l10n_in_pan_entity_id'] = pan_rec.id

            # Sync Address Details
            if vals.get('city') and not vals.get('casting_city_id'):
                city_name = vals['city']
                c_state_id = vals.get('casting_state_id')
                if not c_state_id and vals.get('state_id'):
                    res_state = self.env['res.country.state'].browse(vals['state_id'])
                    casting_state = self.env['casting.state'].search([
                        '|', ('code', '=ilike', res_state.code), ('name', '=ilike', res_state.name)
                    ], limit=1)
                    c_state_id = casting_state.id if casting_state else False
                city_domain = [('name', '=ilike', city_name)]
                if c_state_id:
                    city_domain.append(('state_id', '=', c_state_id))
                casting_city = self.env['casting.city'].search(city_domain, limit=1)
                if not casting_city:
                    casting_city = self.env['casting.city'].search([('name', '=ilike', city_name)], limit=1)
                if not casting_city:
                    c_country_id = vals.get('casting_country_id')
                    if not c_country_id and vals.get('country_id'):
                        res_country = self.env['res.country'].browse(vals['country_id'])
                        casting_country = self.env['casting.country'].search([
                            '|', ('code', '=ilike', res_country.code), ('name', '=ilike', res_country.name)
                        ], limit=1)
                        c_country_id = casting_country.id if casting_country else False
                    casting_city = self.env['casting.city'].create({
                        'name': city_name,
                        'state_id': c_state_id,
                        'country_id': c_country_id,
                    })
                vals['casting_city_id'] = casting_city.id

            if vals.get('casting_city_id'):
                city_rec = self.env['casting.city'].browse(vals['casting_city_id'])
                vals['city'] = city_rec.name
                if city_rec.state_id and not vals.get('casting_state_id'):
                    vals['casting_state_id'] = city_rec.state_id.id
                if city_rec.country_id and not vals.get('casting_country_id'):
                    vals['casting_country_id'] = city_rec.country_id.id
            if vals.get('casting_state_id') and not vals.get('state_id'):
                state_rec = self.env['casting.state'].browse(vals['casting_state_id'])
                res_state = self.env['res.country.state'].search([
                    '|', ('code', '=ilike', state_rec.code), ('name', '=ilike', state_rec.name)
                ], limit=1)
                if res_state:
                    vals['state_id'] = res_state.id
            if vals.get('casting_country_id') and not vals.get('country_id'):
                country_rec = self.env['casting.country'].browse(vals['casting_country_id'])
                res_country = self.env['res.country'].search([
                    '|', ('code', '=ilike', country_rec.code), ('name', '=ilike', country_rec.name)
                ], limit=1)
                if res_country:
                    vals['country_id'] = res_country.id
            
            if vals.get('state_id') and not vals.get('casting_state_id'):
                res_state = self.env['res.country.state'].browse(vals['state_id'])
                casting_state = self.env['casting.state'].search([
                    '|', ('code', '=ilike', res_state.code), ('name', '=ilike', res_state.name)
                ], limit=1)
                if casting_state:
                    vals['casting_state_id'] = casting_state.id
            if vals.get('country_id') and not vals.get('casting_country_id'):
                res_country = self.env['res.country'].browse(vals['country_id'])
                casting_country = self.env['casting.country'].search([
                    '|', ('code', '=ilike', res_country.code), ('name', '=ilike', res_country.name)
                ], limit=1)
                if casting_country:
                    vals['casting_country_id'] = casting_country.id

            # Sync Payment Terms
            if 'payment_terms' in vals and not vals.get('property_payment_term_id'):
                days = vals['payment_terms']
                if days:
                    term = self._find_or_create_payment_term(days)
                    vals['property_payment_term_id'] = term.id
                else:
                    vals['property_payment_term_id'] = False
            elif vals.get('property_payment_term_id') and 'payment_terms' not in vals:
                term_id = vals['property_payment_term_id']
                term = self.env['account.payment.term'].browse(term_id)
                vals['payment_terms'] = self._get_days_from_payment_term(term)
        return super(ResPartner, self).create(vals_list)

    def write(self, vals):
        # Sync GST/VAT
        if vals.get('vat'):
            vals['vat_no'] = vals['vat']
            vals['gst_no'] = vals['vat']
        elif vals.get('vat_no'):
            vals['vat'] = vals['vat_no']
            vals['gst_no'] = vals['vat_no']
        elif vals.get('gst_no'):
            vals['vat'] = vals['gst_no']
            vals['vat_no'] = vals['gst_no']

        # Sync PAN
        if vals.get('l10n_in_pan_entity_id'):
            pan_rec = self.env['l10n_in.pan.entity'].browse(vals['l10n_in_pan_entity_id'])
            vals['pan_no'] = pan_rec.name
        elif vals.get('pan_no'):
            pan_name = vals['pan_no'].upper()
            vals['pan_no'] = pan_name
            pan_rec = self.env['l10n_in.pan.entity'].search([('name', '=', pan_name)], limit=1)
            if not pan_rec:
                pan_rec = self.env['l10n_in.pan.entity'].create({'name': pan_name})
            vals['l10n_in_pan_entity_id'] = pan_rec.id

        # Sync Address Details
        if 'city' in vals and not vals.get('casting_city_id'):
            city_name = vals['city']
            if city_name:
                c_state_id = vals.get('casting_state_id') or self.casting_state_id.id
                city_domain = [('name', '=ilike', city_name)]
                if c_state_id:
                    city_domain.append(('state_id', '=', c_state_id))
                casting_city = self.env['casting.city'].search(city_domain, limit=1)
                if not casting_city:
                    casting_city = self.env['casting.city'].search([('name', '=ilike', city_name)], limit=1)
                if not casting_city:
                    casting_city = self.env['casting.city'].create({
                        'name': city_name,
                        'state_id': c_state_id,
                        'country_id': vals.get('casting_country_id') or self.casting_country_id.id,
                    })
                vals['casting_city_id'] = casting_city.id
            else:
                vals['casting_city_id'] = False

        if vals.get('casting_city_id'):
            city_rec = self.env['casting.city'].browse(vals['casting_city_id'])
            vals['city'] = city_rec.name
            if city_rec.state_id and not vals.get('casting_state_id'):
                vals['casting_state_id'] = city_rec.state_id.id
            if city_rec.country_id and not vals.get('casting_country_id'):
                vals['casting_country_id'] = city_rec.country_id.id
        if vals.get('casting_state_id') and not vals.get('state_id'):
            state_rec = self.env['casting.state'].browse(vals['casting_state_id'])
            res_state = self.env['res.country.state'].search([
                '|', ('code', '=ilike', state_rec.code), ('name', '=ilike', state_rec.name)
            ], limit=1)
            if res_state:
                vals['state_id'] = res_state.id
        if vals.get('casting_country_id') and not vals.get('country_id'):
            country_rec = self.env['casting.country'].browse(vals['casting_country_id'])
            res_country = self.env['res.country'].search([
                '|', ('code', '=ilike', country_rec.code), ('name', '=ilike', country_rec.name)
            ], limit=1)
            if res_country:
                vals['country_id'] = res_country.id

        if vals.get('state_id') and not vals.get('casting_state_id'):
            res_state = self.env['res.country.state'].browse(vals['state_id'])
            casting_state = self.env['casting.state'].search([
                '|', ('code', '=ilike', res_state.code), ('name', '=ilike', res_state.name)
            ], limit=1)
            if casting_state:
                vals['casting_state_id'] = casting_state.id
        if vals.get('country_id') and not vals.get('casting_country_id'):
            res_country = self.env['res.country'].browse(vals['country_id'])
            casting_country = self.env['casting.country'].search([
                '|', ('code', '=ilike', res_country.code), ('name', '=ilike', res_country.name)
            ], limit=1)
            if casting_country:
                vals['casting_country_id'] = casting_country.id

        # Sync Payment Terms
        if 'payment_terms' in vals:
            days = vals['payment_terms']
            if days:
                term = self._find_or_create_payment_term(days)
                vals['property_payment_term_id'] = term.id
            else:
                vals['property_payment_term_id'] = False
        elif vals.get('property_payment_term_id'):
            term_id = vals['property_payment_term_id']
            term = self.env['account.payment.term'].browse(term_id)
            vals['payment_terms'] = self._get_days_from_payment_term(term)
        elif 'property_payment_term_id' in vals and not vals.get('property_payment_term_id'):
            vals['payment_terms'] = 0

        return super(ResPartner, self).write(vals)

    @api.onchange('vat')
    def _onchange_vat(self):
        if self.vat:
            self.vat_no = self.vat
            self.gst_no = self.vat
            
            # Auto-populate state based on GSTIN (standard l10n_in behaviour)
            if self.check_vat_in(self.vat):
                self.vat = self.vat.upper()
                state_id = self.env['res.country.state'].search([('l10n_in_tin', '=', self.vat[:2])], limit=1)
                if state_id:
                    self.state_id = state_id
                    casting_state = self.env['casting.state'].search([
                        '|', ('code', '=ilike', state_id.code), ('name', '=ilike', state_id.name)
                    ], limit=1)
                    if casting_state:
                        self.casting_state_id = casting_state.id
                        if casting_state.country_id:
                            self.casting_country_id = casting_state.country_id.id
                            
                pan_entity = self.env['l10n_in.pan.entity'].search([('name', '=', self.vat[2:12])], limit=1)
                if pan_entity:
                    self.l10n_in_pan_entity_id = pan_entity.id
                    self.pan_no = pan_entity.name
                    
            # Enrich from Odoo autocomplete
            if not self.country_id or self.country_id.code == 'IN':
                try:
                    vals = self._l10n_in_get_partner_vals_by_vat(self.vat)
                    if vals:
                        if vals.get('name') and (not self.name or self.name.startswith('e.g.') or self.name == ''):
                            self.name = vals['name']
                        if vals.get('street'):
                            self.street = vals['street']
                        if vals.get('street2'):
                            self.street2 = vals['street2']
                        if vals.get('zip'):
                            self.zip = vals['zip']
                        
                        if vals.get('city'):
                            self.city = vals['city']
                            city_domain = [('name', '=ilike', vals['city'])]
                            if self.casting_state_id:
                                city_domain.append(('state_id', '=', self.casting_state_id.id))
                            casting_city = self.env['casting.city'].search(city_domain, limit=1)
                            if not casting_city:
                                casting_city = self.env['casting.city'].create({
                                    'name': vals['city'],
                                    'state_id': self.casting_state_id.id if self.casting_state_id else False,
                                    'country_id': self.casting_country_id.id if self.casting_country_id else False,
                                })
                            self.casting_city_id = casting_city.id
                except Exception as e:
                    _logger.warning("GSTIN Autocomplete error: %s", e)

    @api.onchange('vat_no')
    def _onchange_vat_no(self):
        if self.vat_no:
            self.vat = self.vat_no
            self._onchange_vat()

    @api.onchange('gst_no')
    def _onchange_gst_no(self):
        if self.gst_no:
            self.vat = self.gst_no
            self._onchange_vat()

    @api.onchange('l10n_in_pan_entity_id')
    def _onchange_l10n_in_pan_entity_id(self):
        if self.l10n_in_pan_entity_id:
            self.pan_no = self.l10n_in_pan_entity_id.name

    @api.onchange('pan_no')
    def _onchange_pan_no(self):
        if self.pan_no:
            self.pan_no = self.pan_no.upper()
            pan_entity = self.env['l10n_in.pan.entity'].search([('name', '=', self.pan_no)], limit=1)
            if not pan_entity:
                pan_entity = self.env['l10n_in.pan.entity'].create({'name': self.pan_no})
            self.l10n_in_pan_entity_id = pan_entity.id

    @api.depends('vat', 'state_id', 'country_id', 'fiscal_country_codes')
    def _compute_l10n_in_gst_state_warning(self):
        # Prevent crash if fiscal_country_codes is False/None (standard Odoo l10n_in bug)
        partners_with_codes = self.filtered(lambda p: p.fiscal_country_codes)
        partners_without_codes = self - partners_with_codes
        
        for partner in partners_without_codes:
            partner.l10n_in_gst_state_warning = False
            
        if partners_with_codes:
            super(ResPartner, partners_with_codes)._compute_l10n_in_gst_state_warning()

    def _get_days_from_payment_term(self, term):
        if not term or not term.line_ids:
            return 0
        return max(term.line_ids.mapped('nb_days'))

    def _find_or_create_payment_term(self, days):
        terms = self.env['account.payment.term'].search([('line_ids.nb_days', '=', days)])
        best_term = False
        for term in terms:
            max_days = max(term.line_ids.mapped('nb_days')) if term.line_ids else 0
            if max_days == days:
                best_term = term
                break
                
        if not best_term and terms:
            best_term = terms[0]
            
        if not best_term:
            term_vals = {
                'name': f"{days} Days",
                'line_ids': [
                    (0, 0, {
                        'value': 'percent',
                        'value_amount': 100.0,
                        'nb_days': days,
                        'delay_type': 'days_after',
                    })
                ]
            }
            best_term = self.env['account.payment.term'].create(term_vals)
            
        return best_term

    @api.onchange('property_payment_term_id')
    def _onchange_property_payment_term_id(self):
        if self.property_payment_term_id:
            days = self._get_days_from_payment_term(self.property_payment_term_id)
            if self.payment_terms != days:
                self.payment_terms = days
        else:
            if self.payment_terms != 0:
                self.payment_terms = 0

    @api.onchange('payment_terms')
    def _onchange_payment_terms(self):
        current_days = self._get_days_from_payment_term(self.property_payment_term_id)
        if self.payment_terms:
            if current_days != self.payment_terms:
                term = self._find_or_create_payment_term(self.payment_terms)
                self.property_payment_term_id = term.id
        else:
            if self.property_payment_term_id:
                self.property_payment_term_id = False

    def _register_hook(self):
        super(ResPartner, self)._register_hook()
        self.env.cr.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'casting_supplier'
            )
        """)
        if self.env.cr.fetchone()[0]:
            # Fetch all old supplier records
            self.env.cr.execute("""
                SELECT id, name, supplier_type_id, supplier_group_id, supplier_subgroup_id,
                       code, transporter, document_received, vat_no, pan_no, reg_no,
                       cst_no, ecc_no, gst_no, type_of_vendor, payment_terms,
                       registration_type, ref_doc_desc
                FROM casting_supplier
            """)
            suppliers = self.env.cr.dictfetchall()
            
            supplier_map = {}
            for old in suppliers:
                vals = {
                    'name': old['name'],
                    'supplier_ok': True,
                    'supplier_type_id': old['supplier_type_id'],
                    'supplier_group_id': old['supplier_group_id'],
                    'supplier_subgroup_id': old['supplier_subgroup_id'],
                    'code': old['code'],
                    'transporter': old['transporter'],
                    'document_received': old['document_received'],
                    'vat_no': old['vat_no'],
                    'pan_no': old['pan_no'],
                    'reg_no': old['reg_no'],
                    'cst_no': old['cst_no'],
                    'ecc_no': old['ecc_no'],
                    'gst_no': old['gst_no'],
                    'type_of_vendor': old['type_of_vendor'],
                    'payment_terms': old['payment_terms'],
                    'registration_type': old['registration_type'],
                    'ref_doc_desc': old['ref_doc_desc'],
                    'is_company': True,
                    'active': True,
                }
                
                # Fetch address lines for this supplier
                self.env.cr.execute("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = 'casting_supplier_address'
                    )
                """)
                if self.env.cr.fetchone()[0]:
                    self.env.cr.execute("""
                        SELECT address_line1, address_line2, city, state, pincode, country
                        FROM casting_supplier_address
                        WHERE supplier_id = %s
                        ORDER BY id LIMIT 1
                    """, (old['id'],))
                    addr = self.env.cr.dictfetchone()
                    if addr:
                        vals['street'] = addr['address_line1']
                        vals['street2'] = addr['address_line2']
                        vals['zip'] = addr['pincode']
                        
                        # Resolve city
                        if addr['city']:
                            self.env.cr.execute("SELECT name FROM casting_city WHERE id = %s", (addr['city'],))
                            city_rec = self.env.cr.fetchone()
                            if city_rec:
                                vals['city'] = city_rec[0]
                                
                        # Resolve state
                        if addr['state']:
                            self.env.cr.execute("SELECT name, code FROM casting_state WHERE id = %s", (addr['state'],))
                            state_rec = self.env.cr.fetchone()
                            if state_rec:
                                state_name, state_code = state_rec
                                res_state = self.env['res.country.state'].search([
                                    '|', ('code', '=ilike', state_code), ('name', '=ilike', state_name)
                                ], limit=1)
                                if res_state:
                                    vals['state_id'] = res_state.id
                                    
                        # Resolve country
                        if addr['country']:
                            self.env.cr.execute("SELECT name, code FROM casting_country WHERE id = %s", (addr['country'],))
                            country_rec = self.env.cr.fetchone()
                            if country_rec:
                                c_name, c_code = country_rec
                                res_country = self.env['res.country'].search([
                                    '|', ('code', '=ilike', c_code), ('name', '=ilike', c_name)
                                ], limit=1)
                                if res_country:
                                    vals['country_id'] = res_country.id
                
                # Create partner
                partner = self.env['res.partner'].create(vals)
                supplier_map[old['id']] = partner.id
                
                # Fetch child contacts for this supplier
                self.env.cr.execute("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = 'casting_supplier_contact'
                    )
                """)
                if self.env.cr.fetchone()[0]:
                    self.env.cr.execute("""
                        SELECT name, department, designation, email, phone, is_head_office
                        FROM casting_supplier_contact
                        WHERE supplier_id = %s
                    """, (old['id'],))
                    contacts = self.env.cr.dictfetchall()
                    for c in contacts:
                        self.env['res.partner'].create({
                            'name': c['name'],
                            'parent_id': partner.id,
                            'type': 'contact',
                            'email': c['email'],
                            'phone': c['phone'],
                            'function': c['designation'],
                            'comment': "Department: %s | Head Office: %s" % (c['department'] or '', c['is_head_office'] or False),
                        })
                
                # Fetch bank accounts for this supplier
                self.env.cr.execute("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = 'casting_supplier_bank'
                    )
                """)
                if self.env.cr.fetchone()[0]:
                    self.env.cr.execute("""
                        SELECT bank_name, branch_name, acc_no, ifsc_code, micr_no
                        FROM casting_supplier_bank
                        WHERE supplier_id = %s
                    """, (old['id'],))
                    banks = self.env.cr.dictfetchall()
                    for b in banks:
                        bank_id = False
                        if b['bank_name']:
                            self.env.cr.execute("SELECT name FROM casting_bank WHERE id = %s", (b['bank_name'],))
                            bank_rec = self.env.cr.fetchone()
                            if bank_rec:
                                res_bank = self.env['res.bank'].search([('name', '=ilike', bank_rec[0])], limit=1)
                                if not res_bank:
                                    res_bank = self.env['res.bank'].create({'name': bank_rec[0]})
                                bank_id = res_bank.id
                        self.env['res.partner.bank'].create({
                            'partner_id': partner.id,
                            'acc_number': b['acc_no'],
                            'bank_id': bank_id,
                            'acc_holder_name': partner.name,
                        })
            
            # Now update Many2many references in other tables
            for old_id, new_id in supplier_map.items():
                self.env.cr.execute("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = 'product_template_supplier_rel'
                    )
                """)
                if self.env.cr.fetchone()[0]:
                    self.env.cr.execute("""
                        UPDATE product_template_supplier_rel 
                        SET supplier_id = %s 
                        WHERE supplier_id = %s
                    """, (new_id, old_id))
                    
                self.env.cr.execute("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = 'casting_equipment_supplier_rel'
                    )
                """)
                if self.env.cr.fetchone()[0]:
                    self.env.cr.execute("""
                        UPDATE casting_equipment_supplier_rel 
                        SET supplier_id = %s 
                        WHERE supplier_id = %s
                    """, (new_id, old_id))

            # Drop old tables
            self.env.cr.execute("DROP TABLE IF EXISTS casting_supplier CASCADE")
            self.env.cr.execute("DROP TABLE IF EXISTS casting_supplier_address CASCADE")
            self.env.cr.execute("DROP TABLE IF EXISTS casting_supplier_contact CASCADE")
            self.env.cr.execute("DROP TABLE IF EXISTS casting_supplier_bank CASCADE")


class CastingSupplierConfig(models.Model):
    _name = 'casting.supplier.config'
    _description = 'Supplier Configuration'

    # Filter selections (All, Active, InActive)
    type_filter = fields.Selection([
        ('all', 'All'),
        ('active', 'Active'),
        ('inactive', 'InActive'),
    ], string='Type Filter', default='active', required=True)

    group_filter = fields.Selection([
        ('all', 'All'),
        ('active', 'Active'),
        ('inactive', 'InActive'),
    ], string='Group Filter', default='active', required=True)

    subgroup_filter = fields.Selection([
        ('all', 'All'),
        ('active', 'Active'),
        ('inactive', 'InActive'),
    ], string='Subgroup Filter', default='active', required=True)

    # Temporary fields for inputs (Type Tab)
    tmp_type_code = fields.Char(string='Type Code')
    tmp_type_name = fields.Char(string='Type Name')
    tmp_type_short_code = fields.Char(string='Short Code')
    tmp_type_status = fields.Selection([
        ('Active', 'Active'),
        ('InActive', 'InActive'),
    ], string='Status', default='Active', required=True)
    selected_type_id = fields.Many2one('casting.supplier.type', string='Selected Type')

    # Temporary fields for inputs (Group Tab)
    tmp_group_code = fields.Char(string='Group Code')
    tmp_group_name = fields.Char(string='Group Name')
    tmp_group_short_code = fields.Char(string='Short Code')
    tmp_group_status = fields.Selection([
        ('Active', 'Active'),
        ('InActive', 'InActive'),
    ], string='Status', default='Active', required=True)
    selected_group_id = fields.Many2one('casting.supplier.group', string='Selected Group')

    # Temporary fields for inputs (Sub Group Tab)
    tmp_subgroup_code = fields.Char(string='SubGroup Code')
    tmp_subgroup_name = fields.Char(string='SubGroup Name')
    tmp_subgroup_group_id = fields.Many2one('casting.supplier.group', string='Group Name', domain="[('status', '=', 'Active')]")
    tmp_subgroup_short_code = fields.Char(string='Short Code')
    tmp_subgroup_status = fields.Selection([
        ('Active', 'Active'),
        ('InActive', 'InActive'),
    ], string='Status', default='Active', required=True)
    selected_subgroup_id = fields.Many2one('casting.supplier.subgroup', string='Selected Sub Group')

    # One2many computed fields for filtering
    type_ids = fields.One2many('casting.supplier.type', compute='_compute_type_ids', string='Types')
    group_ids = fields.One2many('casting.supplier.group', compute='_compute_group_ids', string='Groups')
    subgroup_ids = fields.One2many('casting.supplier.subgroup', compute='_compute_subgroup_ids', string='Sub Groups')

    @api.depends('type_filter')
    def _compute_type_ids(self):
        for record in self:
            domain = []
            if record.type_filter == 'active':
                domain.append(('status', '=', 'Active'))
            elif record.type_filter == 'inactive':
                domain.append(('status', '=', 'InActive'))
            record.type_ids = self.env['casting.supplier.type'].search(domain)

    @api.depends('group_filter')
    def _compute_group_ids(self):
        for record in self:
            domain = []
            if record.group_filter == 'active':
                domain.append(('status', '=', 'Active'))
            elif record.group_filter == 'inactive':
                domain.append(('status', '=', 'InActive'))
            record.group_ids = self.env['casting.supplier.group'].search(domain)

    @api.depends('subgroup_filter')
    def _compute_subgroup_ids(self):
        for record in self:
            domain = []
            if record.subgroup_filter == 'active':
                domain.append(('status', '=', 'Active'))
            elif record.subgroup_filter == 'inactive':
                domain.append(('status', '=', 'InActive'))
            record.subgroup_ids = self.env['casting.supplier.subgroup'].search(domain)

    def read(self, fields, load='_record_read'):
        res = super(CastingSupplierConfig, self).read(fields, load=load)
        for record in res:
            record_id = record.get('id')
            if not record_id:
                continue
            config_rec = self.browse(record_id)
            # Clear temporary fields when not in edit mode for Type
            if not config_rec.selected_type_id:
                if 'tmp_type_code' in record:
                    record['tmp_type_code'] = False
                if 'tmp_type_name' in record:
                    record['tmp_type_name'] = False
                if 'tmp_type_short_code' in record:
                    record['tmp_type_short_code'] = False
                if 'tmp_type_status' in record:
                    record['tmp_type_status'] = 'Active'
            # Clear temporary fields when not in edit mode for Group
            if not config_rec.selected_group_id:
                if 'tmp_group_code' in record:
                    record['tmp_group_code'] = False
                if 'tmp_group_name' in record:
                    record['tmp_group_name'] = False
                if 'tmp_group_short_code' in record:
                    record['tmp_group_short_code'] = False
                if 'tmp_group_status' in record:
                    record['tmp_group_status'] = 'Active'
            # Clear temporary fields when not in edit mode for Subgroup
            if not config_rec.selected_subgroup_id:
                if 'tmp_subgroup_code' in record:
                    record['tmp_subgroup_code'] = False
                if 'tmp_subgroup_name' in record:
                    record['tmp_subgroup_name'] = False
                if 'tmp_subgroup_group_id' in record:
                    record['tmp_subgroup_group_id'] = False
                if 'tmp_subgroup_short_code' in record:
                    record['tmp_subgroup_short_code'] = False
                if 'tmp_subgroup_status' in record:
                    record['tmp_subgroup_status'] = 'Active'
        return res

    def write(self, vals):
        if self.env.context.get('skip_temp_processing'):
            return super(CastingSupplierConfig, self).write(vals)
        res = super(CastingSupplierConfig, self.with_context(skip_temp_processing=True)).write(vals)
        self._process_temp_fields()
        return res

    def _process_temp_fields(self):
        for record in self:
            # Type Tab
            if record.tmp_type_code and record.tmp_type_name:
                if record.selected_type_id:
                    record.selected_type_id.write({
                        'code': record.tmp_type_code,
                        'name': record.tmp_type_name,
                        'short_code': record.tmp_type_short_code,
                        'status': record.tmp_type_status,
                    })
                else:
                    self.env['casting.supplier.type'].create({
                        'code': record.tmp_type_code,
                        'name': record.tmp_type_name,
                        'short_code': record.tmp_type_short_code,
                        'status': record.tmp_type_status,
                    })
                record.with_context(skip_temp_processing=True).write({
                    'selected_type_id': False,
                    'tmp_type_name': False,
                    'tmp_type_short_code': False,
                    'tmp_type_status': 'Active',
                    'tmp_type_code': False,
                })

            # Group Tab
            if record.tmp_group_code and record.tmp_group_name:
                if record.selected_group_id:
                    record.selected_group_id.write({
                        'code': record.tmp_group_code,
                        'name': record.tmp_group_name,
                        'short_code': record.tmp_group_short_code,
                        'status': record.tmp_group_status,
                    })
                else:
                    self.env['casting.supplier.group'].create({
                        'code': record.tmp_group_code,
                        'name': record.tmp_group_name,
                        'short_code': record.tmp_group_short_code,
                        'status': record.tmp_group_status,
                    })
                record.with_context(skip_temp_processing=True).write({
                    'selected_group_id': False,
                    'tmp_group_name': False,
                    'tmp_group_short_code': False,
                    'tmp_group_status': 'Active',
                    'tmp_group_code': False,
                })

            # Subgroup Tab
            if record.tmp_subgroup_code and record.tmp_subgroup_name and record.tmp_subgroup_group_id:
                if record.selected_subgroup_id:
                    record.selected_subgroup_id.write({
                        'code': record.tmp_subgroup_code,
                        'name': record.tmp_subgroup_name,
                        'group_id': record.tmp_subgroup_group_id.id,
                        'short_code': record.tmp_subgroup_short_code,
                        'status': record.tmp_subgroup_status,
                    })
                else:
                    self.env['casting.supplier.subgroup'].create({
                        'code': record.tmp_subgroup_code,
                        'name': record.tmp_subgroup_name,
                        'group_id': record.tmp_subgroup_group_id.id,
                        'short_code': record.tmp_subgroup_short_code,
                        'status': record.tmp_subgroup_status,
                    })
                record.with_context(skip_temp_processing=True).write({
                    'selected_subgroup_id': False,
                    'tmp_subgroup_name': False,
                    'tmp_subgroup_group_id': False,
                    'tmp_subgroup_short_code': False,
                    'tmp_subgroup_status': 'Active',
                    'tmp_subgroup_code': False,
                })

    # Action methods for Type tab
    def action_add_type(self):
        self.ensure_one()
        self._process_temp_fields()

    def action_cancel_type(self):
        self.ensure_one()
        self.with_context(skip_temp_processing=True).write({
            'selected_type_id': False,
            'tmp_type_name': False,
            'tmp_type_short_code': False,
            'tmp_type_status': 'Active',
            'tmp_type_code': False,
        })

    # Action methods for Group tab
    def action_add_group(self):
        self.ensure_one()
        self._process_temp_fields()

    def action_cancel_group(self):
        self.ensure_one()
        self.with_context(skip_temp_processing=True).write({
            'selected_group_id': False,
            'tmp_group_name': False,
            'tmp_group_short_code': False,
            'tmp_group_status': 'Active',
            'tmp_group_code': False,
        })

    # Action methods for Sub Group tab
    def action_add_subgroup(self):
        self.ensure_one()
        self._process_temp_fields()

    def action_cancel_subgroup(self):
        self.ensure_one()
        self.with_context(skip_temp_processing=True).write({
            'selected_subgroup_id': False,
            'tmp_subgroup_name': False,
            'tmp_subgroup_group_id': False,
            'tmp_subgroup_short_code': False,
            'tmp_subgroup_status': 'Active',
            'tmp_subgroup_code': False,
        })

    def _compute_display_name(self):
        for record in self:
            record.display_name = "Type Group and Subgroup Master"


class CastingSupplierType(models.Model):
    _name = 'casting.supplier.type'
    _description = 'Supplier Type'
    _order = 'code'

    code = fields.Char(string='Type Code', required=True)
    name = fields.Char(string='Type Name', required=True)
    short_code = fields.Char(string='Short Code')
    status = fields.Selection([
        ('Active', 'Active'),
        ('InActive', 'InActive'),
    ], string='Status', default='Active', required=True)

    def action_select_for_edit(self):
        self.ensure_one()
        return {
            'name': 'Edit Supplier Type',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.supplier.type',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_delete_record(self):
        self.ensure_one()
        self.unlink()

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Supplier Type"


class CastingSupplierGroup(models.Model):
    _name = 'casting.supplier.group'
    _description = 'Supplier Group'
    _order = 'code'

    code = fields.Char(string='Group Code', required=True)
    name = fields.Char(string='Group Name', required=True)
    short_code = fields.Char(string='Short Code')
    status = fields.Selection([
        ('Active', 'Active'),
        ('InActive', 'InActive'),
    ], string='Status', default='Active', required=True)

    def action_select_for_edit(self):
        self.ensure_one()
        return {
            'name': 'Edit Supplier Group',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.supplier.group',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_delete_record(self):
        self.ensure_one()
        self.unlink()

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Supplier Group"


class CastingSupplierSubgroup(models.Model):
    _name = 'casting.supplier.subgroup'
    _description = 'Supplier Subgroup'
    _order = 'code'

    code = fields.Char(string='SubGroup Code', required=True)
    name = fields.Char(string='SubGroup Name', required=True)
    group_id = fields.Many2one('casting.supplier.group', string='Group Name', required=True, ondelete='cascade')
    short_code = fields.Char(string='Short Code')
    status = fields.Selection([
        ('Active', 'Active'),
        ('InActive', 'InActive'),
    ], string='Status', default='Active', required=True)

    def action_select_for_edit(self):
        self.ensure_one()
        return {
            'name': 'Edit Supplier Subgroup',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.supplier.subgroup',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_delete_record(self):
        self.ensure_one()
        self.unlink()

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Supplier Subgroup"


class CastingCountry(models.Model):
    _name = 'casting.country'
    _description = 'Country'
    _order = 'name'

    name = fields.Char(string='Country Name', required=True)
    code = fields.Char(string='Country Code', required=True)

    def action_select_for_edit(self):
        self.ensure_one()
        return {
            'name': 'Edit Country',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.country',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_delete_record(self):
        self.ensure_one()
        self.unlink()

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Country"


class CastingState(models.Model):
    _name = 'casting.state'
    _description = 'State'
    _order = 'name'

    name = fields.Char(string='State Name', required=True)
    code = fields.Char(string='State Code', required=True)
    country_id = fields.Many2one('casting.country', string='Country', ondelete='cascade')

    def action_select_for_edit(self):
        self.ensure_one()
        return {
            'name': 'Edit State',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.state',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_delete_record(self):
        self.ensure_one()
        self.unlink()

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "State"


class CastingCity(models.Model):
    _name = 'casting.city'
    _description = 'City'
    _order = 'name'

    name = fields.Char(string='City Name', required=True)
    state_id = fields.Many2one('casting.state', string='State', ondelete='cascade')
    country_id = fields.Many2one('casting.country', string='Country', ondelete='cascade')

    def action_select_for_edit(self):
        self.ensure_one()
        return {
            'name': 'Edit City',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.city',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_delete_record(self):
        self.ensure_one()
        self.unlink()

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "City"


class CastingStateCityConfig(models.Model):
    _name = 'casting.state.city.config'
    _description = 'State City Configuration'

    # Temporary fields for inputs (City Tab)
    tmp_city_country_id = fields.Many2one('casting.country', string='Country')
    tmp_city_state_id = fields.Many2one('casting.state', string='State', domain="[('country_id', '=', tmp_city_country_id)]")
    tmp_city_name = fields.Char(string='City Name')
    selected_city_id = fields.Many2one('casting.city', string='Selected City')

    # Temporary fields for inputs (State Tab)
    tmp_state_country_id = fields.Many2one('casting.country', string='Country')
    tmp_state_name = fields.Char(string='State Name')
    tmp_state_code = fields.Char(string='State Code')
    selected_state_id = fields.Many2one('casting.state', string='Selected State')

    # Temporary fields for inputs (Country Tab)
    tmp_country_name = fields.Char(string='Country Name')
    tmp_country_code = fields.Char(string='Country Code')
    selected_country_id = fields.Many2one('casting.country', string='Selected Country')

    # Lists of records
    city_ids = fields.One2many('casting.city', compute='_compute_city_ids', string='Cities')
    state_ids = fields.One2many('casting.state', compute='_compute_state_ids', string='States')
    country_ids = fields.One2many('casting.country', compute='_compute_country_ids', string='Countries')

    def _compute_city_ids(self):
        for record in self:
            record.city_ids = self.env['casting.city'].search([])

    def _compute_state_ids(self):
        for record in self:
            record.state_ids = self.env['casting.state'].search([])

    def _compute_country_ids(self):
        for record in self:
            record.country_ids = self.env['casting.country'].search([])

    def _compute_display_name(self):
        for record in self:
            record.display_name = "State City Master"

    def write(self, vals):
        if self.env.context.get('skip_temp_processing'):
            return super(CastingStateCityConfig, self).write(vals)
        res = super(CastingStateCityConfig, self.with_context(skip_temp_processing=True)).write(vals)
        self._process_temp_fields()
        return res

    def _process_temp_fields(self):
        for record in self:
            # City Tab
            if record.tmp_city_name:
                if record.selected_city_id:
                    record.selected_city_id.write({
                        'name': record.tmp_city_name,
                        'state_id': record.tmp_city_state_id.id if record.tmp_city_state_id else False,
                        'country_id': record.tmp_city_country_id.id if record.tmp_city_country_id else False,
                    })
                else:
                    self.env['casting.city'].create({
                        'name': record.tmp_city_name,
                        'state_id': record.tmp_city_state_id.id if record.tmp_city_state_id else False,
                        'country_id': record.tmp_city_country_id.id if record.tmp_city_country_id else False,
                    })
                record.with_context(skip_temp_processing=True).write({
                    'selected_city_id': False,
                    'tmp_city_name': False,
                    'tmp_city_state_id': False,
                    'tmp_city_country_id': False,
                })

            # State Tab
            if record.tmp_state_name and record.tmp_state_code:
                if record.selected_state_id:
                    record.selected_state_id.write({
                        'name': record.tmp_state_name,
                        'code': record.tmp_state_code,
                        'country_id': record.tmp_state_country_id.id if record.tmp_state_country_id else False,
                    })
                else:
                    self.env['casting.state'].create({
                        'name': record.tmp_state_name,
                        'code': record.tmp_state_code,
                        'country_id': record.tmp_state_country_id.id if record.tmp_state_country_id else False,
                    })
                record.with_context(skip_temp_processing=True).write({
                    'selected_state_id': False,
                    'tmp_state_name': False,
                    'tmp_state_code': False,
                    'tmp_state_country_id': False,
                })

            # Country Tab
            if record.tmp_country_name and record.tmp_country_code:
                if record.selected_country_id:
                    record.selected_country_id.write({
                        'name': record.tmp_country_name,
                        'code': record.tmp_country_code,
                    })
                else:
                    self.env['casting.country'].create({
                        'name': record.tmp_country_name,
                        'code': record.tmp_country_code,
                    })
                record.with_context(skip_temp_processing=True).write({
                    'selected_country_id': False,
                    'tmp_country_name': False,
                    'tmp_country_code': False,
                })

    # Action methods for City tab
    def action_add_city(self):
        self.ensure_one()
        self._process_temp_fields()

    def action_cancel_city(self):
        self.ensure_one()
        self.with_context(skip_temp_processing=True).write({
            'selected_city_id': False,
            'tmp_city_name': False,
            'tmp_city_state_id': False,
            'tmp_city_country_id': False,
        })

    # Action methods for State tab
    def action_add_state(self):
        self.ensure_one()
        self._process_temp_fields()

    def action_cancel_state(self):
        self.ensure_one()
        self.with_context(skip_temp_processing=True).write({
            'selected_state_id': False,
            'tmp_state_name': False,
            'tmp_state_code': False,
            'tmp_state_country_id': False,
        })

    # Action methods for Country tab
    def action_add_country(self):
        self.ensure_one()
        self._process_temp_fields()

    def action_cancel_country(self):
        self.ensure_one()
        self.with_context(skip_temp_processing=True).write({
            'selected_country_id': False,
            'tmp_country_name': False,
            'tmp_country_code': False,
        })


class CastingBank(models.Model):
    _name = 'casting.bank'
    _description = 'Bank Master'
    _order = 'name'

    name = fields.Char(string='Bank Name', required=True)

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Bank Master"
        for record in self:
            record.display_name = "Type Group and Subgroup Master"


class CastingSupplierType(models.Model):
    _name = 'casting.supplier.type'
    _description = 'Supplier Type'
    _order = 'code'

    code = fields.Char(string='Type Code', required=True)
    name = fields.Char(string='Type Name', required=True)
    short_code = fields.Char(string='Short Code')
    status = fields.Selection([
        ('Active', 'Active'),
        ('InActive', 'InActive'),
    ], string='Status', default='Active', required=True)

    def action_select_for_edit(self):
        self.ensure_one()
        return {
            'name': 'Edit Supplier Type',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.supplier.type',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_delete_record(self):
        self.ensure_one()
        self.unlink()

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Supplier Type"


class CastingSupplierGroup(models.Model):
    _name = 'casting.supplier.group'
    _description = 'Supplier Group'
    _order = 'code'

    code = fields.Char(string='Group Code', required=True)
    name = fields.Char(string='Group Name', required=True)
    short_code = fields.Char(string='Short Code')
    status = fields.Selection([
        ('Active', 'Active'),
        ('InActive', 'InActive'),
    ], string='Status', default='Active', required=True)

    def action_select_for_edit(self):
        self.ensure_one()
        return {
            'name': 'Edit Supplier Group',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.supplier.group',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_delete_record(self):
        self.ensure_one()
        self.unlink()

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Supplier Group"


class CastingSupplierSubgroup(models.Model):
    _name = 'casting.supplier.subgroup'
    _description = 'Supplier Subgroup'
    _order = 'code'

    code = fields.Char(string='SubGroup Code', required=True)
    name = fields.Char(string='SubGroup Name', required=True)
    group_id = fields.Many2one('casting.supplier.group', string='Group Name', required=True, ondelete='cascade')
    short_code = fields.Char(string='Short Code')
    status = fields.Selection([
        ('Active', 'Active'),
        ('InActive', 'InActive'),
    ], string='Status', default='Active', required=True)

    def action_select_for_edit(self):
        self.ensure_one()
        return {
            'name': 'Edit Supplier Subgroup',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.supplier.subgroup',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_delete_record(self):
        self.ensure_one()
        self.unlink()

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Supplier Subgroup"


class CastingCountry(models.Model):
    _name = 'casting.country'
    _description = 'Country'
    _order = 'name'

    name = fields.Char(string='Country Name', required=True)
    code = fields.Char(string='Country Code', required=True)

    def action_select_for_edit(self):
        self.ensure_one()
        return {
            'name': 'Edit Country',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.country',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_delete_record(self):
        self.ensure_one()
        self.unlink()

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Country"


class CastingState(models.Model):
    _name = 'casting.state'
    _description = 'State'
    _order = 'name'

    name = fields.Char(string='State Name', required=True)
    code = fields.Char(string='State Code', required=True)
    country_id = fields.Many2one('casting.country', string='Country', ondelete='cascade')

    def action_select_for_edit(self):
        self.ensure_one()
        return {
            'name': 'Edit State',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.state',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_delete_record(self):
        self.ensure_one()
        self.unlink()

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "State"


class CastingCity(models.Model):
    _name = 'casting.city'
    _description = 'City'
    _order = 'name'

    name = fields.Char(string='City Name', required=True)
    state_id = fields.Many2one('casting.state', string='State', ondelete='cascade')
    country_id = fields.Many2one('casting.country', string='Country', ondelete='cascade')

    def action_select_for_edit(self):
        self.ensure_one()
        return {
            'name': 'Edit City',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.city',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_delete_record(self):
        self.ensure_one()
        self.unlink()

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "City"


class CastingStateCityConfig(models.Model):
    _name = 'casting.state.city.config'
    _description = 'State City Configuration'

    # Temporary fields for inputs (City Tab)
    tmp_city_country_id = fields.Many2one('casting.country', string='Country')
    tmp_city_state_id = fields.Many2one('casting.state', string='State', domain="[('country_id', '=', tmp_city_country_id)]")
    tmp_city_name = fields.Char(string='City Name')
    selected_city_id = fields.Many2one('casting.city', string='Selected City')

    # Temporary fields for inputs (State Tab)
    tmp_state_country_id = fields.Many2one('casting.country', string='Country')
    tmp_state_name = fields.Char(string='State Name')
    tmp_state_code = fields.Char(string='State Code')
    selected_state_id = fields.Many2one('casting.state', string='Selected State')

    # Temporary fields for inputs (Country Tab)
    tmp_country_name = fields.Char(string='Country Name')
    tmp_country_code = fields.Char(string='Country Code')
    selected_country_id = fields.Many2one('casting.country', string='Selected Country')

    # Lists of records
    city_ids = fields.One2many('casting.city', compute='_compute_city_ids', string='Cities')
    state_ids = fields.One2many('casting.state', compute='_compute_state_ids', string='States')
    country_ids = fields.One2many('casting.country', compute='_compute_country_ids', string='Countries')

    def _compute_city_ids(self):
        for record in self:
            record.city_ids = self.env['casting.city'].search([])

    def _compute_state_ids(self):
        for record in self:
            record.state_ids = self.env['casting.state'].search([])

    def _compute_country_ids(self):
        for record in self:
            record.country_ids = self.env['casting.country'].search([])

    def _compute_display_name(self):
        for record in self:
            record.display_name = "State City Master"

    def write(self, vals):
        if self.env.context.get('skip_temp_processing'):
            return super(CastingStateCityConfig, self).write(vals)
        res = super(CastingStateCityConfig, self.with_context(skip_temp_processing=True)).write(vals)
        self._process_temp_fields()
        return res

    def _process_temp_fields(self):
        for record in self:
            # City Tab
            if record.tmp_city_name:
                if record.selected_city_id:
                    record.selected_city_id.write({
                        'name': record.tmp_city_name,
                        'state_id': record.tmp_city_state_id.id if record.tmp_city_state_id else False,
                        'country_id': record.tmp_city_country_id.id if record.tmp_city_country_id else False,
                    })
                else:
                    self.env['casting.city'].create({
                        'name': record.tmp_city_name,
                        'state_id': record.tmp_city_state_id.id if record.tmp_city_state_id else False,
                        'country_id': record.tmp_city_country_id.id if record.tmp_city_country_id else False,
                    })
                record.with_context(skip_temp_processing=True).write({
                    'selected_city_id': False,
                    'tmp_city_name': False,
                    'tmp_city_state_id': False,
                    'tmp_city_country_id': False,
                })

            # State Tab
            if record.tmp_state_name and record.tmp_state_code:
                if record.selected_state_id:
                    record.selected_state_id.write({
                        'name': record.tmp_state_name,
                        'code': record.tmp_state_code,
                        'country_id': record.tmp_state_country_id.id if record.tmp_state_country_id else False,
                    })
                else:
                    self.env['casting.state'].create({
                        'name': record.tmp_state_name,
                        'code': record.tmp_state_code,
                        'country_id': record.tmp_state_country_id.id if record.tmp_state_country_id else False,
                    })
                record.with_context(skip_temp_processing=True).write({
                    'selected_state_id': False,
                    'tmp_state_name': False,
                    'tmp_state_code': False,
                    'tmp_state_country_id': False,
                })

            # Country Tab
            if record.tmp_country_name and record.tmp_country_code:
                if record.selected_country_id:
                    record.selected_country_id.write({
                        'name': record.tmp_country_name,
                        'code': record.tmp_country_code,
                    })
                else:
                    self.env['casting.country'].create({
                        'name': record.tmp_country_name,
                        'code': record.tmp_country_code,
                    })
                record.with_context(skip_temp_processing=True).write({
                    'selected_country_id': False,
                    'tmp_country_name': False,
                    'tmp_country_code': False,
                })

    # Action methods for City tab
    def action_add_city(self):
        self.ensure_one()
        self._process_temp_fields()

    def action_cancel_city(self):
        self.ensure_one()
        self.with_context(skip_temp_processing=True).write({
            'selected_city_id': False,
            'tmp_city_name': False,
            'tmp_city_state_id': False,
            'tmp_city_country_id': False,
        })

    # Action methods for State tab
    def action_add_state(self):
        self.ensure_one()
        self._process_temp_fields()

    def action_cancel_state(self):
        self.ensure_one()
        self.with_context(skip_temp_processing=True).write({
            'selected_state_id': False,
            'tmp_state_name': False,
            'tmp_state_code': False,
            'tmp_state_country_id': False,
        })

    # Action methods for Country tab
    def action_add_country(self):
        self.ensure_one()
        self._process_temp_fields()

    def action_cancel_country(self):
        self.ensure_one()
        self.with_context(skip_temp_processing=True).write({
            'selected_country_id': False,
            'tmp_country_name': False,
            'tmp_country_code': False,
        })


class CastingBank(models.Model):
    _name = 'casting.bank'
    _description = 'Bank Master'
    _order = 'name'

    name = fields.Char(string='Bank Name', required=True)

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Bank Master"


class ResPartnerBank(models.Model):
    _inherit = 'res.partner.bank'

    casting_bank_id = fields.Many2one('casting.bank', string='Bank Name')
    branch_name = fields.Char(string='Branch Name')
    ifsc_code = fields.Char(string='IFSC Code')
    micr_no = fields.Char(string='MICR No')
    casting_city_id = fields.Many2one('casting.city', string='City')
    casting_state_id = fields.Many2one('casting.state', string='State')
    casting_country_id = fields.Many2one('casting.country', string='Country')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # Sync Bank Name
            if vals.get('casting_bank_id') and not vals.get('bank_id'):
                casting_bank = self.env['casting.bank'].browse(vals['casting_bank_id'])
                res_bank = self.env['res.bank'].search([('name', '=ilike', casting_bank.name)], limit=1)
                if not res_bank:
                    res_bank = self.env['res.bank'].create({'name': casting_bank.name})
                vals['bank_id'] = res_bank.id
            elif vals.get('bank_id') and not vals.get('casting_bank_id'):
                res_bank = self.env['res.bank'].browse(vals['bank_id'])
                casting_bank = self.env['casting.bank'].search([('name', '=ilike', res_bank.name)], limit=1)
                if not casting_bank:
                    casting_bank = self.env['casting.bank'].create({'name': res_bank.name})
                vals['casting_bank_id'] = casting_bank.id

            # Sync IFSC / Clearing Number
            if vals.get('ifsc_code') and not vals.get('clearing_number'):
                vals['clearing_number'] = vals['ifsc_code']
            elif vals.get('clearing_number') and not vals.get('ifsc_code'):
                vals['ifsc_code'] = vals['clearing_number']
        return super(ResPartnerBank, self).create(vals_list)

    def write(self, vals):
        # Sync Bank Name
        if 'casting_bank_id' in vals and 'bank_id' not in vals:
            if vals.get('casting_bank_id'):
                casting_bank = self.env['casting.bank'].browse(vals['casting_bank_id'])
                res_bank = self.env['res.bank'].search([('name', '=ilike', casting_bank.name)], limit=1)
                if not res_bank:
                    res_bank = self.env['res.bank'].create({'name': casting_bank.name})
                vals['bank_id'] = res_bank.id
            else:
                vals['bank_id'] = False
        elif 'bank_id' in vals and 'casting_bank_id' not in vals:
            if vals.get('bank_id'):
                res_bank = self.env['res.bank'].browse(vals['bank_id'])
                casting_bank = self.env['casting.bank'].search([('name', '=ilike', res_bank.name)], limit=1)
                if not casting_bank:
                    casting_bank = self.env['casting.bank'].create({'name': res_bank.name})
                vals['casting_bank_id'] = casting_bank.id
            else:
                vals['casting_bank_id'] = False

        # Sync IFSC / Clearing Number
        if 'ifsc_code' in vals and 'clearing_number' not in vals:
            vals['clearing_number'] = vals['ifsc_code']
        elif 'clearing_number' in vals and 'ifsc_code' not in vals:
            vals['ifsc_code'] = vals['clearing_number']

        return super(ResPartnerBank, self).write(vals)

    @api.onchange('casting_bank_id')
    def _onchange_casting_bank_id(self):
        if self.casting_bank_id:
            bank_name = self.casting_bank_id.name
            res_bank = self.env['res.bank'].search([('name', '=ilike', bank_name)], limit=1)
            if not res_bank:
                res_bank = self.env['res.bank'].create({'name': bank_name})
            if self.bank_id != res_bank:
                self.bank_id = res_bank.id
        else:
            if self.bank_id:
                self.bank_id = False

    @api.onchange('bank_id')
    def _onchange_bank_id(self):
        if self.bank_id:
            bank_name = self.bank_id.name
            casting_bank = self.env['casting.bank'].search([('name', '=ilike', bank_name)], limit=1)
            if not casting_bank:
                casting_bank = self.env['casting.bank'].create({'name': bank_name})
            if self.casting_bank_id != casting_bank:
                self.casting_bank_id = casting_bank.id
        else:
            if self.casting_bank_id:
                self.casting_bank_id = False

    @api.onchange('ifsc_code')
    def _onchange_ifsc_code(self):
        if self.ifsc_code:
            if self.clearing_number != self.ifsc_code:
                self.clearing_number = self.ifsc_code
        else:
            if self.clearing_number:
                self.clearing_number = False

    @api.onchange('clearing_number')
    def _onchange_clearing_number(self):
        if self.clearing_number:
            if self.ifsc_code != self.clearing_number:
                self.ifsc_code = self.clearing_number
        else:
            if self.ifsc_code:
                self.ifsc_code = False
