from odoo import fields, models, api


class CastingHeatPropertiesReport(models.Model):
    _name = 'casting.heat.properties.report'
    _description = 'Heat Properties Report'
    _auto = False
    _order = 'id desc'

    sequence = fields.Char(string='Sr No', readonly=True)
    heat_no_id = fields.Many2one('casting.melting.entry', string='Heat No', readonly=True)
    metal_grade_id = fields.Many2one('casting.metal.grade', string='Metal Name', readonly=True)

    # Chemical Properties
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

    # Mechanical Properties
    hardness_val = fields.Float(string='Hardness (BHN)', readonly=True, digits=(16, 2))
    uts_val = fields.Float(string='UTS (N/MM2)', readonly=True, digits=(16, 2))
    elongation_val = fields.Float(string='Elongation %', readonly=True, digits=(16, 2))

    # Micro Structure Properties
    pearlite_val = fields.Float(string='Pearlite %', readonly=True, digits=(16, 2))
    ferrite_val = fields.Float(string='Ferrite %', readonly=True, digits=(16, 2))
    nodule_count_val = fields.Float(string='Nodule Count', readonly=True, digits=(16, 2))
    graphite_type_val = fields.Char(string='Graphite Type', readonly=True)
    nodularity_val = fields.Float(string='Nodularity', readonly=True, digits=(16, 2))

    @api.model
    def search_read(self, domain=None, fields=None, offset=0, limit=None, order=None, **kwargs):
        reading = self.env.context.get('reading', '1')
        if reading not in ['1', '2', '3']:
            reading = '1'

        chemical_table = f"casting_production_chemical_reading_{reading}_line"
        mechanical_table = f"casting_production_mechanical_reading_{reading}_line"
        micro_table = f"casting_production_micro_reading_{reading}_line"

        query = f"""
            SELECT
                cpe.id AS id,
                row_number() OVER (ORDER BY cpe.date DESC, cpe.id DESC)::TEXT AS sequence,
                cpe.heat_no_id AS heat_no_id,
                cpe.metal_grade_id AS metal_grade_id,

                -- Chemical Properties
                MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'C'  THEN cr.achieved_val ELSE 0.0 END) AS c_val,
                MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'SI' THEN cr.achieved_val ELSE 0.0 END) AS si_val,
                MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'MN' THEN cr.achieved_val ELSE 0.0 END) AS mn_val,
                MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'P'  THEN cr.achieved_val ELSE 0.0 END) AS p_val,
                MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'S'  THEN cr.achieved_val ELSE 0.0 END) AS s_val,
                MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'CR' THEN cr.achieved_val ELSE 0.0 END) AS cr_val,
                MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'CU' THEN cr.achieved_val ELSE 0.0 END) AS cu_val,
                MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'SN' THEN cr.achieved_val ELSE 0.0 END) AS sn_val,
                MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'MG' THEN cr.achieved_val ELSE 0.0 END) AS mg_val,
                MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'FE' THEN cr.achieved_val ELSE 0.0 END) AS fe_val,

                -- Mechanical Properties
                MAX(CASE WHEN UPPER(TRIM(mr.element_name)) IN ('HARDNESS', 'HARDNESS (BHN)', 'BHN') THEN mr.achieved_val ELSE 0.0 END) AS hardness_val,
                MAX(CASE WHEN UPPER(TRIM(mr.element_name)) IN ('UTS', 'UTS (N/MM2)', 'UTS (N/MM²)') THEN mr.achieved_val ELSE 0.0 END) AS uts_val,
                MAX(CASE WHEN UPPER(TRIM(mr.element_name)) IN ('ELONGATION', 'ELONGATION %') THEN mr.achieved_val ELSE 0.0 END) AS elongation_val,

                -- Micro Structure Properties
                MAX(CASE WHEN UPPER(TRIM(micro.element_name)) IN ('PEARLITE', 'PEARLITE %') THEN micro.achieved_val ELSE 0.0 END) AS pearlite_val,
                MAX(CASE WHEN UPPER(TRIM(micro.element_name)) IN ('FERRITE', 'FERRITE %') THEN micro.achieved_val ELSE 0.0 END) AS ferrite_val,
                MAX(CASE WHEN UPPER(TRIM(micro.element_name)) IN ('NODULE COUNT', 'NODULE') THEN micro.achieved_val ELSE 0.0 END) AS nodule_count_val,
                MAX(CASE WHEN UPPER(TRIM(micro.element_name)) IN ('GRAPHITE TYPE', 'GRAPHITE') THEN micro.element_name ELSE NULL END) AS graphite_type_val,
                MAX(CASE WHEN UPPER(TRIM(micro.element_name)) IN ('NODULARITY', 'NODULARITY %') THEN micro.achieved_val ELSE 0.0 END) AS nodularity_val

            FROM casting_production_entry cpe
            LEFT JOIN {chemical_table} cr ON cr.production_id = cpe.id
            LEFT JOIN {mechanical_table} mr ON mr.production_id = cpe.id
            LEFT JOIN {micro_table} micro ON micro.production_id = cpe.id
            WHERE cpe.stage = 'chemical_analysis'
              AND cpe.heat_no_id IS NOT NULL
            GROUP BY cpe.id, cpe.date, cpe.heat_no_id, cpe.metal_grade_id
            ORDER BY cpe.date DESC, cpe.id DESC
        """

        self.env.cr.execute(query)
        res = self.env.cr.dictfetchall()

        # Fetch display names for relational fields
        heat_ids = [r['heat_no_id'] for r in res if r['heat_no_id']]
        metal_ids = [r['metal_grade_id'] for r in res if r['metal_grade_id']]

        heat_names = {rec.id: rec.display_name for rec in self.env['casting.melting.entry'].browse(heat_ids)} if heat_ids else {}
        metal_names = {rec.id: rec.display_name for rec in self.env['casting.metal.grade'].browse(metal_ids)} if metal_ids else {}

        for r in res:
            h_id = r['heat_no_id']
            m_id = r['metal_grade_id']
            r['heat_no_id'] = [h_id, heat_names.get(h_id, '')] if h_id else False
            r['metal_grade_id'] = [m_id, metal_names.get(m_id, '')] if m_id else False

        if offset:
            res = res[offset:]
        if limit:
            res = res[:limit]

        return res

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_heat_properties_report;
            CREATE OR REPLACE VIEW casting_heat_properties_report AS (
                SELECT
                    cpe.id AS id,
                    row_number() OVER (ORDER BY cpe.date DESC, cpe.id DESC)::TEXT AS sequence,
                    cpe.heat_no_id AS heat_no_id,
                    cpe.metal_grade_id AS metal_grade_id,

                    -- Chemical Properties (from 1st reading lines)
                    MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'C'  THEN cr.achieved_val ELSE 0.0 END) AS c_val,
                    MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'SI' THEN cr.achieved_val ELSE 0.0 END) AS si_val,
                    MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'MN' THEN cr.achieved_val ELSE 0.0 END) AS mn_val,
                    MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'P'  THEN cr.achieved_val ELSE 0.0 END) AS p_val,
                    MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'S'  THEN cr.achieved_val ELSE 0.0 END) AS s_val,
                    MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'CR' THEN cr.achieved_val ELSE 0.0 END) AS cr_val,
                    MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'CU' THEN cr.achieved_val ELSE 0.0 END) AS cu_val,
                    MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'SN' THEN cr.achieved_val ELSE 0.0 END) AS sn_val,
                    MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'MG' THEN cr.achieved_val ELSE 0.0 END) AS mg_val,
                    MAX(CASE WHEN UPPER(TRIM(cr.element_name)) = 'FE' THEN cr.achieved_val ELSE 0.0 END) AS fe_val,

                    -- Mechanical Properties (from 1st reading lines)
                    MAX(CASE WHEN UPPER(TRIM(mr.element_name)) IN ('HARDNESS', 'HARDNESS (BHN)', 'BHN') THEN mr.achieved_val ELSE 0.0 END) AS hardness_val,
                    MAX(CASE WHEN UPPER(TRIM(mr.element_name)) IN ('UTS', 'UTS (N/MM2)', 'UTS (N/MM²)') THEN mr.achieved_val ELSE 0.0 END) AS uts_val,
                    MAX(CASE WHEN UPPER(TRIM(mr.element_name)) IN ('ELONGATION', 'ELONGATION %') THEN mr.achieved_val ELSE 0.0 END) AS elongation_val,

                    -- Micro Structure Properties (from 1st reading lines)
                    MAX(CASE WHEN UPPER(TRIM(micro.element_name)) IN ('PEARLITE', 'PEARLITE %') THEN micro.achieved_val ELSE 0.0 END) AS pearlite_val,
                    MAX(CASE WHEN UPPER(TRIM(micro.element_name)) IN ('FERRITE', 'FERRITE %') THEN micro.achieved_val ELSE 0.0 END) AS ferrite_val,
                    MAX(CASE WHEN UPPER(TRIM(micro.element_name)) IN ('NODULE COUNT', 'NODULE') THEN micro.achieved_val ELSE 0.0 END) AS nodule_count_val,
                    MAX(CASE WHEN UPPER(TRIM(micro.element_name)) IN ('GRAPHITE TYPE', 'GRAPHITE') THEN micro.element_name ELSE NULL END) AS graphite_type_val,
                    MAX(CASE WHEN UPPER(TRIM(micro.element_name)) IN ('NODULARITY', 'NODULARITY %') THEN micro.achieved_val ELSE 0.0 END) AS nodularity_val

                FROM casting_production_entry cpe
                LEFT JOIN casting_production_chemical_reading_1_line cr ON cr.production_id = cpe.id
                LEFT JOIN casting_production_mechanical_reading_1_line mr ON mr.production_id = cpe.id
                LEFT JOIN casting_production_micro_reading_1_line micro ON micro.production_id = cpe.id
                WHERE cpe.stage = 'chemical_analysis'
                  AND cpe.heat_no_id IS NOT NULL
                GROUP BY cpe.id, cpe.date, cpe.heat_no_id, cpe.metal_grade_id
            );
        """)
