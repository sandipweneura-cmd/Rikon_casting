# -*- coding: utf-8 -*-
from odoo import fields, models, api
from odoo.exceptions import UserError


class ProductSupplierinfo(models.Model):
    """Inherit product.supplierinfo to ensure product_name and product_code
    are treated as simple plain Char fields with no automatic fallback to the
    product template's name/code.

    When these fields are False/None in the database, Odoo's frontend widget
    falls back to displaying the product template's name and code. By always
    setting them to an empty string "", we prevent that fallback while keeping
    the fields editable by the user."""
    _inherit = 'product.supplierinfo'

    product_name = fields.Char(
        'Vendor Product Name',
        default=False,
        help="Vendor-specific product name. Leave empty to keep blank.")
    product_code = fields.Char(
        'Vendor Product Code',
        default=False,
        help="Vendor-specific product code. Leave empty to keep blank.")

    @api.model_create_multi
    def create(self, vals_list):
        """Ensure product_name and product_code are empty string, not False."""
        for vals in vals_list:
            if not vals.get('product_name'):
                vals['product_name'] = ''
            if not vals.get('product_code'):
                vals['product_code'] = ''
        return super().create(vals_list)

    def write(self, vals):
        """Ensure product_name and product_code are never set back to False."""
        if 'product_name' in vals and not vals['product_name']:
            vals['product_name'] = ''
        if 'product_code' in vals and not vals['product_code']:
            vals['product_code'] = ''
        return super().write(vals)

class CastingPurchaseStore(models.Model):
    _name = 'casting.purchase.store'
    _description = 'Purchase Store'
    _order = 'name'

    name = fields.Char(string='Store Name', required=True)

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name


class HrDepartment(models.Model):
    _inherit = 'hr.department'

    def action_select_for_edit(self):
        self.ensure_one()
        return {
            'name': 'Edit Department',
            'type': 'ir.actions.act_window',
            'res_model': 'hr.department',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_delete_record(self):
        self.ensure_one()
        config_id = self.env.context.get('active_id')
        self.unlink()
        if config_id:
            config = self.env['casting.department.config'].browse(config_id)
            if config.exists():
                config.write({'selected_dept_id': False, 'tmp_dept_name': False})
                return {
                    'name': 'Department Master',
                    'type': 'ir.actions.act_window',
                    'res_model': 'casting.department.config',
                    'view_mode': 'form',
                    'res_id': config.id,
                    'target': 'new',
                }



class ProductTemplate(models.Model):
    _inherit = 'product.template'

    item_name = fields.Char(string='Item Name', related='name', readonly=True)
    code = fields.Char(string='Item Code')
    item_type_id = fields.Many2one('casting.supplier.type', string='Item Type', domain="[('status', '=', 'Active')]")
    item_group_id = fields.Many2one('casting.supplier.group', string='Item Group', domain="[('status', '=', 'Active')]")
    item_subgroup_id = fields.Many2one('casting.supplier.subgroup', string='Item Subgroup', domain="[('status', '=', 'Active'), ('group_id', '=', item_group_id)]")
    short_code = fields.Char(string='Short Code')
    casting_uom_id = fields.Many2one('uom.uom', string='Unit of Measure')
    sec_uom_id = fields.Many2one('uom.uom', string='Secondary Unit of Measure')
    conversion_ratio = fields.Float(string='Conversion Ratio')


    @api.onchange('code')
    def _compute_default_code(self):
        for record in self:
            record.default_code = record.code

    @api.onchange('default_code')
    def _compute_code(self):
        for record in self:
            record.code = record.default_code

    def _register_hook(self):
        super(ProductTemplate, self)._register_hook()
        self.env.cr.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'casting_uom'
            )
        """)
        if self.env.cr.fetchone()[0]:
            self.env.cr.execute("SELECT id, name, uqc, whole_number FROM casting_uom")
            old_uoms = self.env.cr.dictfetchall()
            
            uom_map = {}
            for old in old_uoms:
                name = old['name']
                uom = self.env['uom.uom'].search([('name', '=ilike', name)], limit=1)
                if uom:
                    uom_map[old['id']] = uom.id
                else:
                    vals = {
                        'name': name,
                        'relative_factor': 1.0,
                        'active': True,
                    }
                    if name.lower() == 'minutes':
                        hours_uom = self.env['uom.uom'].search([('name', '=ilike', 'Hours')], limit=1)
                        if hours_uom:
                            vals['relative_uom_id'] = hours_uom.id
                            vals['relative_factor'] = 0.01667
                    
                    new_uom = self.env['uom.uom'].create(vals)
                    uom_map[old['id']] = new_uom.id
            
            for old_id, new_id in uom_map.items():
                self.env.cr.execute("UPDATE product_template SET casting_uom_id = %s WHERE casting_uom_id = %s", (new_id, old_id))
                self.env.cr.execute("UPDATE product_template SET sec_uom_id = %s WHERE sec_uom_id = %s", (new_id, old_id))
                
                self.env.cr.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'casting_chill')")
                if self.env.cr.fetchone()[0]:
                    self.env.cr.execute("UPDATE casting_chill SET uom_id = %s WHERE uom_id = %s", (new_id, old_id))
                    
                self.env.cr.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'casting_moldbox')")
                if self.env.cr.fetchone()[0]:
                    self.env.cr.execute("UPDATE casting_moldbox SET uom_id = %s WHERE uom_id = %s", (new_id, old_id))
                    
                self.env.cr.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'casting_equipment')")
                if self.env.cr.fetchone()[0]:
                    self.env.cr.execute("UPDATE casting_equipment SET uom_id = %s WHERE uom_id = %s", (new_id, old_id))
            
            self.env.cr.execute("DROP TABLE casting_uom CASCADE")
    
    # Checkboxes
    charging_material = fields.Boolean(string='Charging Material')
    bought_out_item = fields.Boolean(string='Bought Out Item')
    molding_material = fields.Boolean(string='Molding Material')
    issue_as_consumed = fields.Boolean(string='Issue as Consumed')
    item_parameter_ids = fields.One2many('casting.item.parameter', 'product_tmpl_id', string='Item Parameters')
    has_parameters = fields.Boolean(compute='_compute_has_parameters', string='Has Parameters')
    
    # Stock levels & other details
    min_stock_level = fields.Float(string='Min Stock Level')
    max_stock_level = fields.Float(string='Max Stock Level')
    non_consumable = fields.Boolean(string='Non Consumable')
    order_lead_time = fields.Integer(string='Order Lead Time (Days)')
    min_order_qty = fields.Float(string='Min Order Qty')
    remarks = fields.Text(string='Remarks')
    
    store_id = fields.Many2one('casting.purchase.store', string='Store')
    location = fields.Char(string='Location')
    std_packing = fields.Char(string='Std Packing')
    
    # Tolerance
    tolerance_type = fields.Selection([
        ('plus_minus', '+/-'),
        ('plus', '+'),
        ('minus', '-')
    ], string='Tolerance Type', default='plus_minus')
    tolerance_value = fields.Float(string='Tolerance Value', default=0.0)
    tolerance_unit = fields.Selection([
        ('percentage', '(%)'),
        ('nos', 'Nos')
    ], string='Tolerance Unit', default='percentage')
    
    shelf_life = fields.Integer(string='Shelf Life(In Days)')
    hsn_code = fields.Char(string='HSN Code')
    msds_required = fields.Boolean(string='MSDS Required')
    msds_file = fields.Binary(string='MSDS File', attachment=True)
    msds_filename = fields.Char(string='MSDS Filename')
    accident_instructions = fields.Text(string='Accidental Consumption / First Aid Measures')
    msds_attachment_id = fields.Many2one('ir.attachment', string='MSDS Attachment', ondelete='set null')
    msds_attachment_ids = fields.Many2many('ir.attachment', 'product_template_msds_attachment_rel', 'template_id', 'attachment_id', string='MSDS Documents')
    
    # Dimensional Details (Dim. Details Tab)
    length = fields.Float(string='Length')
    width = fields.Float(string='Width')
    height = fields.Float(string='Height')
    od = fields.Float(string='OD(Outer Dimension)')
    id_dim = fields.Float(string='ID(Inner Dimension)')
    
    # Ref. Doc Tab
    ref_doc_desc = fields.Text(string='Reference Document Details')
    attachment_ids = fields.Many2many('ir.attachment', string='Reference Documents')

    supplier_ids = fields.Many2many('res.partner', 'product_template_supplier_rel', 'template_id', 'supplier_id', string='Supplier Name', domain="[('supplier_ok', '=', True)]")
    department_ids = fields.Many2many('hr.department', 'product_template_department_rel', 'template_id', 'department_id', string='Departments')

    @api.onchange('supplier_ids')
    def _onchange_supplier_ids(self):
        if self.env.context.get('skip_supplier_seller_sync'):
            return
        commands = []
        existing_partners = self.seller_ids.mapped('partner_id')
        for line in self.seller_ids:
            if line.partner_id not in self.supplier_ids:
                commands.append((2, line.id))
        for partner in (self.supplier_ids - existing_partners):
            commands.append((0, 0, {
                'partner_id': partner.id,
                'price': self.standard_price or 0.0,
            }))
        if commands:
            self.seller_ids = commands

    @api.onchange('seller_ids')
    def _onchange_seller_ids(self):
        if self.env.context.get('skip_supplier_seller_sync'):
            return
        partners = self.seller_ids.mapped('partner_id')
        if self.supplier_ids != partners:
            self.supplier_ids = [(6, 0, partners.ids)]

    @api.model_create_multi
    def create(self, vals_list):
        records = super(ProductTemplate, self).create(vals_list)
        for record, vals in zip(records, vals_list):
            if 'supplier_ids' in vals or 'seller_ids' in vals:
                record = record.with_context(skip_supplier_seller_sync=True)
                existing_partners = record.seller_ids.mapped('partner_id')
                desired_partners = record.supplier_ids
                all_partners = existing_partners | desired_partners
                to_add = all_partners - existing_partners
                if to_add:
                    self.env['product.supplierinfo'].create([
                        {'product_tmpl_id': record.id, 'partner_id': partner.id, 'price': record.standard_price or 0.0}
                        for partner in to_add
                    ])
                if record.supplier_ids != all_partners:
                    record.supplier_ids = [(6, 0, all_partners.ids)]
        return records

    def write(self, vals):
        if self.env.context.get('skip_supplier_seller_sync'):
            return super(ProductTemplate, self).write(vals)
            
        res = super(ProductTemplate, self).write(vals)
        for record in self:
            if 'msds_required' in vals and not vals.get('msds_required'):
                if record.msds_attachment_ids:
                    attachments = record.msds_attachment_ids
                    record.with_context(skip_supplier_seller_sync=True).write({
                        'msds_attachment_ids': [(5, 0)],
                    })
                    attachments.unlink()

        if 'supplier_ids' in vals or 'seller_ids' in vals:
            self = self.with_context(skip_supplier_seller_sync=True)
            for record in self:
                if 'supplier_ids' in vals and not 'seller_ids' in vals:
                    existing_partners = record.seller_ids.mapped('partner_id')
                    desired_partners = record.supplier_ids
                    to_add = desired_partners - existing_partners
                    if to_add:
                        self.env['product.supplierinfo'].create([
                            {'product_tmpl_id': record.id, 'partner_id': partner.id, 'price': record.standard_price or 0.0}
                            for partner in to_add
                        ])
                    to_remove = existing_partners - desired_partners
                    if to_remove:
                        record.seller_ids.filtered(lambda s: s.partner_id in to_remove).unlink()
                elif 'seller_ids' in vals and not 'supplier_ids' in vals:
                    current_partners = record.seller_ids.mapped('partner_id')
                    if record.supplier_ids != current_partners:
                        record.supplier_ids = [(6, 0, current_partners.ids)]
                else:
                    existing_partners = record.seller_ids.mapped('partner_id')
                    desired_partners = record.supplier_ids
                    to_add = desired_partners - existing_partners
                    if to_add:
                        self.env['product.supplierinfo'].create([
                            {'product_tmpl_id': record.id, 'partner_id': partner.id, 'price': record.standard_price or 0.0}
                            for partner in to_add
                        ])
                    to_remove = existing_partners - desired_partners
                    if to_remove:
                        record.seller_ids.filtered(lambda s: s.partner_id in to_remove).unlink()
        return res

    def action_add_department(self):
        wizard = self.env['casting.department.config'].create({
            'product_tmpl_id': self.id if self.id else False,
        })
        return {
            'name': 'Department Master',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.department.config',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new',
        }

    def action_add_supplier(self):
        wizard = self.env['casting.supplier.config.wizard'].create({
            'product_tmpl_id': self.id if self.id else False,
        })
        return {
            'name': 'Create Supplier',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.supplier.config.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new',
        }

    def action_view_registers(self):
        return {
            'name': 'Purchase Item Register',
            'type': 'ir.actions.act_window',
            'res_model': 'product.template',
            'view_mode': 'list,form',
            'domain': [('purchase_ok', '=', True)],
            'target': 'current',
        }

    @api.depends('item_parameter_ids')
    def _compute_has_parameters(self):
        for record in self:
            record.has_parameters = len(record.item_parameter_ids) > 0

    def action_add_item_parameter(self):
        self.ensure_one()
        # Only add a new line if there isn't already an empty row
        empty_lines = self.item_parameter_ids.filtered(lambda l: not l.name)
        if not empty_lines:
            self.write({
                'item_parameter_ids': [(0, 0, {'selected': True, 'name': ''})]
            })
        return True


class CastingDepartmentConfig(models.TransientModel):
    _name = 'casting.department.config'
    _description = 'Department Configuration Wizard'

    product_tmpl_id = fields.Many2one('product.template', string='Purchase Item')
    equipment_id = fields.Many2one('casting.equipment', string='Equipment')

    # Temp fields for input
    tmp_dept_name = fields.Char(string='Department Name')
    selected_dept_id = fields.Many2one('hr.department', string='Selected Dept')

    # Computed list of all departments
    department_ids = fields.Many2many('hr.department', compute='_compute_department_ids', string='Departments')

    def _compute_department_ids(self):
        for record in self:
            record.department_ids = self.env['hr.department'].search([], order='name')

    def _compute_display_name(self):
        for record in self:
            record.display_name = "Department Master"

    def write(self, vals):
        if self.env.context.get('skip_temp_processing'):
            return super(CastingDepartmentConfig, self).write(vals)
        res = super(CastingDepartmentConfig, self.with_context(skip_temp_processing=True)).write(vals)
        self._process_temp_fields()
        return res

    def _process_temp_fields(self):
        for record in self:
            if record.tmp_dept_name:
                if record.selected_dept_id:
                    record.selected_dept_id.write({'name': record.tmp_dept_name})
                else:
                    new_dept = self.env['hr.department'].create({'name': record.tmp_dept_name})
                    if record.product_tmpl_id:
                        record.product_tmpl_id.department_ids = [(4, new_dept.id)]
                    if record.equipment_id:
                        record.equipment_id.department_ids = [(4, new_dept.id)]
                record.with_context(skip_temp_processing=True).write({
                    'tmp_dept_name': False,
                    'selected_dept_id': False
                })

    def action_save_dept(self):
        self.ensure_one()
        self._process_temp_fields()
        return {
            'name': 'Department Master',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.department.config',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_cancel_dept(self):
        self.ensure_one()
        self.with_context(skip_temp_processing=True).write({
            'tmp_dept_name': False,
            'selected_dept_id': False
        })
        return {
            'name': 'Department Master',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.department.config',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_edit_dept(self):
        self.ensure_one()
        self.write({'tmp_dept_name': self.selected_dept_id.name})
        return {
            'name': 'Department Master',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.department.config',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_delete_dept(self):
        self.ensure_one()
        if self.selected_dept_id:
            self.selected_dept_id.unlink()
        self.write({'tmp_dept_name': False, 'selected_dept_id': False})
        return {
            'name': 'Department Master',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.department.config',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }



class CastingSupplierConfigWizard(models.TransientModel):
    _name = 'casting.supplier.config.wizard'
    _description = 'Supplier Creation Wizard'

    product_tmpl_id = fields.Many2one('product.template', string='Purchase Item')
    equipment_id = fields.Many2one('casting.equipment', string='Equipment')
    name = fields.Char(string='Supplier Name', required=True)

    def action_save_supplier(self):
        self.ensure_one()
        new_supplier = self.env['res.partner'].create({'name': self.name, 'supplier_ok': True, 'is_company': True})
        if self.product_tmpl_id:
            self.product_tmpl_id.supplier_ids = [(4, new_supplier.id)]
        if self.equipment_id:
            self.equipment_id.supplier_ids = [(4, new_supplier.id)]
        return {'type': 'ir.actions.act_window_close'}


class CastingItemParameter(models.Model):
    _name = 'casting.item.parameter'
    _description = 'Casting Item Parameter'
    _order = 'id'

    product_tmpl_id = fields.Many2one('product.template', string='Product Template', ondelete='cascade')
    selected = fields.Boolean(string='Selected', default=True)
    name = fields.Char(string='Parameter Name')

    def action_toggle_selected(self):
        self.ensure_one()
        self.selected = not self.selected
        return True


class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    department_id = fields.Many2one('hr.department', string='Department')
    employee_id = fields.Many2one('hr.employee', string='Employee', domain="[('department_id', '=', department_id)]")

    @api.onchange('department_id')
    def _onchange_department_id(self):
        if self.department_id and self.employee_id and self.employee_id.department_id != self.department_id:
            self.employee_id = False


class AccountMove(models.Model):
    _inherit = 'account.move'

    def action_open_bill(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'current',
        }


