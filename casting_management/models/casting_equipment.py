# -*- coding: utf-8 -*-
from odoo import fields, models, api, tools

class CastingCapacityUnit(models.Model):
    _name = 'casting.capacity.unit'
    _description = 'Equipment Capacity Unit'
    _order = 'name'

    name = fields.Char(string='Capacity Unit', required=True)

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Capacity Unit"


class CastingWorkCenter(models.Model):
    _name = 'casting.work.center'
    _description = 'Work Center'
    _order = 'name'

    name = fields.Char(string='Work Center', required=True)

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Work Center Master"


class CastingMasterItem(models.Model):
    _name = 'casting.master.item'
    _description = 'Casting Master Item View'
    _auto = False
    _table = 'casting_master_item'
    _order = 'name'

    name = fields.Char(string='Item Name')
    code = fields.Char(string='Item Code')

    # def init(self):
    #     tools.drop_view_if_exists(self.env.cr, self._table)
    #     self.env.cr.execute("""
    #         SELECT 1 FROM information_schema.columns
    #         WHERE table_name = 'product_template' AND column_name = 'code'
    #     """)
    #     code_column = "code" if self.env.cr.fetchone() else "default_code"
    #     self.env.cr.execute(f"""
    #         CREATE or REPLACE VIEW {self._table} AS (
    #             WITH union_query AS (
    #                 SELECT COALESCE(name->>'en_US', (SELECT value FROM jsonb_each_text(name) LIMIT 1)) as name, {code_column} as code FROM product_template WHERE name IS NOT NULL AND {code_column} IS NOT NULL AND purchase_ok = True
    #                 UNION
    #                 SELECT name as name, name as code FROM casting_moldbox_set WHERE name IS NOT NULL
    #                 UNION
    #                 SELECT name as name, name as code FROM casting_pattern WHERE name IS NOT NULL
    #                 UNION
    #                 SELECT name as name, code as code FROM casting_equipment WHERE name IS NOT NULL AND code IS NOT NULL
    #                 UNION
    #                 SELECT name as name, short_code as code FROM casting_furnace WHERE name IS NOT NULL AND short_code IS NOT NULL
    #             )
    #             SELECT
    #                 row_number() OVER () as id,
    #                 name as name,
    #                 code as code
    #             FROM union_query
    #         )
    #     """)

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Item"


class CastingMasterItemCode(models.Model):
    _name = 'casting.master.item.code'
    _description = 'Casting Master Item Code View'
    _auto = False
    _table = 'casting_master_item'
    _order = 'code'

    name = fields.Char(string='Item Name')
    code = fields.Char(string='Item Code')

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.code or "Code"


class CastingEquipment(models.Model):
    _name = 'casting.equipment'
    _description = 'Equipment Master'
    _order = 'name'

    # Derive From fields
    derive_from_code_id = fields.Many2one('casting.equipment', string='Equipment Code')
    derive_from_name_id = fields.Many2one('casting.equipment', string='Equipment Name')

    # Equipment Detail fields
    name = fields.Char(string='Equipment Name', required=True)
    code = fields.Char(string='Equipment Code', required=True)
    category = fields.Selection([
        ('MACHINES', 'MACHINES'),
        ('JIG/FIXTURE', 'JIG/FIXTURE'),
        ('INSTRUMENTS TOOLS AND INSERTS', 'INSTRUMENTS TOOLS AND INSERTS'),
        ('OTHERS', 'OTHERS'),
    ], string='Equipment Category', required=True)
    location = fields.Char(string='Equipment Location')
    purchase_date = fields.Date(string='Purchase Date', default=fields.Date.context_today)
    purchase_rate = fields.Float(string='Purchase Rate')
    brand = fields.Char(string='Equipment Brand')
    capacity = fields.Char(string='Capacity')
    capacity_uom_id = fields.Many2one('casting.capacity.unit', string='Capacity Unit')
    calibration_frequency = fields.Integer(string='Calibration Frequency')
    remind_before_days = fields.Integer(string='Remind Me Before (Days)')
    model = fields.Char(string='Equipment Model')
    work_center_id = fields.Many2one('casting.work.center', string='Work Center')
    specification = fields.Char(string='Specification')
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure')
    remarks = fields.Text(string='Remarks')
    ref_doc_desc = fields.Text(string='Reference Document Details')
    attachment_ids = fields.Many2many('ir.attachment', string='Reference Documents')
    store_id = fields.Many2one('casting.purchase.store', string='Store')

    # Many2many selections
    supplier_ids = fields.Many2many('res.partner', 'casting_equipment_supplier_rel', 'equipment_id', 'supplier_id', string='Supplier Name', domain="[('supplier_ok', '=', True)]")
    department_ids = fields.Many2many('hr.department', 'casting_equipment_department_rel', 'equipment_id', 'department_id', string='Departments')

    # Part Details line One2many
    part_line_ids = fields.One2many('casting.equipment.line', 'equipment_id', string='Part Details')

    # Temporary entry fields for Part Details inline insertion
    tmp_item_name_id = fields.Many2one('casting.master.item', string='Item Name')
    tmp_item_code_id = fields.Many2one('casting.master.item.code', string='Item Code')
    tmp_qty = fields.Float(string='No Of Qty')
    tmp_is_critical = fields.Boolean(string='Is Critical', default=False)

    @api.depends('code', 'name')
    def _compute_display_name(self):
        for record in self:
            record.display_name = f"[{record.code}] {record.name}" if record.code else (record.name or "Equipment Master")

    @api.model
    def _name_search(self, name, domain=None, operator='ilike', limit=100, order=None):
        domain = domain or []
        if name:
            domain = ['|', ('code', operator, name), ('name', operator, name)] + domain
        return self._search(domain, limit=limit, order=order)

    @api.onchange('derive_from_code_id')
    def _onchange_derive_from_code_id(self):
        if self.derive_from_code_id:
            self.derive_from_name_id = self.derive_from_code_id
            self._copy_from_derived(self.derive_from_code_id)

    @api.onchange('derive_from_name_id')
    def _onchange_derive_from_name_id(self):
        if self.derive_from_name_id:
            self.derive_from_code_id = self.derive_from_name_id
            self._copy_from_derived(self.derive_from_name_id)

    def _copy_from_derived(self, equipment):
        self.name = equipment.name
        self.code = equipment.code
        self.category = equipment.category
        self.location = equipment.location
        self.purchase_date = equipment.purchase_date
        self.purchase_rate = equipment.purchase_rate
        self.brand = equipment.brand
        self.capacity = equipment.capacity
        self.capacity_uom_id = equipment.capacity_uom_id
        self.calibration_frequency = equipment.calibration_frequency
        self.remind_before_days = equipment.remind_before_days
        self.model = equipment.model
        self.work_center_id = equipment.work_center_id
        self.specification = equipment.specification
        self.remarks = equipment.remarks
        self.ref_doc_desc = equipment.ref_doc_desc
        self.uom_id = equipment.uom_id
        self.store_id = equipment.store_id
        self.supplier_ids = [(6, 0, equipment.supplier_ids.ids)]
        self.department_ids = [(6, 0, equipment.department_ids.ids)]
        
        # Copy part lines
        self.part_line_ids = [(5, 0, 0)]
        new_lines = []
        for line in equipment.part_line_ids:
            new_lines.append((0, 0, {
                'item_name': line.item_name,
                'item_code': line.item_code,
                'qty': line.qty,
                'is_critical': line.is_critical,
            }))
        self.part_line_ids = new_lines

    @api.onchange('tmp_item_name_id')
    def _onchange_tmp_item_name_id(self):
        if self.tmp_item_name_id:
            # Find matching code record
            code_rec = self.env['casting.master.item.code'].search([('code', '=', self.tmp_item_name_id.code)], limit=1)
            self.tmp_item_code_id = code_rec
        else:
            self.tmp_item_code_id = False

    @api.onchange('tmp_item_code_id')
    def _onchange_tmp_item_code_id(self):
        if self.tmp_item_code_id:
            # Find matching name record
            name_rec = self.env['casting.master.item'].search([('name', '=', self.tmp_item_code_id.name)], limit=1)
            self.tmp_item_name_id = name_rec
        else:
            self.tmp_item_name_id = False

    def action_add_part_line(self):
        self.ensure_one()
        if not self.tmp_item_name_id or not self.tmp_qty:
            return
        
        # Add the line to the list
        self.part_line_ids = [(0, 0, {
            'item_name': self.tmp_item_name_id.name,
            'item_code': self.tmp_item_name_id.code,
            'qty': self.tmp_qty,
            'is_critical': self.tmp_is_critical,
        })]
        
        # Clear temporary fields
        self.tmp_item_name_id = False
        self.tmp_item_code_id = False
        self.tmp_qty = 0.0
        self.tmp_is_critical = False

    def action_cancel_part_line(self):
        self.ensure_one()
        # Clear temporary fields
        self.tmp_item_name_id = False
        self.tmp_item_code_id = False
        self.tmp_qty = 0.0
        self.tmp_is_critical = False

    def action_view_registers(self):
        return {
            'name': 'Equipment Register',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.equipment',
            'view_mode': 'list,form',
            'target': 'current',
        }

    def action_add_supplier(self):
        wizard = self.env['casting.supplier.config.wizard'].create({
            'equipment_id': self.id if self.id else False,
        })
        return {
            'name': 'Create Supplier',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.supplier.config.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new',
        }

    def action_add_department(self):
        wizard = self.env['casting.department.config'].create({
            'equipment_id': self.id if self.id else False,
        })
        return {
            'name': 'Department Master',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.department.config',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new',
        }


class CastingEquipmentLine(models.Model):
    _name = 'casting.equipment.line'
    _description = 'Casting Equipment Part Detail Line'

    equipment_id = fields.Many2one('casting.equipment', string='Equipment Master', ondelete='cascade')
    item_name = fields.Char(string='Item Name', required=True)
    item_code = fields.Char(string='Item Code')
    qty = fields.Float(string='No of Parts', required=True)
    is_critical = fields.Boolean(string='Critical', default=False)
