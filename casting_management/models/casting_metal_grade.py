# -*- coding: utf-8 -*-
from odoo import fields, models, api

class CastingMetalGrade(models.Model):
    _name = 'casting.metal.grade'
    _description = 'Casting Metal Grade'
    _order = 'name'

    name = fields.Char(string='Metal Name', required=True)
    code = fields.Char(string='Grade Code')
    remarks = fields.Text(string='Remarks')
    status = fields.Selection([
        ('block', 'Block'),
        ('unblock', 'UnBlock')
    ], string='Status', default='unblock')
    status_filter = fields.Selection([
        ('all', 'All'),
        ('block', 'Block'),
        ('unblock', 'UnBlock')
    ], string='Status Filter', default='unblock', store=False)

    all_metal_grade_ids = fields.Many2many(
        'casting.metal.grade',
        compute='_compute_all_metal_grade_ids',
        string='All Metal Grades'
    )

    @api.depends('status_filter')
    def _compute_all_metal_grade_ids(self):
        for record in self:
            domain = []
            if record.status_filter == 'block':
                domain.append(('status', '=', 'block'))
            elif record.status_filter == 'unblock':
                domain.append(('status', '=', 'unblock'))
            record.all_metal_grade_ids = self.search(domain)

    # def _auto_init(self):
    #     cr = self.env.cr
    #     # Clean up obsolete ir.model.fields.selection records to prevent Odoo crash
    #     cr.execute("""
    #         DELETE FROM ir_model_fields_selection
    #         WHERE field_id IN (
    #             SELECT id FROM ir_model_fields
    #             WHERE model = 'casting.metal.grade' AND name = 'metal_group'
    #         )
    #     """)
    #     # Rename existing character varying columns to avoid type mismatch
    #     cr.execute("""
    #         SELECT data_type
    #         FROM information_schema.columns
    #         WHERE table_name = 'casting_metal_grade' AND column_name = 'metal_group'
    #     """)
    #     res = cr.fetchone()
    #     if res and res[0] in ('character varying', 'varchar'):
    #         cr.execute("ALTER TABLE casting_metal_grade RENAME COLUMN metal_group TO metal_group_old")
    #
    #     super(CastingMetalGrade, self)._auto_init()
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
    #     # Migrate old casting.metal.grade metal_group values
    #     cr.execute("""
    #         SELECT EXISTS (
    #             SELECT FROM information_schema.columns
    #             WHERE table_name = 'casting_metal_grade' AND column_name = 'metal_group_old'
    #         )
    #     """)
    #     if cr.fetchone()[0]:
    #         # Map old selection values: 'cast iron' -> CAST IRON, 'sg iron' -> SG IRON CASTING
    #         for old_val, new_val_key in [('cast iron', 'cast iron'), ('sg iron', 'sg iron casting')]:
    #             group_id = groups.get(new_val_key)
    #             if group_id:
    #                 cr.execute("""
    #                     UPDATE casting_metal_grade
    #                     SET metal_group = %s
    #                     WHERE metal_group_old = %s AND metal_group IS NULL
    #                 """, (group_id, old_val))
    #         cr.execute("ALTER TABLE casting_metal_grade DROP COLUMN metal_group_old")

    metal_group = fields.Many2one('casting.metal.group', string='Metal Group')
    grade_standard = fields.Char(string='Grade Standard')
    is_production_grade = fields.Boolean(string='Production Grade')
    display_name_tc = fields.Char(string='Display Name In TC')
    density = fields.Float(string='Density (g/cm3)', default=7.8)
    melting_time = fields.Integer(string='Melting Time (min)')
    pouring_time = fields.Integer(string='Pouring Time')
    knockout_time = fields.Integer(string='Knockout Time')

    production_grade_id = fields.Many2one('casting.metal.grade', string='Production Grade')
    temp_melting_min = fields.Integer(string='Approx Melting Temp Min')
    temp_melting_max = fields.Integer(string='Approx Melting Temp Max')
    temp_pouring_min = fields.Integer(string='Approx Pouring Temp Min')
    temp_pouring_max= fields.Integer(string='Approx Pouring Temp Max')
    temp_tapping_min = fields.Integer(string='Approx Tapping Temp Min')
    temp_tapping_max = fields.Integer(string='Approx Tapping Temp Max')

    # Element Lines
    chemical_line_ids = fields.One2many('casting.metal.chemical.line', 'metal_grade_id', string='Chemical Properties')
    mechanical_line_ids = fields.One2many('casting.metal.mechanical.line', 'metal_grade_id', string='Mechanical Properties')
    microstructure_line_ids = fields.One2many('casting.metal.microstructure.line', 'metal_grade_id', string='Microstructure Properties')

    # Heat Treatment Cycle Lines
    heat_treatment_line_ids = fields.One2many('casting.metal.heat.treatment.line', 'metal_grade_id', string='Heat Treatment Cycles')
    charge_recipe_line_ids = fields.One2many('casting.metal.charge.recipe.line', 'metal_grade_id', string='Charging Recipe')

    # Heat Treatment inline fields
    tmp_cycle_id = fields.Many2one('casting.heat.treatment.cycle', string='Cycle')
    tmp_description = fields.Char(string='Description')

    @api.depends('name')
    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Metal Master"

    @api.model_create_multi
    def create(self, vals_list):
        records = super(CastingMetalGrade, self).create(vals_list)
        records._process_temp_fields()
        return records

    def write(self, vals):
        if self.env.context.get('skip_temp_processing'):
            return super(CastingMetalGrade, self).write(vals)
        res = super(CastingMetalGrade, self.with_context(skip_temp_processing=True)).write(vals)
        self._process_temp_fields()
        return res

    def _process_temp_fields(self):
        for record in self:
            if record.tmp_cycle_id:
                seq = len(record.heat_treatment_line_ids) + 1
                record.with_context(skip_temp_processing=True).write({
                    'heat_treatment_line_ids': [(0, 0, {
                        'sequence': seq,
                        'cycle_id': record.tmp_cycle_id.id,
                        'description': record.tmp_description,
                    })],
                    'tmp_cycle_id': False,
                    'tmp_description': False,
                })

    def action_add_heat_treatment_line(self):
        self.ensure_one()
        self._process_temp_fields()

    def action_cancel_heat_treatment_line(self):
        self.ensure_one()
        self.with_context(skip_temp_processing=True).write({
            'tmp_cycle_id': False,
            'tmp_description': False,
        })


class CastingMetalChemicalLine(models.Model):
    _name = 'casting.metal.chemical.line'
    _description = 'Metal Chemical Property Line'

    metal_grade_id = fields.Many2one('casting.metal.grade', string='Metal Grade', ondelete='cascade')
    element_name = fields.Char(string='Chemical', required=True)
    min_val = fields.Float(string='Min')
    max_val = fields.Float(string='Max')
    tc_min_val = fields.Float(string='TC Min')
    tc_max_val = fields.Float(string='TC Max')

class CastingMetalMechanicalLine(models.Model):
    _name = 'casting.metal.mechanical.line'
    _description = 'Metal Mechanical Property Line'

    metal_grade_id = fields.Many2one('casting.metal.grade', string='Metal Grade', ondelete='cascade')
    element_name = fields.Char(string='Mechanical', required=True)
    min_val = fields.Float(string='Min')
    max_val = fields.Float(string='Max')
    tc_min_val = fields.Float(string='TC Min')
    tc_max_val = fields.Float(string='TC Max')

class CastingMetalMicrostructureLine(models.Model):
    _name = 'casting.metal.microstructure.line'
    _description = 'Metal Microstructure Property Line'

    metal_grade_id = fields.Many2one('casting.metal.grade', string='Metal Grade', ondelete='cascade')
    element_name = fields.Char(string='Microstructure', required=True)
    min_val = fields.Float(string='Min')
    max_val = fields.Float(string='Max')
    tc_min_val = fields.Float(string='TC Min')
    tc_max_val = fields.Float(string='TC Max')

class CastingMetalHeatTreatmentLine(models.Model):
    _name = 'casting.metal.heat.treatment.line'
    _description = 'Metal Heat Treatment Line'
    _order = 'sequence'

    metal_grade_id = fields.Many2one('casting.metal.grade', string='Metal Grade', ondelete='cascade')
    sequence = fields.Integer(string='Sr No')
    cycle_id = fields.Many2one('casting.heat.treatment.cycle', string='Cycle', required=True)
    description = fields.Char(string='Description')


class CastingMetalChargeRecipeLine(models.Model):
    _name = 'casting.metal.charge.recipe.line'
    _description = 'Metal Charge Recipe Line'
    _order = 'sequence, id'

    metal_grade_id = fields.Many2one('casting.metal.grade', string='Metal Grade', ondelete='cascade')
    sequence = fields.Integer(string='Sr No', default=10)
    raw_material_id = fields.Many2one('product.template', string='Raw Material', domain="[('purchase_ok', '=', True)]", required=True)
    ratio = fields.Float(string='Ratio (%)', default=0.0)
    is_metal_charge = fields.Boolean(string='Metal Charge', default=True)
