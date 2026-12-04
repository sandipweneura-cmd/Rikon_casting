# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingChemicalAnalysisReport(models.Model):
    _name = 'casting.chemical.analysis.report'
    _description = 'Chemical Analysis Report'
    _auto = False
    _order = 'heat_no_id desc'

    sequence = fields.Char(string='Sr No', readonly=True)
    heat_no_id = fields.Many2one('casting.melting.entry', string='Heat No', readonly=True)
    metal_grade_id = fields.Many2one('casting.metal.grade', string='Metal Name', readonly=True)
    c_val = fields.Float(string='C', readonly=True, digits=(16, 4))
    si_val = fields.Float(string='Si', readonly=True, digits=(16, 4))
    mn_val = fields.Float(string='Mn', readonly=True, digits=(16, 4))
    p_val = fields.Float(string='P', readonly=True, digits=(16, 4))
    s_val = fields.Float(string='S', readonly=True, digits=(16, 4))
    cr_val = fields.Float(string='Cr', readonly=True, digits=(16, 4))
    cu_val = fields.Float(string='Cu', readonly=True, digits=(16, 4))
    sn_val = fields.Float(string='Sn', readonly=True, digits=(16, 4))
    mg_val = fields.Float(string='Mg', readonly=True, digits=(16, 4))
    fe_val = fields.Float(string='Fe', readonly=True, digits=(16, 4))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_chemical_analysis_report;
            CREATE OR REPLACE VIEW casting_chemical_analysis_report AS (
                SELECT
                    cpe.id AS id,
                    row_number() OVER (ORDER BY cpe.date DESC, cpe.id DESC)::TEXT AS sequence,
                    cpe.heat_no_id AS heat_no_id,
                    cpe.metal_grade_id AS metal_grade_id,
                    
                    MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'C' THEN cr.achieved_val ELSE 0.0 END) AS c_val,
                    MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'SI' THEN cr.achieved_val ELSE 0.0 END) AS si_val,
                    MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'MN' THEN cr.achieved_val ELSE 0.0 END) AS mn_val,
                    MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'P' THEN cr.achieved_val ELSE 0.0 END) AS p_val,
                    MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'S' THEN cr.achieved_val ELSE 0.0 END) AS s_val,
                    MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'CR' THEN cr.achieved_val ELSE 0.0 END) AS cr_val,
                    MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'CU' THEN cr.achieved_val ELSE 0.0 END) AS cu_val,
                    MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'SN' THEN cr.achieved_val ELSE 0.0 END) AS sn_val,
                    MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'MG' THEN cr.achieved_val ELSE 0.0 END) AS mg_val,
                    MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'FE' THEN cr.achieved_val ELSE 0.0 END) AS fe_val
                    
                FROM casting_production_entry cpe
                LEFT JOIN casting_production_chemical_reading_1_line cr ON cr.production_id = cpe.id
                WHERE cpe.stage = 'chemical_analysis'
                GROUP BY cpe.id, cpe.date, cpe.heat_no_id, cpe.metal_grade_id
            );
        """)
