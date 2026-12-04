# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingRejectionInspectionReport(models.Model):
    _name = 'casting.rejection.inspection.report'
    _description = 'Rejection Against Inspection Report'
    _auto = False
    _order = 'id desc'

    casting_id = fields.Many2one('product.template', string='Casting Name', readonly=True)
    insp = fields.Selection([
        ('core_production', 'Core Production'),
        ('mold_production', 'Mold Production'),
        ('melting_entry', 'Melting Entry'),
        ('pouring_entry', 'Pouring Entry'),
        ('knockout', 'Knockout'),
        ('fettling', 'Fettling'),
        ('shotblast', 'Shotblast'),
        ('grinder', 'Grinder'),
        ('visual_inspection', 'Visual Inspection'),
        ('painting', 'Painting'),
        ('galvanize', 'Galvanize'),
        ('machining', 'Machining'),
        ('ced_coating', 'Ced Coating'),
        ('oil_deeping', 'Oil Deeping'),
        ('finish_goods', 'Finish Goods'),
        ('molding_rejection_entry', 'Molding Rejection Entry'),
        ('core_rejection_entry', 'Core Rejection Entry'),
        ('heat_treatment_entry', 'Heat Treatment Entry'),
        ('chemical_analysis', 'Chemical Analysis'),
        ('mechanical_analysis', 'Mechanical Analysis'),
        ('micro_analysis', 'Micro Analysis'),
        ('casting_rejection_entry', 'Casting Rejection Entry'),
        ('upload_spectro_reading', 'Upload Spectro Reading'),
        ('power_consumption_entry', 'Power Consumption Entry'),
        ('heat_reason', 'Heat Reason'),
        ('finish_goods', 'Finish Goods'),
        ('first_stage_inspection', 'First Stage Inspection'),
        ('second_stage_inspection', 'Second Stage Inspection'),
        ('correction_dilution', 'Correction / Dilution')
    ], string='Insp', readonly=True)
    insp_qty = fields.Float(string='Insp Qty', readonly=True, digits=(16, 2))
    insp_wt = fields.Float(string='Insp Wt', readonly=True, digits=(16, 3))
    total_qty = fields.Float(string='Total Qty', readonly=True, digits=(16, 2))
    qty_rej_percent = fields.Float(string='Qty Rej %', readonly=True, digits=(16, 2))
    total_rej_wt = fields.Float(string='Total Rej Wt', readonly=True, digits=(16, 3))
    wt_rej_percent = fields.Float(string='Wt Rej %', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_rejection_inspection_report;
            CREATE OR REPLACE VIEW casting_rejection_inspection_report AS (
                SELECT
                    pe.id AS id,
                    pe.casting_id AS casting_id,
                    pe.stage AS insp,
                    COALESCE(pe.qty, 0.0) AS insp_qty,
                    COALESCE(pe.qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS insp_wt,
                    COALESCE(pe.rej_qty, 0.0) AS total_qty,
                    CASE 
                        WHEN COALESCE(pe.qty, 0.0) > 0.0 
                        THEN (COALESCE(pe.rej_qty, 0.0) / pe.qty) * 100.0 
                        ELSE 0.0 
                    END AS qty_rej_percent,
                    COALESCE(pe.rej_qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS total_rej_wt,
                    CASE 
                        WHEN (COALESCE(pe.qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0)) > 0.0 
                        THEN ((COALESCE(pe.rej_qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0)) / (pe.qty * pt.spec_after_fettling_weight)) * 100.0 
                        ELSE 0.0 
                    END AS wt_rej_percent
                FROM casting_production_entry pe
                JOIN product_template pt ON pe.casting_id = pt.id
                WHERE pe.stage IN ('knockout', 'fettling', 'shotblast', 'grinder', 'visual_inspection', 'painting', 'galvanize', 'machining', 'ced_coating', 'oil_deeping', 'first_stage_inspection', 'second_stage_inspection')
                  AND pe.rej_qty > 0.0
            );
        """)
