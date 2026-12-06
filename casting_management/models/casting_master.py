# -*- coding: utf-8 -*-
from odoo import fields, models, api

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    casting_ok = fields.Boolean(string='Casting')
    temperature = fields.Float(string='Temperature (°C)', default=0.0)
    
    @api.model
    def _auto_init(self):
        self.env.cr.execute("ALTER TABLE product_template ADD COLUMN IF NOT EXISTS cond_of_supply VARCHAR;")
        super(ProductTemplate, self)._auto_init()
    casting_name = fields.Char(string='Item Name', related='name', readonly=True)
    moldbox_ok = fields.Boolean(string='Moldbox Product')

    # Single label field that classifies every product into exactly ONE type.
    # Priority order: Casting > Chill > Core > Pattern > Sand > Purchase > Other
    # This ensures chill/core/pattern/sand products NEVER appear under "Purchase Product"
    # even if purchase_ok=True (which is Odoo's default for all products).
    product_type_label = fields.Selection([
        ('casting',  'Casting Product'),
        ('chill',    'Chill Product'),
        ('core',     'Core Product'),
        ('pattern',  'Pattern Product'),
        ('sand',     'Sand Product'),
        ('charging', 'Charging Product'),
        ('purchase', 'Purchase Product'),
        ('other',    'Other Product'),
    ], string='Product Type', compute='_compute_product_type_label', store=True)

    # Keep these for backward compatibility (existing group-by references)
    casting_ok_label = fields.Selection([
        ('casting',  'Casting Product'),
        ('purchase', 'Purchase Product'),
        ('no',       'No'),
    ], string='Casting Product Group', compute='_compute_casting_ok_label', store=True)

    purchase_ok_label = fields.Selection([
        ('purchase', 'Purchase Product'),
        ('casting',  'Casting Product'),
        ('no',       'No'),
    ], string='Purchase Product Group', compute='_compute_purchase_ok_label', store=True)

    @api.depends('casting_ok', 'chill_ok', 'core_ok', 'pattern_ok', 'sand_ok', 'charging_material', 'purchase_ok')
    def _compute_product_type_label(self):
        for record in self:
            if record.casting_ok:
                record.product_type_label = 'casting'
            elif record.chill_ok:
                record.product_type_label = 'chill'
            elif record.core_ok:
                record.product_type_label = 'core'
            elif record.pattern_ok:
                record.product_type_label = 'pattern'
            elif record.sand_ok:
                record.product_type_label = 'sand'
            elif record.charging_material:
                record.product_type_label = 'charging'
            elif record.purchase_ok:
                record.product_type_label = 'purchase'
            else:
                record.product_type_label = 'other'

    @api.depends('casting_ok', 'purchase_ok')
    def _compute_casting_ok_label(self):
        for record in self:
            if record.casting_ok:
                record.casting_ok_label = 'casting'
            elif record.purchase_ok:
                record.casting_ok_label = 'purchase'
            else:
                record.casting_ok_label = 'no'

    @api.depends('casting_ok', 'purchase_ok')
    def _compute_purchase_ok_label(self):
        for record in self:
            if record.purchase_ok:
                record.purchase_ok_label = 'purchase'
            elif record.casting_ok:
                record.purchase_ok_label = 'casting'
            else:
                record.purchase_ok_label = 'no'

    # def init(self):
    #     super().init()
    #     self.env.cr.execute("""
    #         UPDATE product_template
    #         SET casting_ok_label = CASE
    #             WHEN casting_ok IS TRUE THEN 'casting'
    #             WHEN purchase_ok IS TRUE THEN 'purchase'
    #             ELSE 'no'
    #         END
    #     """)
    #     self.env.cr.execute("""
    #         UPDATE product_template
    #         SET purchase_ok_label = CASE
    #             WHEN purchase_ok IS TRUE THEN 'purchase'
    #             WHEN casting_ok IS TRUE THEN 'casting'
    #             ELSE 'no'
    #         END
    #     """)
    #     # Check if casting checkboxes columns exist before updating product_type_label
    #     self.env.cr.execute("""
    #         SELECT EXISTS (
    #             SELECT FROM information_schema.columns
    #             WHERE table_name = 'product_template' AND column_name = 'chill_ok'
    #         ) AND EXISTS (
    #             SELECT FROM information_schema.columns
    #             WHERE table_name = 'product_template' AND column_name = 'core_ok'
    #         ) AND EXISTS (
    #             SELECT FROM information_schema.columns
    #             WHERE table_name = 'product_template' AND column_name = 'pattern_ok'
    #         ) AND EXISTS (
    #             SELECT FROM information_schema.columns
    #             WHERE table_name = 'product_template' AND column_name = 'sand_ok'
    #         )
    #     """)
    #     if self.env.cr.fetchone()[0]:
    #         self.env.cr.execute("""
    #             UPDATE product_template
    #             SET product_type_label = CASE
    #                 WHEN casting_ok IS TRUE THEN 'casting'
    #                 WHEN chill_ok IS TRUE THEN 'chill'
    #                 WHEN core_ok IS TRUE THEN 'core'
    #                 WHEN pattern_ok IS TRUE THEN 'pattern'
    #                 WHEN sand_ok IS TRUE THEN 'sand'
    #                 WHEN purchase_ok IS TRUE THEN 'purchase'
    #                 ELSE 'other'
    #             END
    #         """)

    def _register_hook(self):
        super(ProductTemplate, self)._register_hook()
        self._migrate_legacy_masters()

    def _migrate_legacy_masters(self):
        cr = self.env.cr

        # Skip legacy migration if any stored column on product_template does not exist yet
        # (prevents crash on registry load before module upgrade creates new columns)
        cr.execute("""
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = current_schema() AND table_name = %s
        """, (self._table,))
        existing_cols = {row[0] for row in cr.fetchall()}
        expected_cols = {
            fname
            for fname, field in self._fields.items()
            if field.store and field.column_type and not field.inherited
        }
        if not expected_cols.issubset(existing_cols):
            return

        # Build legacy mappings to resolve old foreign keys to new product templates
        sand_map = {}
        cr.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'casting_sand_type')")
        if cr.fetchone()[0]:
            cr.execute("SELECT id, name FROM casting_sand_type")
            for old_id, name in cr.fetchall():
                existing_sand = self.search([('name', '=', name), ('sand_ok', '=', True)], limit=1)
                if existing_sand:
                    sand_map[old_id] = existing_sand.id

        pattern_map = {}
        cr.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'casting_pattern')")
        if cr.fetchone()[0]:
            cr.execute("SELECT id, name FROM casting_pattern")
            for old_id, name in cr.fetchall():
                existing_pat = self.search([('default_code', '=', name), ('pattern_ok', '=', True)], limit=1)
                if existing_pat:
                    pattern_map[old_id] = existing_pat.id
        
        # 1. Migrate Chills (casting.chill -> product.template)
        cr.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'casting_chill')")
        if cr.fetchone()[0]:
            cr.execute("SELECT id, code, name, size, remarks FROM casting_chill")
            chills = cr.dictfetchall()
            for chill in chills:
                existing = self.search([('default_code', '=', chill['code'])], limit=1)
                if existing:
                    existing.write({
                        'chill_ok': True,
                        'chill_size': chill['size'],
                        'remarks': chill['remarks'],
                        'type': 'consu',
                    })
                    new_product_id = existing.id
                else:
                    new_product = self.create({
                        'name': chill['name'],
                        'default_code': chill['code'],
                        'chill_ok': True,
                        'chill_size': chill['size'],
                        'remarks': chill['remarks'],
                        'type': 'consu',
                    })
                    new_product_id = new_product.id
                # Update pattern chill line mapping
                cr.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'pattern_chill_line')")
                if cr.fetchone()[0]:
                    cr.execute("UPDATE pattern_chill_line SET chill_id = %s WHERE chill_id = %s", (new_product_id, chill['id']))

        # 2. Migrate Sand Types (casting.sand.type -> product.template)
        cr.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'casting_sand_type')")
        if cr.fetchone()[0]:
            cr.execute("SELECT id, name, sand_category, density, status FROM casting_sand_type")
            sands = cr.dictfetchall()
            for sand in sands:
                status_val = 'unblock' if sand['status'] == 'all' else sand['status']
                existing = self.search([('name', '=', sand['name'])], limit=1)
                if existing:
                    existing.write({
                        'sand_ok': True,
                        'sand_category': sand['sand_category'],
                        'density': sand['density'],
                        'status_sand': status_val,
                        'type': 'consu',
                    })
                    new_product_id = existing.id
                else:
                    new_product = self.create({
                        'name': sand['name'],
                        'sand_ok': True,
                        'sand_category': sand['sand_category'],
                        'density': sand['density'],
                        'status_sand': status_val,
                        'type': 'consu',
                    })
                    new_product_id = new_product.id
                cr.execute("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = 'casting_mold_line_casting_sand_type_rel'
                    )
                """)
                if cr.fetchone()[0]:
                    cr.execute("""
                        UPDATE casting_mold_line_casting_sand_type_rel 
                        SET casting_sand_type_id = %s 
                        WHERE casting_sand_type_id = %s
                    """, (new_product_id, sand['id']))

        # 3. Migrate Cores (casting.core -> product.template)
        cr.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'casting_core')")
        if cr.fetchone()[0]:
            cr.execute("""
                SELECT id, name, pattern_id, sand_type_id, no_of_core_box, no_of_cavity_per_box, 
                       core_production_type, machine_name, core_box_material, core_production_qty, 
                       core_production_hour, loose_pcs_per_box, core_box_life, loose_piece_material, 
                       loose_piece_type, store_id, store_location, remarks 
                FROM casting_core
            """)
            cores = cr.dictfetchall()
            for core in cores:
                existing = self.search([('name', '=', core['name'])], limit=1)
                if existing:
                    existing.write({
                        'core_ok': True,
                        'pattern_id': pattern_map.get(core['pattern_id']),
                        'sand_type_id': sand_map.get(core['sand_type_id']),
                        'no_of_core_box': core['no_of_core_box'],
                        'no_of_cavity_per_box': core['no_of_cavity_per_box'],
                        'core_production_type': core['core_production_type'],
                        'machine_name': core['machine_name'],
                        'core_box_material': core['core_box_material'],
                        'core_production_qty': core['core_production_qty'],
                        'core_production_hour': core['core_production_hour'],
                        'loose_pcs_per_box': core['loose_pcs_per_box'],
                        'core_box_life': core['core_box_life'],
                        'loose_piece_material': core['loose_piece_material'],
                        'loose_piece_type': core['loose_piece_type'],
                        'store_id': core['store_id'],
                        'location': core['store_location'],
                        'remarks': core['remarks'],
                        'type': 'consu',
                    })
                    new_product_id = existing.id
                else:
                    new_product = self.create({
                        'name': core['name'],
                        'core_ok': True,
                        'pattern_id': pattern_map.get(core['pattern_id']),
                        'sand_type_id': sand_map.get(core['sand_type_id']),
                        'no_of_core_box': core['no_of_core_box'],
                        'no_of_cavity_per_box': core['no_of_cavity_per_box'],
                        'core_production_type': core['core_production_type'],
                        'machine_name': core['machine_name'],
                        'core_box_material': core['core_box_material'],
                        'core_production_qty': core['core_production_qty'],
                        'core_production_hour': core['core_production_hour'],
                        'loose_pcs_per_box': core['loose_pcs_per_box'],
                        'core_box_life': core['core_box_life'],
                        'loose_piece_material': core['loose_piece_material'],
                        'loose_piece_type': core['loose_piece_type'],
                        'store_id': core['store_id'],
                        'location': core['store_location'],
                        'remarks': core['remarks'],
                        'type': 'consu',
                    })
                    new_product_id = new_product.id
                cr.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'casting_core_line')")
                if cr.fetchone()[0]:
                    cr.execute("UPDATE casting_core_line SET core_id = %s WHERE core_id = %s", (new_product_id, core['id']))

        # 4. Migrate Patterns (casting.pattern -> product.template)
        cr.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'casting_pattern')")
        if cr.fetchone()[0]:
            cr.execute("""
                SELECT id, name, revision_no, drawing_no, no_of_pattern, pattern_material, 
                       another_methoding, pattern_type, cavity_per_mold, loose_pcs_per_pattern, 
                       loose_piece_material, type_of_loose_piece, store_id, store_location, 
                       status, active_date, ownership, remarks, molding_process_id, mold_line_id, 
                       sand_type_id, mold_production, mold_production_hour, coat_id, moldbox_set_id, 
                       sand_weight_per_mold, mold_value, letter_detail, pattern_value, 
                       pattern_insured, cost_modification, casting_prod_till_creation, 
                       casting_prod_total, inward_date, pattern_life, pouring_time, special_instruction, 
                       reinforcement_detail 
                FROM casting_pattern
            """)
            patterns = cr.dictfetchall()
            for pat in patterns:
                existing = self.search([('default_code', '=', pat['name'])], limit=1)
                if existing:
                    existing.write({
                        'pattern_ok': True,
                        'revision_no': pat['revision_no'],
                        'drawing_no': pat['drawing_no'],
                        'no_of_pattern': pat['no_of_pattern'],
                        'pattern_material': pat['pattern_material'],
                        'another_methoding': pat['another_methoding'],
                        'pattern_type': pat['pattern_type'],
                        'cavity_per_mold': pat['cavity_per_mold'],
                        'loose_pcs_per_pattern': pat['loose_pcs_per_pattern'],
                        'loose_piece_material_pattern': pat['loose_piece_material'],
                        'type_of_loose_piece_pattern': pat['type_of_loose_piece'],
                        'store_id': pat['store_id'],
                        'location': pat['store_location'],
                        'status_pattern': pat['status'],
                        'active_date': pat['active_date'],
                        'ownership': pat['ownership'],
                        'remarks': pat['remarks'],
                        'molding_process_id': pat['molding_process_id'],
                        'mold_line_id': pat['mold_line_id'],
                        'sand_type_id': sand_map.get(pat['sand_type_id']),
                        'mold_production': pat['mold_production'],
                        'mold_production_hour': pat['mold_production_hour'],
                        'coat_id': pat['coat_id'],
                        'moldbox_set_id': pat['moldbox_set_id'],
                        'sand_weight_per_mold': pat['sand_weight_per_mold'],
                        'mold_value': pat['mold_value'],
                        'letter_detail': pat['letter_detail'],
                        'pattern_value': pat['pattern_value'],
                        'pattern_insured': pat['pattern_insured'],
                        'cost_modification': pat['cost_modification'],
                        'casting_prod_till_creation': pat['casting_prod_till_creation'],
                        'casting_prod_total': pat['casting_prod_total'],
                        'inward_date': pat['inward_date'],
                        'pattern_life': pat['pattern_life'],
                        'pouring_time': pat['pouring_time'],
                        'special_instruction': pat['special_instruction'],
                        'reinforcement_detail': pat['reinforcement_detail'],
                        'type': 'consu',
                    })
                    new_product_id = existing.id
                else:
                    new_product = self.create({
                        'name': pat['name'],
                        'default_code': pat['name'],
                        'pattern_ok': True,
                        'revision_no': pat['revision_no'],
                        'drawing_no': pat['drawing_no'],
                        'no_of_pattern': pat['no_of_pattern'],
                        'pattern_material': pat['pattern_material'],
                        'another_methoding': pat['another_methoding'],
                        'pattern_type': pat['pattern_type'],
                        'cavity_per_mold': pat['cavity_per_mold'],
                        'loose_pcs_per_pattern': pat['loose_pcs_per_pattern'],
                        'loose_piece_material_pattern': pat['loose_piece_material'],
                        'type_of_loose_piece_pattern': pat['type_of_loose_piece'],
                        'store_id': pat['store_id'],
                        'location': pat['store_location'],
                        'status_pattern': pat['status'],
                        'active_date': pat['active_date'],
                        'ownership': pat['ownership'],
                        'remarks': pat['remarks'],
                        'molding_process_id': pat['molding_process_id'],
                        'mold_line_id': pat['mold_line_id'],
                        'sand_type_id': sand_map.get(pat['sand_type_id']),
                        'mold_production': pat['mold_production'],
                        'mold_production_hour': pat['mold_production_hour'],
                        'coat_id': pat['coat_id'],
                        'moldbox_set_id': pat['moldbox_set_id'],
                        'sand_weight_per_mold': pat['sand_weight_per_mold'],
                        'mold_value': pat['mold_value'],
                        'letter_detail': pat['letter_detail'],
                        'pattern_value': pat['pattern_value'],
                        'pattern_insured': pat['pattern_insured'],
                        'cost_modification': pat['cost_modification'],
                        'casting_prod_till_creation': pat['casting_prod_till_creation'],
                        'casting_prod_total': pat['casting_prod_total'],
                        'inward_date': pat['inward_date'],
                        'pattern_life': pat['pattern_life'],
                        'pouring_time': pat['pouring_time'],
                        'special_instruction': pat['special_instruction'],
                        'reinforcement_detail': pat['reinforcement_detail'],
                        'type': 'consu',
                    })
                    new_product_id = new_product.id
                tables = ['pattern_chill_line', 'pattern_sprue_line', 'pattern_runner_line', 
                          'pattern_ingate_line', 'pattern_riser_line', 'pattern_consumable_line']
                for table in tables:
                    cr.execute(f"SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = '{table}')")
                    if cr.fetchone()[0]:
                        cr.execute(f"UPDATE {table} SET pattern_id = %s WHERE pattern_id = %s", (new_product_id, pat['id']))

    # def _auto_init(self):
    #     cr = self.env.cr
    #     # Clean up obsolete ir.model.fields.selection records to prevent Odoo crash
    #     cr.execute("""
    #         DELETE FROM ir_model_fields_selection
    #         WHERE field_id IN (
    #             SELECT id FROM ir_model_fields
    #             WHERE model = 'product.template' AND name IN ('metal_group', 'spec_metal_group')
    #         )
    #     """)
    #     # Rename existing character varying columns to avoid type mismatch
    #     for field_name in ['metal_group', 'spec_metal_group']:
    #         cr.execute(f"""
    #             SELECT data_type
    #             FROM information_schema.columns
    #             WHERE table_name = 'product_template' AND column_name = '{field_name}'
    #         """)
    #         res = cr.fetchone()
    #         if res and res[0] in ('character varying', 'varchar'):
    #             cr.execute(f"ALTER TABLE product_template RENAME COLUMN {field_name} TO {field_name}_old")
    #
    #     super(ProductTemplate, self)._auto_init()
    #
    #     # Prepopulate casting.metal.group if empty
    #     cr.execute("SELECT count(*) FROM casting_metal_group")
    #     if cr.fetchone()[0] == 0:
    #         cr.execute("INSERT INTO casting_metal_group (name) VALUES ('CAST IRON'), ('SG IRON CASTING')")
    #
    #     # Get IDs
    #     cr.execute("SELECT id, name FROM casting_metal_group")
    #     groups = {r[1].lower(): r[0] for r in cr.fetchall()}
    #
    #     # Migrate old product template metal_group values
    #     cr.execute("""
    #         SELECT EXISTS (
    #             SELECT FROM information_schema.columns
    #             WHERE table_name = 'product_template' AND column_name = 'metal_group_old'
    #         )
    #     """)
    #     if cr.fetchone()[0]:
    #         for old_val, group_id in groups.items():
    #             cr.execute("""
    #                 UPDATE product_template
    #                 SET metal_group = %s
    #                 WHERE metal_group_old = %s AND metal_group IS NULL
    #             """, (group_id, old_val))
    #         cr.execute("ALTER TABLE product_template DROP COLUMN metal_group_old")
    #
    #     # Migrate old product template spec_metal_group values
    #     cr.execute("""
    #         SELECT EXISTS (
    #             SELECT FROM information_schema.columns
    #             WHERE table_name = 'product_template' AND column_name = 'spec_metal_group_old'
    #         )
    #     """)
    #     if cr.fetchone()[0]:
    #         for old_val, group_id in groups.items():
    #             cr.execute("""
    #                 UPDATE product_template
    #                 SET spec_metal_group = %s
    #                 WHERE spec_metal_group_old = %s AND spec_metal_group IS NULL
    #             """, (group_id, old_val))
    #         cr.execute("ALTER TABLE product_template DROP COLUMN spec_metal_group_old")

    # Casting Details Tab Fields
    pattern_id = fields.Many2one('product.template', string='Pattern Code', domain="[('pattern_ok', '=', True)]")
    pattern_image_display = fields.Binary(
        string='Pattern Image',
        compute='_compute_pattern_image_display',
        readonly=True
    )

    @api.depends('pattern_id', 'pattern_id.pattern_image', 'pattern_id.image_1920')
    def _compute_pattern_image_display(self):
        for rec in self:
            if rec.pattern_id:
                rec.pattern_image_display = rec.pattern_id.pattern_image or rec.pattern_id.image_1920 or False
            else:
                rec.pattern_image_display = False

    @api.onchange('pattern_id')
    def _onchange_pattern_id_image(self):
        if self.pattern_id:
            self.pattern_image_display = self.pattern_id.pattern_image or self.pattern_id.image_1920 or False
            if self.casting_ok:
                if self.pattern_id.pattern_item_name:
                    self.name = self.pattern_id.pattern_item_name
                if self.pattern_id.pattern_casting_code:
                    self.code = self.pattern_id.pattern_casting_code
                    self.default_code = self.pattern_id.pattern_casting_code
                if self.pattern_id.drawing_no:
                    self.spec_casting_drawing = self.pattern_id.drawing_no
                self.casting_cavity = self.pattern_id.cavity_per_mold or 0
        else:
            self.pattern_image_display = False
            if self.casting_ok:
                self.casting_cavity = 0
    casting_cavity = fields.Integer(
        string='Cavity',
        compute='_compute_casting_cavity',
        store=True,
        readonly=False,
        default=0,
    )

    @api.depends('casting_ok', 'pattern_id', 'pattern_id.cavity_per_mold')
    def _compute_casting_cavity(self):
        for rec in self:
            if rec.casting_ok and rec.pattern_id:
                rec.casting_cavity = rec.pattern_id.cavity_per_mold or 0
            elif rec.casting_ok and not rec.pattern_id:
                rec.casting_cavity = 0
    metal_group = fields.Many2one('casting.metal.group', string='Metal Group')
    applicable_grade_ids = fields.Many2many(
        'casting.metal.grade',
        'product_template_metal_grade_rel',
        'template_id',
        'grade_id',
        string='Metal Grade',
        domain="[('status', '=', 'unblock')]"
    )
    alternate_name = fields.Char(string='Alternate Name')
    cond_of_supply = fields.Selection([
        ('rough', 'As cast'),
        ('proof', 'Proof Machined'),
        ('machined', 'Fully Machined')
    ], string='Condition of Supply', default='rough')
    component_id = fields.Many2one('casting.component', string='Component')
    sectional_thickness = fields.Float(string='Sectional Thickness(MM)')
    priority = fields.Selection([
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High')
    ], string='Priority', default='medium')
    test_bar_y_bar = fields.Boolean(string='Test Bar / Y Bar')
    std_pkd_qty = fields.Float(string='Std Pkd Qty')
    rough_machining_rate = fields.Float(string='Rough Machining Rate', default=0.0)
    fully_machined_rate = fields.Float(string='Fully Machined Rate', default=0.0)
    machining_line_ids = fields.One2many(
        'casting.master.machining.line',
        'casting_id',
        string='Machining Details',
        copy=True,
    )
    other_test_requirement = fields.Char(string='Other Test Requirements')
    paint_requirement = fields.Selection([
        ('yes', 'Yes'),
        ('no', 'No'),
    ], string='Paint Requirement', default='no')
    paint_color = fields.Char(string='Paint Color')
    paint_supplier_id = fields.Many2one(
        'res.partner',
        string='Paint Supplier',
        domain="[('supplier_ok', '=', True)]",
    )
    paint_dft = fields.Char(string='Paint DFT')

    @api.onchange('paint_requirement')
    def _onchange_paint_requirement(self):
        if self.paint_requirement != 'yes':
            self.paint_color = False
            self.paint_supplier_id = False
            self.paint_dft = False
    after_machining_hsn_code = fields.Char(string='After Machining HSN Code')

    # Specification Tab Fields
    spec_metal_group = fields.Many2one('casting.metal.group', string='Specification Metal Group')
    spec_metal_name_id = fields.Many2one('casting.metal.grade', string='Specification Metal Name', domain="[('metal_group', '=?', spec_metal_group), ('status', '=', 'unblock')]")
    spec_gross_weight = fields.Float(string='Gross Wt with RR (Kg)', default=0.0)
    spec_after_fettling_weight = fields.Float(string='After Fettling Wt (Kg)', default=0.0)
    spec_invoice_weight = fields.Float(string='Inv Wt (Kg)', default=0.0)
    spec_yield = fields.Float(
        string='Yield',
        compute='_compute_spec_yield',
        store=True,
        readonly=False,
        default=0.0,
    )

    @api.depends('part_after_fettling_weight', 'casting_cavity', 'spec_gross_weight')
    def _compute_spec_yield(self):
        for rec in self:
            if rec.spec_gross_weight:
                rec.spec_yield = (
                    (rec.part_after_fettling_weight or 0.0)
                    * (rec.casting_cavity or 0)
                    * 100.0
                ) / rec.spec_gross_weight
            else:
                rec.spec_yield = 0.0
    spec_rough_machining_weight = fields.Float(string='Rough Machining Wt (Kg)', default=0.0)
    spec_after_machining_weight = fields.Float(string='After Machining Wt (Kg)', default=0.0)
    spec_safety_stock = fields.Float(string='Safety Stock', default=0.0)
    spec_casting_drawing = fields.Char(string='Casting Drawing')
    spec_rough_machining_drawing = fields.Char(string='Rough Machining Drawing')
    spec_full_machining_drawing = fields.Char(string='Full Machining Drawing')

    # Part Detail Tab Fields
    part_no = fields.Char(string='Part No')
    part_name = fields.Char(string='Part Name')
    part_metal_name_id = fields.Many2one('casting.metal.grade', string='Part Metal Name', domain="[('status', '=', 'unblock')]")
    part_safety_stock = fields.Float(string='Part Safety Stock', default=0.0)
    part_drawing_no = fields.Char(string='Part Dwg No')
    part_before_fettling_weight = fields.Float(string='Part Before Fettling Wt (Kg)', default=0.0)
    part_after_fettling_weight = fields.Float(string='Part After Fettling Wt (Kg)', default=0.0)
    part_rough_machining_weight = fields.Float(string='Part Rough Machining Wt (Kg)', default=0.0)
    part_after_machining_weight = fields.Float(string='Part After Machining Weight (Kg)', default=0.0)
    part_hsn_code = fields.Char(string='Part HSN Code')

    def action_view_casting_registers(self):
        return {
            'name': 'Casting Register',
            'type': 'ir.actions.act_window',
            'res_model': 'product.template',
            'view_mode': 'list,form',
            'domain': [('casting_ok', '=', True)],
            'target': 'current',
        }

    @api.model
    def _name_search(self, name, domain=None, operator='ilike', limit=100, order=None):
        domain = domain or []
        if name:
            domain = ['|', ('code', operator, name)] + domain

        partner_id = self.env.context.get('partner_id')
        if partner_id:
            partner = self.env['res.partner'].browse(partner_id)
            partner_ids = list(set([p.id for p in [partner, partner.commercial_partner_id] if p]))
            domain = [
                ('casting_ok', '=', True),
                ('customer_ids', 'in', partner_ids)
            ] + domain

        return super(ProductTemplate, self)._name_search(name, domain=domain, operator=operator, limit=limit, order=order)

    @api.onchange('metal_group')
    def _onchange_metal_group(self):
        if self.metal_group:
            self.spec_metal_group = self.metal_group

    @api.onchange('spec_metal_group')
    def _onchange_spec_metal_group(self):
        if self.spec_metal_group:
            self.metal_group = self.spec_metal_group
            if self.spec_metal_name_id and self.spec_metal_name_id.metal_group != self.spec_metal_group:
                self.spec_metal_name_id = False

    @api.onchange('spec_metal_name_id')
    def _onchange_spec_metal_name_id(self):
        if self.spec_metal_name_id and self.spec_metal_name_id.metal_group:
            self.spec_metal_group = self.spec_metal_name_id.metal_group
            self.metal_group = self.spec_metal_name_id.metal_group


class ProductProduct(models.Model):
    _inherit = 'product.product'

    customer_ids = fields.Many2many(related='product_tmpl_id.customer_ids', string='Customer Details', readonly=False)
    casting_ok = fields.Boolean(related='product_tmpl_id.casting_ok', string='Casting Product', store=True)

    @api.model
    def _name_search(self, name, domain=None, operator='ilike', limit=100, order=None):
        domain = domain or []
        partner_id = self.env.context.get('partner_id')
        if partner_id:
            partner = self.env['res.partner'].browse(partner_id)
            partner_ids = list(set([p.id for p in [partner, partner.commercial_partner_id] if p]))
            domain = [
                ('casting_ok', '=', True),
                ('customer_ids', 'in', partner_ids)
            ] + domain
        return super(ProductProduct, self)._name_search(name, domain=domain, operator=operator, limit=limit, order=order)


class CastingMasterMachiningLine(models.Model):
    _name = 'casting.master.machining.line'
    _description = 'Casting Master Machining Detail Line'
    _order = 'id'

    casting_id = fields.Many2one('product.template', string='Casting', ondelete='cascade', required=True)
    rough_machining_drawing = fields.Char(string='Rough Machining Drawing')
    full_machining_drawing = fields.Char(string='Full Machining Drawing')
    rough_machining_weight = fields.Float(string='Rough Machining Wt (Kg)', default=0.0)
    after_machining_weight = fields.Float(string='After Machining Wt (Kg)', default=0.0)
    rough_machining_cost = fields.Float(string='Rough Machining Cost', default=0.0)
    fully_machined_cost = fields.Float(string='Fully Machined Cost', default=0.0)
    after_machining_hsn_code = fields.Char(string='After Machining HSN Code')

    def _sync_casting_machining_fields(self, castings):
        """Mirror first machining line values onto parent casting template fields for downstream consumers."""
        for casting in castings:
            line = casting.machining_line_ids[:1]
            if line:
                casting.write({
                    'spec_rough_machining_drawing': line.rough_machining_drawing or False,
                    'spec_full_machining_drawing': line.full_machining_drawing or False,
                    'spec_rough_machining_weight': line.rough_machining_weight or 0.0,
                    'spec_after_machining_weight': line.after_machining_weight or 0.0,
                    'rough_machining_rate': line.rough_machining_cost or 0.0,
                    'fully_machined_rate': line.fully_machined_cost or 0.0,
                    'after_machining_hsn_code': line.after_machining_hsn_code or False,
                })

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        self._sync_casting_machining_fields(records.mapped('casting_id'))
        return records

    def write(self, vals):
        res = super().write(vals)
        self._sync_casting_machining_fields(self.mapped('casting_id'))
        return res

    def unlink(self):
        castings = self.mapped('casting_id')
        res = super().unlink()
        self._sync_casting_machining_fields(castings)
        return res

