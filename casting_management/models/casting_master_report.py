# -*- coding: utf-8 -*-
from odoo import fields, models


class CastingMasterReport(models.Model):
    _name = 'casting.master.report'
    _description = 'Casting Master Report'
    _auto = False
    _order = 'sr_no'

    sr_no = fields.Integer(string='Sr. No.', readonly=True)
    casting_id = fields.Many2one('product.template', string='Casting', readonly=True)
    pattern_id = fields.Many2one('product.template', string='Pattern', readonly=True)
    customer_names = fields.Char(string='Customer', readonly=True)
    pattern_code = fields.Char(string='Pattern Code', readonly=True)
    item_name = fields.Char(string='Item Name', readonly=True)
    casting_code = fields.Char(string='Casting Code', readonly=True)
    material_grade = fields.Char(string='Material Grade', readonly=True)
    cond_of_supply = fields.Selection([
        ('rough', 'As cast'),
        ('proof', 'Proof Machined'),
        ('machined', 'Fully Machined'),
    ], string='Supply Condition', readonly=True)
    bunch_weight = fields.Float(string='Bunch Weight', readonly=True)
    before_fettling_weight = fields.Float(string='Before Fettling Weight', readonly=True)
    after_fettling_weight = fields.Float(string='After Fettling Weight', readonly=True)
    yield_pct = fields.Float(string='Yield %', readonly=True)
    paint_color = fields.Char(string='Paint Colour', readonly=True)
    paint_supplier_id = fields.Many2one('res.partner', string='Paint Supplier', readonly=True)
    dft_requirement = fields.Char(string='DFT Requirement', readonly=True)
    other_test_requirement = fields.Char(string='Other Test Requirements', readonly=True)
    rough_machining_drawing = fields.Char(string='Rough Machining Drawing No.', readonly=True)
    full_machining_drawing = fields.Char(string='Fully Machining Drawing No.', readonly=True)
    rough_machining_weight = fields.Float(string='Rough Machining Weight', readonly=True)
    fully_machining_weight = fields.Float(string='Fully Machining Weight', readonly=True)
    casting_hsn_code = fields.Char(string='Casting HSN Code', readonly=True)
    mc_hsn_code = fields.Char(string='M/C HSN Code', readonly=True)
    remarks = fields.Text(string='Remarks', readonly=True)

    def init(self):
        cr = self.env.cr
        cr.execute("""
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = current_schema() AND table_name = 'product_template'
        """)
        pt_cols = {row[0] for row in cr.fetchall()}

        cr.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables
                WHERE table_schema = current_schema() AND table_name = 'casting_master_machining_line'
            )
        """)
        has_machining_lines = bool(cr.fetchone()[0])

        paint_color_expr = "pt.paint_color" if 'paint_color' in pt_cols else "NULL::varchar"
        paint_supplier_expr = "pt.paint_supplier_id" if 'paint_supplier_id' in pt_cols else "NULL::integer"
        if 'paint_requirement' in pt_cols and 'paint_dft' in pt_cols:
            dft_expr = "CASE WHEN pt.paint_requirement = 'yes' THEN COALESCE(NULLIF(pt.paint_dft, ''), 'Yes') ELSE 'No' END"
        else:
            dft_expr = "'No'::varchar"

        hsn_expr = "pt.l10n_in_hsn_code" if 'l10n_in_hsn_code' in pt_cols else "NULL::varchar"
        other_test_expr = "COALESCE(pt.other_test_requirement, '')" if 'other_test_requirement' in pt_cols else "''::varchar"
        remarks_expr = "pt.remarks" if 'remarks' in pt_cols else "NULL::text"

        if has_machining_lines:
            machining_join = "LEFT JOIN casting_master_machining_line cmml ON cmml.casting_id = pt.id"
            rough_dwg_expr = "COALESCE(NULLIF(cmml.rough_machining_drawing, ''), pt.spec_rough_machining_drawing, '')"
            full_dwg_expr = "COALESCE(NULLIF(cmml.full_machining_drawing, ''), pt.spec_full_machining_drawing, '')"
            rough_wt_expr = "COALESCE(cmml.rough_machining_weight, pt.spec_rough_machining_weight, 0.0)"
            full_wt_expr = "COALESCE(cmml.after_machining_weight, pt.spec_after_machining_weight, 0.0)"
            mc_hsn_expr = "COALESCE(NULLIF(cmml.after_machining_hsn_code, ''), pt.after_machining_hsn_code, '')"
            order_expr = "pt.id, COALESCE(cmml.id, 0)"
        else:
            machining_join = ""
            rough_dwg_expr = "COALESCE(pt.spec_rough_machining_drawing, '')"
            full_dwg_expr = "COALESCE(pt.spec_full_machining_drawing, '')"
            rough_wt_expr = "COALESCE(pt.spec_rough_machining_weight, 0.0)"
            full_wt_expr = "COALESCE(pt.spec_after_machining_weight, 0.0)"
            mc_hsn_expr = "COALESCE(pt.after_machining_hsn_code, '')" if 'after_machining_hsn_code' in pt_cols else "''::varchar"
            order_expr = "pt.id"

        cr.execute(f"""
            DROP VIEW IF EXISTS casting_master_report;
            CREATE OR REPLACE VIEW casting_master_report AS (
                SELECT
                    ROW_NUMBER() OVER (ORDER BY {order_expr}) AS id,
                    ROW_NUMBER() OVER (ORDER BY {order_expr}) AS sr_no,
                    pt.id AS casting_id,
                    pt.pattern_id AS pattern_id,
                    COALESCE(cust.customer_names, '') AS customer_names,
                    COALESCE(pat.name->>'en_US', pat.name::text, '') AS pattern_code,
                    COALESCE(pt.name->>'en_US', pt.name::text, '') AS item_name,
                    COALESCE(NULLIF(pt.code, ''), pt.default_code, '') AS casting_code,
                    COALESCE(grades.material_grade, '') AS material_grade,
                    pt.cond_of_supply AS cond_of_supply,
                    COALESCE(pt.spec_gross_weight, 0.0) AS bunch_weight,
                    COALESCE(pt.part_before_fettling_weight, 0.0) AS before_fettling_weight,
                    COALESCE(pt.part_after_fettling_weight, 0.0) AS after_fettling_weight,
                    COALESCE(pt.spec_yield, 0.0) AS yield_pct,
                    {paint_color_expr} AS paint_color,
                    {paint_supplier_expr} AS paint_supplier_id,
                    {dft_expr} AS dft_requirement,
                    {other_test_expr} AS other_test_requirement,
                    {rough_dwg_expr} AS rough_machining_drawing,
                    {full_dwg_expr} AS full_machining_drawing,
                    {rough_wt_expr} AS rough_machining_weight,
                    {full_wt_expr} AS fully_machining_weight,
                    {hsn_expr} AS casting_hsn_code,
                    {mc_hsn_expr} AS mc_hsn_code,
                    {remarks_expr} AS remarks
                FROM product_template pt
                LEFT JOIN product_template pat ON pat.id = pt.pattern_id
                LEFT JOIN (
                    SELECT
                        rel.template_id,
                        STRING_AGG(DISTINCT rp.name, ', ' ORDER BY rp.name) AS customer_names
                    FROM casting_pattern_partner_rel_tmpl rel
                    JOIN res_partner rp ON rp.id = rel.partner_id
                    GROUP BY rel.template_id
                ) cust ON cust.template_id = pt.id
                LEFT JOIN (
                    SELECT
                        rel.template_id,
                        STRING_AGG(DISTINCT cmg.name, ', ' ORDER BY cmg.name) AS material_grade
                    FROM product_template_metal_grade_rel rel
                    JOIN casting_metal_grade cmg ON cmg.id = rel.grade_id
                    GROUP BY rel.template_id
                ) grades ON grades.template_id = pt.id
                {machining_join}
                WHERE pt.casting_ok = TRUE
            );
        """)

