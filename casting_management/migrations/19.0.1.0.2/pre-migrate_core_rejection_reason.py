# -*- coding: utf-8 -*-
"""
Migration: 19.0.1.0.1 -> 19.0.1.0.2
Clean up `reason` field in casting_production_core_rejection_line table.
The field was changed from Char to Selection; any empty string values must be
set to NULL so Odoo's Selection field validation is satisfied.
"""


def migrate(cr, version):
    if not version:
        return
    cr.execute("""
        UPDATE casting_production_core_rejection_line
        SET reason = NULL
        WHERE reason = '' OR reason IS NOT NULL AND reason NOT IN (
            'blow_hole', 'sand_inclusion', 'pin_hole', 'crack', 'shrinkage',
            'slag_inclusion', 'cold_shut', 'misrun', 'pour_short',
            'short_pouring', 'extra_metal', 'cold', 'blow_holes', 'scar',
            'mould_shift', 'mould_leakage', 'fettling_damage',
            'extra_metal_on_core_area', 'defect', 'other'
        )
    """)
